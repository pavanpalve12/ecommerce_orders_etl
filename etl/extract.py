"""
------------------------------------------------------------------------------------
Module Name: extract
------------------------------------------------------------------------------------
This module implements the **EXTRACT stage orchestration** for the ETL pipeline.

It is responsible for:
- Validating source file readiness before extraction
- Reading raw data from source files into memory
- Performing post-extract data integrity validations
- Returning a validated pandas DataFrame for downstream processing

This module represents the **entry point of the ETL pipeline** and ensures
that only structurally sound data progresses to the Transform stages.

------------------------------------------------------------------------------------
Responsibilities
------------------------------------------------------------------------------------
- Orchestrate Extract-stage execution
- Invoke pre-extract and post-extract validations
- Load source data into pandas DataFrame
- Fail fast on any source or data quality issues

------------------------------------------------------------------------------------
Design Notes
------------------------------------------------------------------------------------
- Uses pandas for file-based extraction
- Validation logic is delegated to helper modules
- Logging is handled externally and injected explicitly
- No transformation or business logic exists here
------------------------------------------------------------------------------------
"""

from pathlib import Path
from typing import List
import logging

import pandas as pd

from helpers.extract import extract_validation_helpers as evh


def run_extract(
        source_file_path: Path,
        primary_key: List[str],
        expected_columns: List[str],
        null_threshold: float,
        logger: logging.Logger
) -> pd.DataFrame:
    """
    Purpose: Execute the Extract stage with validation and return raw data.

    :param source_file_path: Path to the source data file
    :param primary_key: Primary key column(s) for validation
    :param expected_columns: Expected schema columns
    :param null_threshold: Maximum allowed null percentage per column
    :param logger: Shared ETL logger
    :return: Extracted and validated pandas DataFrame
    """
    try:
        logger.info("Starting EXTRACT stage.")

        evh.validate_source_pre_extract(source_file_path, logger)

        data = pd.read_csv(source_file_path)

        evh.validate_data_post_extract(
            data,
            primary_key,
            expected_columns,
            null_threshold,
            logger
        )

        logger.info("EXTRACT completed successfully.")
        return data

    except Exception:
        logger.exception("EXTRACT Failed for path = %s", source_file_path)
        raise
