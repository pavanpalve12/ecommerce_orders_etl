from datetime import datetime, timezone
import sqlite3
from typing import Any, Dict

from helpers import logger_helpers as lh

# ------------------------------------------------------------------
# Stage-level helpers
# ------------------------------------------------------------------
def insert_stage_status(
        connection: sqlite3.Connection,
        stage_data: Dict[str, Any]
):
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
            stage_data["stage_name"],
            stage_data["run_id"],
            stage_data["status"],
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
):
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
            stage_data["status"],
            stage_data["rows_out"],
            stage_data["end_time"],
            stage_data["error_message"],
            lh.get_utc_time(),
            stage_data["run_id"],
            stage_data["stage_name"]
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
):
    try:
        pass
    except Exception:
        connection.close()
        raise

def update_run_status(
        connection: sqlite3.Connection,
        run_data: Dict[str, Any]
):
    try:
        pass
    except Exception:
        connection.close()
        raise
