"""
------------------------------------------------------------------------------------
Module Name: load_helpers
------------------------------------------------------------------------------------
This module implements the **LOAD stage execution logic** for the ETL pipeline.

It is responsible for performing **bulk inserts** of modeled (T2) data into
warehouse tables using a database connection.

The load strategy implemented here:
- Operates in a transactional manner
- Performs a full table refresh (DELETE + INSERT)
- Uses executemany for efficient bulk loading
- Ensures atomicity with explicit BEGIN / COMMIT / ROLLBACK

This module represents the **final write stage** of the ETL pipeline.

------------------------------------------------------------------------------------
Responsibilities
------------------------------------------------------------------------------------
- Load pandas DataFrames into warehouse tables
- Enforce transactional safety during inserts
- Support idempotent full-refresh loads
- Log load metrics and failures clearly

------------------------------------------------------------------------------------
Design Notes
------------------------------------------------------------------------------------
- Uses SQLite connection (DB-agnostic SQL pattern)
- Assumes schema already exists
- Performs DELETE + INSERT (no upsert logic)
- No validation logic exists here (handled earlier)
------------------------------------------------------------------------------------
"""

import logging
import sqlite3

import pandas as pd


def insert_to_db(
        data: pd.DataFrame,
        table_name: str,
        connection: sqlite3.Connection,
        logger: logging.Logger
) -> None:
    """
    Purpose: Load transformed data into a warehouse table using bulk insert.

    :param data: Modeled pandas DataFrame to be loaded
    :param table_name: Target warehouse table name
    :param connection: Active SQLite database connection
    :param logger: Shared ETL logger
    :return: None
    """
    try:
        logger.info("Starting bulk load into table=%s", table_name)
        logger.info("Rows to be loaded: %d", len(data))

        if data.empty:
            logger.info("No rows to insert for table=%s", table_name)
            connection.commit()
            return

        connection.execute("BEGIN")

        connection.execute(f"DELETE FROM {table_name}")
        logger.info("Existing rows deleted from table=%s", table_name)

        columns = list(data.columns)
        column_list = ", ".join(columns)
        placeholders = ", ".join(["?"] * len(columns))
        insert_sql = f"""
            INSERT INTO {table_name} ({column_list})
            VALUES ({placeholders})
        """

        logger.info("Running insert sql query=%s", insert_sql)

        rows = [tuple(row) for row in data.itertuples(index=False, name=None)]
        connection.executemany(insert_sql, rows)

        connection.commit()
        logger.info(
            "Successfully loaded %d rows into table=%s",
            len(rows),
            table_name
        )

    except Exception:
        logger.exception("Failed to load data into table=%s", table_name)
        connection.rollback()
        raise
