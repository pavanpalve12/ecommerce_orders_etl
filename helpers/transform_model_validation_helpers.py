import logging
import re
from typing import List, Dict, Any
import pandas as pd

import common_validation_helpers as cvh

# ====================================================================================
# Validation post transform (model phase) - Data Integrity Checks
# ====================================================================================
def validate_data_post_transform_clean(
        data: pd.DataFrame,
        primary_key: List[str],
        row_count_before: int,
        expected_columns: List[str],
        derived_columns: List[str],
        null_threshold: float,
        logger: logging.Logger
) -> None:
    """
    Purpose: Perform data integrity checks after the Transform Clean phase.

    :param data: DataFrame after cleaning and standardization
    :param primary_key: List of column names forming the primary key
    :param row_count_before: Row count captured after Extract phase
    :param expected_columns: List of original expected columns
    :param derived_columns: List of newly derived columns
    :param null_threshold: Maximum allowed null percentage per column
    :param logger: Logger instance for audit and error logging
    :return: None
    """
    try:
        # --------------------------------------------------------------------------
        # Data Integrity Checks
        # --------------------------------------------------------------------------
        logger.info("Performing data integrity checks post TRANSFORM MODEL phase.")
        logger.info("Validating row counts.")
        logger.info("Row count from EXTRACT: %d", row_count_before)
        logger.info("Row count post TRANSFORM MODEL: %d", len(data))
        _validate_row_counts(row_count_before, len(data))

        logger.info("Validating if primary key is valid.")
        cvh.validate_primary_key(data, primary_key)

        logger.info("Validating if nulls violate threshold for each column.")
        cvh.validate_column_wise_nulls(data, null_threshold)

        logger.info("Validating if expected columns are present.")
        all_columns = expected_columns + derived_columns
        cvh.validate_expected_columns(data, all_columns)

        logger.info("Validating if column names are valid.")
        _validate_column_names(data.columns)

        logger.info("Data integrity checks passed post TRANSFORM MODEL phase.")

        # --------------------------------------------------------------------------
        # Business Rules Validation
        # --------------------------------------------------------------------------
        logger.info("Performing business rules compliance post TRANSFORM MODEL phase.")
        _validate_customers_dim(data)
        _validate_products_dim(data)
        _validate_carrier_dim(data)
        _validate_return_reason_dim(data)
        _validate_date_dim(data)
        _validate_order_fulfillment_fact(data)

    except Exception as err:
        logger.exception(
            "Data integrity checks caught integrity violation. %s", err
        )
        raise

# ====================================================================================
# Validation post transform (model phase) - Derived Columns Business Rules
# ====================================================================================
def _validate_order_fulfillment_fact(data: pd.DataFrame) -> None:
    """
    Purpose: Validate business rule compliance for derived columns.
    Scope: Column-level (aggregate) checks only.
    """
    # gross_amount
    # fulfillment_days
    # is_delayed
    # is_returned
    # order_date_key
    # ship_date_key
    # delivery_date_key
    pass


def _validate_customers_dim(data: pd.DataFrame) -> None:
    # customer_full_name
    # email_domain
    # customer_tenure_days
    # customer_tenure_bucket
    pass

def _validate_products_dim(data: pd.DataFrame) -> None:
    # price_band
    # is_premium_product
    # category_normalized
    pass

def _validate_carrier_dim(data: pd.DataFrame) -> None:
    # carrier_name_upper
    # carrier_type
    # sla_days
    pass

def _validate_date_dim(data: pd.DataFrame) -> None:
    # year
    # month
    # day
    # day_of_week
    # is_weekend
    pass

def _validate_return_reason_dim(data: pd.DataFrame) -> None:
    # reason_category
    # is_customer_fault
    pass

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

def _create_violations_df(data_dict: Dict[str, Any]):
    violations_df = pd.DataFrame(data_dict)
    return violations_df
    pass
