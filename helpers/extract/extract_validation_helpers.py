"""
------------------------------------------------------------------------------------
Module Name: extract_validations
------------------------------------------------------------------------------------
This module provides **post-extract data validation utilities** for the ETL pipeline.

It is responsible for enforcing **data integrity guarantees immediately after
the Extract phase**, before any transformations are applied.

The validations performed here ensure that:
- Source data is non-empty and structurally valid
- Primary key constraints are respected
- Schema matches expected definitions
- Duplicate rows are detected early
- Column-wise null percentages remain within acceptable thresholds

This module acts as a **gatekeeper** between Extract and Transform phases.

------------------------------------------------------------------------------------
Responsibilities
------------------------------------------------------------------------------------
- Validate extracted DataFrame integrity
- Enforce schema and primary key correctness
- Detect duplicate rows and excessive null values
- Fail fast on data quality violations
- Provide detailed error context for logging and debugging

------------------------------------------------------------------------------------
Design Notes
------------------------------------------------------------------------------------
- Operates purely on in-memory pandas DataFrames
- Raises exceptions on validation failure (no silent handling)
- Logging is handled by the caller and passed explicitly
- Helper functions are prefixed with underscore to indicate internal use
- No transformation or mutation of data occurs
------------------------------------------------------------------------------------
"""

import logging
from pathlib import Path
from typing import List

import pandas as pd
import common_validation_helpers as cvh

# ====================================================================================
# Validation pre extract
# ====================================================================================
def validate_source_pre_extract(
        source_file_path: Path,
        logger: logging.Logger
) -> None:
    """
    Purpose: Perform comprehensive data integrity checks after the Extract phase.

    :param source_file_path: Path to the extracted source file
    :param logger: Logger instance for audit and error logging
    :return: None
    """
    logger.info("Validating if source file exits and readable.")
    _validate_source_file_exists(source_file_path)

def validate_data_post_extract(
        data: pd.DataFrame,
        primary_key: List[str],
        expected_columns: List[str],
        null_threshold: float,
        logger: logging.Logger
) -> None:
    """
    Purpose: Perform comprehensive data integrity checks after the Extract phase.

    :param data: DataFrame containing extracted data
    :param primary_key: List of column names forming the primary key
    :param expected_columns: List of expected column names (schema)
    :param null_threshold: Maximum allowed percentage of nulls per column
    :param logger: Logger instance for audit and error logging
    :return: None
    """
    logger.info("Performing data integrity checks post EXTRACT phase.")
    try:
        logger.info("Validating if read data is empty.")
        cvh.validate_data_is_not_empty(data)

        logger.info("Validating if primary key is valid.")
        logger.info("Primary key column[s] = %s", primary_key)
        cvh.validate_primary_key(data, primary_key)

        logger.info("Validating if expected columns are present.")
        logger.info("Expected Columns = %s", expected_columns)
        logger.info("Read Columns = %s", data.columns)
        cvh.validate_expected_columns(data, expected_columns)

        logger.info("Validating if read data has duplicate rows.")
        cvh.validate_duplicate_rows(data)

        logger.info("Validating if nulls violate threshold for each column.")
        cvh.validate_column_wise_nulls(data, null_threshold)

        logger.info("Data integrity checks passed post EXTRACT phase.")
    except Exception as err:
        logger.exception(
            "Data integrity checks caught integrity violation. %s", err
        )
        raise


# ====================================================================================
# Validation Internal Helpers
# ====================================================================================
def _validate_source_file_exists(source_file_path: Path) -> None:
    """
    Purpose: Validate that the source file exists and is readable.

    :param source_file_path: Path to the source file
    :return: None
    """
    if not source_file_path.exists():
        raise FileNotFoundError("Source file not found. %s", source_file_path)

    if not source_file_path.is_file():
        raise ValueError("Path provided is not pointing to a file. %s", source_file_path)

    with source_file_path.open("r", encoding="utf-8") as file:
        file.read(1)

