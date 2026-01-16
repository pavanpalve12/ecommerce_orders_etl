"""
------------------------------------------------------------------------------------
Module Name: run_stage_helpers
------------------------------------------------------------------------------------
This module provides **high-level helper functions** for managing ETL
**run-level and stage-level lifecycle state**.

It acts as a thin orchestration layer on top of control-table helpers,
constructing the required metadata payloads and delegating persistence
to the control-plane logging utilities.

This module is used by the pipeline driver to:
- Initialize run and stage records
- Update execution status, row counts, and errors
- Maintain consistent lifecycle tracking across ETL stages

------------------------------------------------------------------------------------
Responsibilities
------------------------------------------------------------------------------------
- Create run-level metadata records
- Update run-level execution state
- Create stage-level metadata records
- Update stage-level execution state
- Coordinate timestamps and status transitions

------------------------------------------------------------------------------------
Design Notes
------------------------------------------------------------------------------------
- Uses UTC timestamps via logger helpers
- Control DB writes are delegated to log_table_helpers
- Functions are intentionally small and declarative
- No ETL logic or data processing exists here
------------------------------------------------------------------------------------
"""

import sqlite3
from typing import Dict, Any

import logger_helpers as lh
import log_table_helpers as lth


def insert_run(
        connection: sqlite3.Connection,
        run_id: str,
        pipeline_name: str,
        status: str
) -> Dict[str, Any]:
    """
    Purpose: Insert an initial run-level execution record into control tables.

    :param connection: Active SQLite connection to control database
    :param run_id: Unique ETL run identifier
    :param pipeline_name: Logical pipeline name being executed
    :param status: Initial run status (e.g., STARTED)
    :return: Run metadata dictionary
    """
    run_data = {
        "run_id": run_id,
        "pipeline_name": pipeline_name,
        "source_name": pipeline_name,
        "status": status,
        "start_time": lh.get_utc_time(),
        "end_time": None,
        "error_message": None
    }
    lth.insert_run_status(connection, run_data)
    return run_data


def update_run(
        connection: sqlite3.Connection,
        run_data: Dict[str, Any],
        status: str,
        error_message: str | None
) -> None:
    """
    Purpose: Update run-level execution status at completion or failure.

    :param connection: Active SQLite connection to control database
    :param run_data: Existing run metadata dictionary
    :param status: Final run status (SUCCESS / FAILED)
    :param error_message: Error message if run failed, else None
    :return: None
    """
    run_data.update(
        {
            "status": status,
            "end_time": lh.get_utc_time(),
            "error_message": error_message
        }
    )
    lth.update_run_status(connection, run_data)


def insert_stage(
        connection: sqlite3.Connection,
        run_id: str,
        stage_name: str,
        status: str,
        rows_in: int | None
) -> Dict[str, Any]:
    """
    Purpose: Insert an initial stage-level execution record.

    :param connection: Active SQLite connection to control database
    :param run_id: Parent ETL run identifier
    :param stage_name: Name of the ETL stage (EXTRACT / T1 / T2 / LOAD)
    :param status: Initial stage status (STARTED)
    :param rows_in: Input row count for the stage, if available
    :return: Stage metadata dictionary
    """
    stage_data = {
        "stage_name": stage_name,
        "run_id": run_id,
        "status": status,
        "rows_in": rows_in,
        "rows_out": None,
        "start_time": lh.get_utc_time(),
        "end_time": None,
        "error_message": None
    }
    lth.insert_stage_status(connection, stage_data)
    return stage_data


def update_stage(
        connection: sqlite3.Connection,
        stage_data: Dict[str, Any],
        status: str,
        rows_in: int | None,
        rows_out: int | None,
        error_message: str | None
) -> None:
    """
    Purpose: Update stage-level execution status at completion or failure.

    :param connection: Active SQLite connection to control database
    :param stage_data: Existing stage metadata dictionary
    :param status: Final stage status (SUCCESS / FAILED)
    :param rows_in: Input row count for the stage
    :param rows_out: Output row count produced by the stage
    :param error_message: Error message if stage failed, else None
    :return: None
    """
    stage_data.update(
        {
            "status": status,
            "rows_in": rows_in,
            "rows_out": rows_out,
            "end_time": lh.get_utc_time(),
            "error_message": error_message
        }
    )
    lth.update_stage_status(connection, stage_data)
