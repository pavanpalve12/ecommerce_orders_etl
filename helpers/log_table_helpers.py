"""
------------------------------------------------------------------------------------
Module Name: control_log_helpers
------------------------------------------------------------------------------------
This module provides **control-plane database helpers** for tracking ETL
**run-level and stage-level execution metadata**.

It is responsible for:
- Inserting initial run and stage records at execution start
- Updating status, row counts, timestamps, and error messages
- Maintaining auditability and traceability for ETL executions

These helpers interact **only with the control database** and do not
perform any ETL logic themselves.

------------------------------------------------------------------------------------
Responsibilities
------------------------------------------------------------------------------------
- Persist ETL run lifecycle status (STARTED / FAILED / SUCCESS)
- Persist ETL stage lifecycle status with row counts
- Maintain accurate timestamps for start/end/update events
- Ensure transactional safety for control-plane writes

------------------------------------------------------------------------------------
Design Notes
------------------------------------------------------------------------------------
- Uses SQLite via explicit connections
- UTC timestamps are injected via logger helpers
- Each helper manages its own commit boundary
- On failure, connections are closed to avoid inconsistent state
------------------------------------------------------------------------------------
"""

import sqlite3
from typing import Any, Dict

from helpers import logger_helpers as lh


# ------------------------------------------------------------------
# Stage-level helpers
# ------------------------------------------------------------------
def insert_stage_status(
        connection: sqlite3.Connection,
        stage_data: Dict[str, Any]
) -> None:
    """
    Purpose: Insert an initial execution record for a pipeline stage.

    :param connection: Active SQLite connection to control database
    :param stage_data: Dictionary containing stage execution metadata
    :return: None
    """
    try:
        sql_str = """
            INSERT INTO etl_stage_log (
                stage_name,
                run_id,
                status,
                rows_in,
                start_time,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        query_params = (
            stage_data["stage_name"].upper(),
            stage_data["run_id"],
            stage_data["status"].upper(),
            stage_data["rows_in"],
            stage_data["start_time"],
            lh.get_utc_time(),
            lh.get_utc_time()
        )

        connection.execute(sql_str, query_params)
        connection.commit()
    except Exception:
        connection.close()
        raise


def update_stage_status(
        connection: sqlite3.Connection,
        stage_data: Dict[str, Any]
) -> None:
    """
    Purpose: Update execution metadata for a completed or failed pipeline stage.

    :param connection: Active SQLite connection to control database
    :param stage_data: Dictionary containing updated stage metadata
    :return: None
    """
    try:
        sql_str = """
            UPDATE etl_stage_log
            SET
                status = ?,
                rows_out = ?,
                end_time = ?,
                error_message = ?,
                updated_at = ?
            WHERE run_id = ? AND stage_name = ?
        """
        query_params = (
            stage_data["status"].upper(),
            stage_data["rows_out"],
            stage_data["end_time"],
            stage_data["error_message"].title(),
            lh.get_utc_time(),
            stage_data["run_id"],
            stage_data["stage_name"].upper()
        )
        connection.execute(sql_str, query_params)
        connection.commit()
    except Exception:
        connection.close()
        raise


# ------------------------------------------------------------------
# Run-level helpers
# ------------------------------------------------------------------
def insert_run_status(
        connection: sqlite3.Connection,
        run_data: Dict[str, Any]
) -> None:
    """
    Purpose: Insert an initial execution record for an ETL run.

    :param connection: Active SQLite connection to control database
    :param run_data: Dictionary containing run-level execution metadata
    :return: None
    """
    try:
        sql_query = """
            INSERT INTO etl_run_log (
                run_id,
                pipeline_name,
                source_name,
                status,
                start_time,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        query_params = (
            run_data["run_id"],
            run_data["pipeline_name"].upper(),
            run_data["source_name"].upper(),
            run_data["status"].upper(),
            run_data["start_time"],
            lh.get_utc_time(),
            lh.get_utc_time()
        )

        connection.execute(sql_query, query_params)
        connection.commit()
    except Exception:
        connection.close()
        raise


def update_run_status(
        connection: sqlite3.Connection,
        run_data: Dict[str, Any]
) -> None:
    """
    Purpose: Update execution metadata for a completed or failed ETL run.

    :param connection: Active SQLite connection to control database
    :param run_data: Dictionary containing updated run metadata
    :return: None
    """
    try:
        sql_query = """
            UPDATE etl_run_log
            SET
                status = ?,
                end_time = ?,
                error_message = ?,
                updated_at = ?
            WHERE run_id = ?
        """
        query_params = (
            run_data["status"].upper(),
            run_data["end_time"],
            run_data["error_message"].title(),
            lh.get_utc_time(),
            run_data["run_id"]
        )

        connection.execute(sql_query, query_params)
        connection.commit()
    except Exception:
        connection.close()
        raise
