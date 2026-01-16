"""
------------------------------------------------------------------------------------
Module Name: transform_clean
------------------------------------------------------------------------------------
This module implements the **Transform Clean (T1) stage orchestration**
for the ETL pipeline.

It is responsible for applying **data conditioning and standardization**
steps to raw extracted data before any business logic or modeling is applied.

The operations performed in this stage include:
- Standardizing column names
- Handling missing values using config-driven defaults
- Removing duplicate records based on primary keys
- Enforcing correct data types

This module ensures that downstream Transform Model (T2) logic operates
on clean, well-structured data.

------------------------------------------------------------------------------------
Responsibilities
------------------------------------------------------------------------------------
- Orchestrate Transform Clean (T1) execution
- Invoke column-level and row-level cleaning helpers
- Enforce schema consistency and data hygiene
- Fail fast on data quality or transformation errors

------------------------------------------------------------------------------------
Design Notes
------------------------------------------------------------------------------------
- Operates in-place on pandas DataFrames
- Transformation logic is delegated to helper modules
- Logging is handled externally and passed explicitly
- No business rules or derived columns are applied here
------------------------------------------------------------------------------------
"""

import logging
from typing import List, Dict, Any

import pandas as pd
from helpers.transform import (
    transform_clean_helpers as tch,
    transform_clean_validation_helpers as tcvh
)


def run_transform_clean(
        data: pd.DataFrame,
        primary_key: List[str],
        expected_columns: List[str],
        null_threshold: float,
        column_defaults_map: Dict[str, Any],
        column_types_map: Dict[str, Any],
        logger: logging.Logger
) -> pd.DataFrame:
    """
    Purpose: Execute the Transform Clean (T1) stage on extracted data.

    :param data: Extracted pandas DataFrame
    :param primary_key: Primary key column(s) for deduplication and null handling
    :param expected_columns: List of original expected columns
    :param null_threshold: Maximum allowed null percentage per column
    :param column_defaults_map: Column-wise default values for null replacement
    :param column_types_map: Column-wise target data types for casting
    :param logger: Shared ETL logger
    :return: Cleaned and standardized pandas DataFrame
    """
    try:
        logger.info("Starting CLEAN TRANSFORM (T1).")

        row_count_before = len(data)

        tch.standardize_column_names(data, logger)
        tch.handle_missing_values(data, primary_key, column_defaults_map, logger)
        tch.remove_duplicates(data, primary_key, logger)
        tch.convert_data_types(data, column_types_map, logger)

        tcvh.validate_data_post_transform_clean(
            data,
            primary_key,
            row_count_before,
            expected_columns,
            null_threshold,
            logger
        )
        logger.info("CLEAN TRANSFORM (T1) completed.")
        return data

    except Exception:
        logger.exception("CLEAN TRANSFORM (T1) failed.")
        raise
