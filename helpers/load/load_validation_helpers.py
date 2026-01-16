"""
------------------------------------------------------------------------------------
Module Name: load_validations
------------------------------------------------------------------------------------
This module provides **post-load (warehouse phase) validation utilities**
for the ETL pipeline.

It performs **database-level integrity checks** after data has been
successfully loaded into warehouse tables.

The validations performed here ensure that:
- Loaded row counts match expected values
- Primary key columns contain no NULL values
- No duplicate primary key combinations exist
- Warehouse tables are structurally consistent post LOAD

This module acts as the **final safety checkpoint** after the Load phase
and before downstream analytics or reporting.

------------------------------------------------------------------------------------
Responsibilities
------------------------------------------------------------------------------------
- Validate row counts after warehouse load
- Enforce primary key integrity at database level
- Detect duplicate primary keys using SQL
- Fail fast on post-load data quality violations

------------------------------------------------------------------------------------
Design Notes
------------------------------------------------------------------------------------
- Operates in read-only mode against warehouse tables
- Uses SQL-based validation via SQLite connection
- Raises exceptions on validation failure
- Logging is handled externally and passed explicitly
- No data mutation or DML operations occur
------------------------------------------------------------------------------------
"""

# ====================================================================================
# Validation post LOAD (warehouse phase) - Data Integrity Checks
# ====================================================================================
import logging
import sqlite3
from typing import List


def validate_data_post_load(
        table_name: str,
        primary_key: List[str],
        expected_row_count: int,
        connection: sqlite3.Connection,
        logger: logging.Logger
) -> None:
    """
    Purpose: Perform post-load integrity validation on warehouse tables.
    Scope: Database-level checks only (read-only).

    :param table_name: Target warehouse table
    :param primary_key: Primary key column(s)
    :param expected_row_count: Expected row count after load
    :param connection: Active SQLite connection
    :param logger: Shared ETL logger
    :return: None
    """
    try:
        logger.info("Starting post-load validation for table=%s", table_name)

        # --------------------------------------------------------------------------
        # Row count validation
        # --------------------------------------------------------------------------
        cursor = connection.execute(
            f"SELECT COUNT(*) FROM {table_name}"
        )
        actual_row_count = cursor.fetchone()[0]

        logger.info(
            "Row count validation: expected=%d actual=%d",
            expected_row_count,
            actual_row_count
        )

        if actual_row_count != expected_row_count:
            raise ValueError(
                f"Row count mismatch after LOAD for {table_name}: "
                f"{expected_row_count} -> {actual_row_count}"
            )

        # --------------------------------------------------------------------------
        # NULL check on primary key
        # --------------------------------------------------------------------------
        null_pk_query = (
            f"SELECT COUNT(*) FROM {table_name} WHERE " +
            " OR ".join([f"{pk} IS NULL" for pk in primary_key])
        )

        cursor = connection.execute(null_pk_query)
        null_pk_count = cursor.fetchone()[0]

        if null_pk_count > 0:
            raise ValueError(
                f"NULL values detected in primary key columns "
                f"{primary_key} for table={table_name}"
            )

        # --------------------------------------------------------------------------
        # Duplicate primary key check
        # --------------------------------------------------------------------------
        dup_pk_query = f"""
            SELECT COUNT(*) FROM (
                SELECT {", ".join(primary_key)}
                FROM {table_name}
                GROUP BY {", ".join(primary_key)}
                HAVING COUNT(*) > 1
            )
        """

        cursor = connection.execute(dup_pk_query)
        dup_pk_count = cursor.fetchone()[0]

        if dup_pk_count > 0:
            raise ValueError(
                f"Duplicate primary keys detected after LOAD "
                f"for table={table_name}"
            )

        logger.info(
            "Post-load validation PASSED for table=%s", table_name
        )

    except Exception as err:
        logger.exception(
            "Post-load validation FAILED for table=%s. %s",
            table_name,
            err
        )
        raise
