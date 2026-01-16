"""
------------------------------------------------------------------------------------
Module Name: load
------------------------------------------------------------------------------------
This module implements the **LOAD stage orchestration** for the ETL pipeline.

It is responsible for:
- Executing bulk data loads into warehouse tables
- Invoking post-load database-level validations
- Ensuring row-count and primary-key integrity after load

This module coordinates **load execution and verification** while delegating
actual insert logic and validation rules to helper modules.

------------------------------------------------------------------------------------
Responsibilities
------------------------------------------------------------------------------------
- Orchestrate the Load stage for a single warehouse table
- Trigger bulk insert operations
- Perform post-load integrity validations
- Fail fast on load or validation errors

------------------------------------------------------------------------------------
Design Notes
------------------------------------------------------------------------------------
- Uses SQLite connection passed explicitly by the caller
- Load strategy is full refresh (handled by helpers)
- Validation logic is delegated to load validation helpers
- No data transformation or schema logic exists here
------------------------------------------------------------------------------------
"""

import logging
import sqlite3
from typing import List

import pandas as pd

from helpers.load import (
    load_validation_helpers as lvh,
    load_helpers as lh
)


def run_load(
        data: pd.DataFrame,
        table_name: str,
        primary_key: List[str],
        connection: sqlite3.Connection,
        logger: logging.Logger
) -> None:
    """
    Purpose: Execute the LOAD stage and validate warehouse table integrity.

    :param data: Modeled pandas DataFrame to be loaded
    :param table_name: Target warehouse table name
    :param primary_key: Primary key column(s) for post-load validation
    :param connection: Active SQLite database connection
    :param logger: Shared ETL logger
    :return: None
    """
    try:
        logger.info("Starting LOAD for table=%s", table_name)

        source_row_count = len(data)

        lh.insert_to_db(data, table_name, connection, logger)

        lvh.validate_data_post_load(
            table_name=table_name,
            primary_key=primary_key,
            expected_row_count=source_row_count,
            connection=connection,
            logger=logger
        )

        logger.info("LOAD completed successfully for table=%s", table_name)

    except Exception:
        logger.exception("LOAD failed for table=%s", table_name)
        raise
