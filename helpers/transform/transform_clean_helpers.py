"""
------------------------------------------------------------------------------------
Module Name: transform_clean_helpers
------------------------------------------------------------------------------------
This module provides **helper utilities for the Transform Clean (T1) phase**
of the ETL pipeline.

It is responsible for performing **data conditioning and standardization**
operations on extracted data before any business logic or modeling is applied.

The helpers in this module ensure that:
- Column names follow a standardized naming convention
- Missing values are handled using config-driven defaults
- Rows violating primary key constraints are removed
- Duplicate records are eliminated deterministically
- Column data types are enforced explicitly

All operations are performed **in-place** on pandas DataFrames.

------------------------------------------------------------------------------------
Responsibilities
------------------------------------------------------------------------------------
- Normalize and standardize column names
- Handle missing values and enforce primary key non-null constraints
- Remove duplicate records using primary keys
- Cast columns to configured data types
- Log all transformation actions for traceability

------------------------------------------------------------------------------------
Design Notes
------------------------------------------------------------------------------------
- Operates directly on pandas DataFrames (mutative by design)
- Raises exceptions on invalid type casting
- Logging is handled externally and passed explicitly
- No business rules or derived columns are applied here
------------------------------------------------------------------------------------
"""

import logging
import re
from typing import List, Dict, Any

import pandas as pd


def _normalize_column_names(column: str) -> str:
    """
    Purpose: Normalize a raw column name into a standardized format.

    :param column: Original column name
    :return: Normalized column name (lowercase, snake_case)
    """
    column = column.strip().lower()
    column = re.sub(r"[^a-z0-9]+", "_", column)
    column = re.sub(r"_+", "_", column)
    return column.strip("_")


def standardize_column_names(
        data: pd.DataFrame,
        logger: logging.Logger
) -> None:
    """
    Purpose: Standardize all DataFrame column names using naming conventions.

    :param data: DataFrame whose columns need to be standardized
    :param logger: Shared ETL logger
    :return: None
    """
    logger.info("Standardizing column names.")

    normalized_column_names = []

    for column in data.columns:
        nml_name = _normalize_column_names(column)
        logger.info("Column rename %s -> %s", column, nml_name)
        normalized_column_names.append(nml_name)

    data.columns = normalized_column_names


def handle_missing_values(
        data: pd.DataFrame,
        primary_key: List[str],
        column_defaults_map: Dict[str, Any],
        logger: logging.Logger
) -> None:
    """
    Purpose: Handle missing values and enforce primary key non-null constraints.

    :param data: DataFrame to clean
    :param primary_key: Primary key column(s) used for null filtering
    :param column_defaults_map: Column-wise default values for null replacement
    :param logger: Shared ETL logger
    :return: None
    """
    logger.info("Handling missing values.")

    before_count = len(data)
    data.dropna(subset=primary_key, inplace=True)

    dropped_count = before_count - len(data)

    if dropped_count > 0:
        logger.info(
            "Dropped %d rows due to NULL on primary key = %s.",
            dropped_count, primary_key
        )

    for column, default in column_defaults_map.items():
        if column in data.columns and data[column].isna().any():
            logger.info(
                "Filling null values in column %s with default %s",
                column, default
            )

    data.fillna(value=column_defaults_map, inplace=True)


def remove_duplicates(
        data: pd.DataFrame,
        primary_key: List[str],
        logger: logging.Logger
) -> None:
    """
    Purpose: Remove duplicate rows based on primary key columns.

    :param data: DataFrame to deduplicate
    :param primary_key: Primary key column(s) for duplicate detection
    :param logger: Shared ETL logger
    :return: None
    """
    logger.info("Removing duplicates using primary key: %s", primary_key)

    duplicates = data.duplicated(subset=primary_key, keep="first")
    if duplicates.any():
        dup_count = duplicates.sum()
        logger.error(
            "Detected %d duplicate rows on primary key",
            dup_count
        )

    data.drop_duplicates(subset=primary_key, inplace=True, keep="first")


def convert_data_types(
        data: pd.DataFrame,
        column_types_map: Dict[str, Any],
        logger: logging.Logger
) -> None:
    """
    Purpose: Convert DataFrame columns to configured target data types.

    :param data: DataFrame whose columns need type casting
    :param column_types_map: Column-wise target data types
    :param logger: Shared ETL logger
    :return: None
    """
    logger.info("Converting column data types")

    for column, dtype in column_types_map.items():
        logger.info(
            "Converting column '%s' to type '%s'",
            column, dtype
        )

    data.astype(dtype=column_types_map, errors="raise", copy=False)
