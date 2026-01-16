"""
------------------------------------------------------------------------------------
Module Name: transform_clean_validations
------------------------------------------------------------------------------------
This module provides **post-transform (clean phase) data validation utilities**
for the ETL pipeline.

It enforces data integrity guarantees **after data cleaning and standardization**
but before business-level transformations or loading into the warehouse.

The validations performed here ensure that:
- Row counts remain consistent across Extract → Transform Clean
- Primary key constraints are preserved
- Null values remain within acceptable thresholds
- Final column set (expected + derived) is correct
- Column naming conventions follow strict standards

This module acts as a **quality checkpoint** between Transform Clean
and downstream Transform Model / Load stages.

------------------------------------------------------------------------------------
Responsibilities
------------------------------------------------------------------------------------
- Validate row count consistency post cleaning
- Enforce primary key integrity
- Validate schema including derived columns
- Enforce column naming conventions
- Fail fast on data quality violations

------------------------------------------------------------------------------------
Design Notes
------------------------------------------------------------------------------------
- Operates purely on pandas DataFrames
- Relies on shared validation helpers for common checks
- Raises exceptions on validation failure
- Logging is handled externally and passed explicitly
- No data mutation or transformation occurs
------------------------------------------------------------------------------------
"""

import logging
import re
from typing import List

import pandas as pd

import common_validation_helpers as cvh


# ====================================================================================
# Validation post transform (clean phase)
# ====================================================================================
def validate_data_post_transform_clean(
        data: pd.DataFrame,
        primary_key: List[str],
        row_count_before: int,
        expected_columns: List[str],
        null_threshold: float,
        logger: logging.Logger
) -> None:
    """
    Purpose: Perform data integrity checks after the Transform Clean phase.

    :param data: DataFrame after cleaning and standardization
    :param primary_key: List of column names forming the primary key
    :param row_count_before: Row count captured after Extract phase
    :param expected_columns: List of original expected columns
    :param null_threshold: Maximum allowed null percentage per column
    :param logger: Logger instance for audit and error logging
    :return: None
    """
    logger.info("Performing data integrity checks post TRANSFORM CLEAN phase.")
    try:
        logger.info("Validating row counts.")
        logger.info("Row count from EXTRACT: %d", row_count_before)
        logger.info("Row count post TRANSFORM CLEAN: %d", len(data))
        _validate_row_counts(row_count_before, len(data))

        logger.info("Validating if primary key is valid.")
        cvh.validate_primary_key(data, primary_key)

        logger.info("Validating if nulls violate threshold for each column.")
        cvh.validate_column_wise_nulls(data, null_threshold)

        logger.info("Validating if expected columns are present.")
        cvh.validate_expected_columns(data, expected_columns)

        logger.info("Validating if column names are valid.")
        _validate_column_names(data.columns)

        logger.info("Data integrity checks passed post TRANSFORM CLEAN phase.")
    except Exception as err:
        logger.exception(
            "Data integrity checks caught integrity violation. %s", err
        )
        raise


# ====================================================================================
# Validation internal helpers
# ====================================================================================
def _validate_column_names(columns: List[str]) -> None:
    """
    Purpose: Enforce standardized column naming conventions.

    :param columns: List of column names to validate
    :return: None
    """
    valid_column_name = r"^[a-z0-9]+(?:_[a-z0-9]+)*$"
    invalid_lambda = lambda x: re.fullmatch(valid_column_name, x) is None
    invalid_columns = [
        column for column, flag in
        zip(columns, list(map(invalid_lambda, columns)))
        if flag
    ]
    if len(invalid_columns) > 0:
        raise ValueError(f"Invalid column names detected. {invalid_columns}")


def _validate_row_counts(row_count_before: int, row_count_after: int) -> None:
    """
    Purpose: Validate row count consistency across Extract and Transform Clean phases.

    :param row_count_before: Row count before transformation
    :param row_count_after: Row count after transformation
    :return: None
    """
    if row_count_after == 0:
        raise ValueError("Data is empty post TRANSFORM CLEAN phase.")
    if row_count_before != row_count_after:
        raise ValueError("Row count mismatch post TRANSFORM CLEAN phase.")
