"""
------------------------------------------------------------------------------------
Module Name: transform_model_runner
------------------------------------------------------------------------------------
This module implements the **Transform Model (T2) orchestration layer**
for the ETL pipeline.

It is responsible for:
- Selecting the correct model builder based on source name
- Executing table-specific T2 transformations (facts or dimensions)
- Performing post-transform (model phase) validations
- Ensuring row-count, schema, and business-rule integrity before Load

This module acts as the **control plane for T2 execution**, coordinating
builders and validators while keeping transformation logic isolated.

------------------------------------------------------------------------------------
Responsibilities
------------------------------------------------------------------------------------
- Orchestrate Transform Model (T2) execution
- Route data to correct fact/dimension builder
- Invoke post-transform model validations
- Fail fast on modeling or validation errors

------------------------------------------------------------------------------------
Design Notes
------------------------------------------------------------------------------------
- Builders are table-specific and injected via dispatch map
- Validation logic is delegated to validation helpers
- Logging is handled externally and passed explicitly
- No direct business logic exists in this module
------------------------------------------------------------------------------------
"""

import logging
from typing import List

import pandas as pd

from helpers.transform import (
    transform_model_helpers as tmh,
    transform_model_validation_helpers as tmvh
)


def run_transform_model(
        source_name: str,
        data: pd.DataFrame,
        primary_key: List[str],
        expected_columns: List[str],
        derived_columns: List[str],
        null_threshold: float,
        logger: logging.Logger,
        **kwargs
) -> pd.DataFrame:
    """
    Purpose: Execute the Transform Model (T2) stage for a given source entity.

    :param source_name: Logical source/table name (e.g., customers_dim, order_fulfillment)
    :param data: Cleaned DataFrame from Transform Clean (T1)
    :param primary_key: Primary key column(s) for validation
    :param expected_columns: Base columns required for modeling
    :param derived_columns: Derived columns produced by T2 logic
    :param null_threshold: Maximum allowed null percentage per column
    :param logger: Shared ETL logger
    :param kwargs: Builder-specific configuration and lookup inputs
    :return: Modeled pandas DataFrame ready for Load
    """
    try:
        logger.info("Starting MODEL TRANSFORM (T2) for source=%s", source_name)

        row_count_before = len(data)

        builders = {
            "customers_dim": tmh.build_customers_dim,
            "products_dim": tmh.build_products_dim,
            "carriers_dim": tmh.build_carriers_dim,
            "return_reason_dim": tmh.build_return_reason_dim,
            "date_dim": tmh.build_date_dim,
            "order_fulfillment": tmh.build_order_fulfillment_fact
        }

        if source_name not in builders:
            raise ValueError(f"Invalid source name: {source_name}")

        data = builders[source_name](data, expected_columns, logger, **kwargs)

        tmvh.validate_data_post_transform_model(
            data,
            primary_key,
            row_count_before,
            expected_columns,
            derived_columns,
            null_threshold,
            logger
        )

        logger.info("MODEL TRANSFORM (T2) completed for source=%s", source_name)
        return data

    except Exception:
        logger.exception("MODEL TRANSFORM (T2) failed for source=%s", source_name)
        raise
