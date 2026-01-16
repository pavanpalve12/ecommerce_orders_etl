import logging
import re
from datetime import datetime
from typing import List, Dict, Any
import pandas as pd
from sqlalchemy import case

from helpers import (
    common_validation_helpers as cvh,
    utility_helpers as uh
)


# ====================================================================================
# Validation post transform (model phase) - Data Integrity Checks
# ====================================================================================
def validate_data_post_transform_model(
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
    Scope: Column-level (row-wise) checks only.
    """

    violations = []

    # ---------------------------------------------------------------------------
    # gross_amount
    # ---------------------------------------------------------------------------
    invalid_gross = (
        data["gross_amount"].isna() |
        (data["gross_amount"] < 0)
    )
    if invalid_gross.any():
        violations.append(
            data.loc[invalid_gross, ["order_id", "gross_amount"]]
        )

    # ---------------------------------------------------------------------------
    # fulfillment_days
    # ---------------------------------------------------------------------------
    invalid_fulfillment_days = (
        data["fulfillment_days"].isna() |
        (data["fulfillment_days"] < 0)
    )
    if invalid_fulfillment_days.any():
        violations.append(
            data.loc[
                invalid_fulfillment_days,
                ["order_id", "fulfillment_days"]
            ]
        )

    # ---------------------------------------------------------------------------
    # is_delayed
    # ---------------------------------------------------------------------------
    invalid_is_delayed = ~data["is_delayed"].isin({0, 1})
    if invalid_is_delayed.any():
        violations.append(
            data.loc[invalid_is_delayed, ["order_id", "is_delayed"]]
        )

    # ---------------------------------------------------------------------------
    # is_returned
    # ---------------------------------------------------------------------------
    invalid_is_returned = ~data["is_returned"].isin({0, 1})
    if invalid_is_returned.any():
        violations.append(
            data.loc[invalid_is_returned, ["order_id", "is_returned"]]
        )

    # ---------------------------------------------------------------------------
    # order_date_key
    # ---------------------------------------------------------------------------
    invalid_order_date_key = (
        data["order_date_key"].isna() |
        (data["order_date_key"].astype(str).str.len() != 8)
    )
    if invalid_order_date_key.any():
        violations.append(
            data.loc[
                invalid_order_date_key,
                ["order_id", "order_date_key"]
            ]
        )

    # ---------------------------------------------------------------------------
    # ship_date_key / delivery_date_key
    # ---------------------------------------------------------------------------
    for col in ["ship_date_key", "delivery_date_key"]:
        invalid_date_key = (
            data[col].notna() &
            (data[col].astype(str).str.len() != 8)
        )
        if invalid_date_key.any():
            violations.append(
                data.loc[
                    invalid_date_key,
                    ["order_id", col]
                ]
            )

    # ---------------------------------------------------------------------------
    # Raise if violations exist
    # ---------------------------------------------------------------------------
    if violations:
        violations_df = pd.concat(violations, ignore_index=True)
        raise ValueError(
            "V3 Validation Failed: order_fulfillment_fact violations found\n"
            f"{violations_df}"
        )


def _validate_customers_dim(data: pd.DataFrame) -> None:
    """
    V3 Validation for customers_dim
    Validates derived business columns only.
    """
    # -------------------------------------------------------------------------------
    # Fetch config data for products_dim table
    # -------------------------------------------------------------------------------
    allowed_buckets = uh.get_config_data("customers_dim")["customer_tenure_bucket"]
    violations = []

    # ---------------------------------------------------------------------------
    # customer_full_name
    # ---------------------------------------------------------------------------
    invalid_name = (
        data["customer_full_name"].isna() |
        (data["customer_full_name"].str.strip() == "")
    )

    if invalid_name.any():
        violations.append(
            data.loc[invalid_name, ["customer_key", "customer_full_name"]]
        )

    # ---------------------------------------------------------------------------
    # email_domain
    # ---------------------------------------------------------------------------
    invalid_email_domain = (
        data["email_domain"].isna() |
        (~data["email_domain"].str.contains(r"\.", na=False))
    )

    if invalid_email_domain.any():
        violations.append(
            data.loc[invalid_email_domain, ["customer_key", "email_domain"]]
        )

    # ---------------------------------------------------------------------------
    # customer_tenure_days
    # ---------------------------------------------------------------------------
    invalid_tenure_days = (
        data["customer_tenure_days"].isna() |
        (data["customer_tenure_days"] < 0)
    )

    if invalid_tenure_days.any():
        violations.append(
            data.loc[
                invalid_tenure_days,
                ["customer_key", "customer_tenure_days"]
            ]
        )

    # ---------------------------------------------------------------------------
    # customer_tenure_bucket
    # ---------------------------------------------------------------------------
    invalid_bucket = (
        data["customer_tenure_bucket"].isna() |
        (~data["customer_tenure_bucket"].isin(allowed_buckets))
    )

    if invalid_bucket.any():
        violations.append(
            data.loc[
                invalid_bucket,
                ["customer_key", "customer_tenure_bucket"]
            ]
        )

    # ---------------------------------------------------------------------------
    # Raise if violations found
    # ---------------------------------------------------------------------------
    if violations:
        violations_df = pd.concat(violations, ignore_index=True)
        raise ValueError(
            "V3 Validation Failed: customers_dim violations found\n"
            f"{violations_df}"
        )


def _validate_products_dim(data: pd.DataFrame) -> None:
    # -------------------------------------------------------------------------------
    # Fetch config data for products_dim table
    # -------------------------------------------------------------------------------
    cfg = uh.get_config_data("products_dim")
    upper_pattern = uh.get_config_data("validations")["upper_pattern"]

    product_categories = cfg["product_categories"]
    price_bands = cfg["price_band"]

    # -------------------------------------------------------------------------------
    # Normalise column values
    # -------------------------------------------------------------------------------
    category = data["category"].str.strip().str.lower()
    unit_price = data["unit_price"]
    is_premium_product = data["is_premium_product"]
    price_band = data["price_band"].str.strip().str.lower()

    # -------------------------------------------------------------------------------
    # product category validations
    # -------------------------------------------------------------------------------
    invalid_category_format = ~data["category"].str.match(upper_pattern)
    invalid_product_categories = ~category.isin(product_categories)

    # -------------------------------------------------------------------------------
    # price band violations
    # -------------------------------------------------------------------------------
    invalid_price_band_value = ~price_band.isin(price_bands)
    invalid_budget_band = (unit_price < 500) & (price_band != "low")
    invalid_low_band = (unit_price >= 500) & (unit_price < 2000) & (price_band != "budget")
    invalid_mid_band = (unit_price >= 2000) & (unit_price < 10000) & (price_band != "mid")
    invalid_high_band = (unit_price >= 10000) & (price_band != "high")

    # -------------------------------------------------------------------------------
    # is premium product violations
    # -------------------------------------------------------------------------------
    invalid_prem_product_value = ~is_premium_product.isin([1, 0])
    invalid_prem_product = (unit_price >= 10000) & (is_premium_product != 1)
    invalid_non_prem_product = (unit_price < 10000) & (is_premium_product != 0)

    # -------------------------------------------------------------------------------
    # aggregate violations (row-level)
    # -------------------------------------------------------------------------------
    violations_data = {
        "category": invalid_category_format | invalid_product_categories,
        "price_band":
            invalid_price_band_value | invalid_budget_band |
            invalid_low_band | invalid_mid_band | invalid_high_band,
        "is_premium_product":
            invalid_prem_product_value | invalid_prem_product | invalid_non_prem_product
    }
    violations_df = pd.DataFrame(violations_data)

    if violations_df.any(axis=1).any():
        raise ValueError(
            "Violations found post TRANSFORM MODEL.\n"
            f"{violations_df[violations_df.any(axis=1)]}"
        )


def _validate_carrier_dim(data):
    # -------------------------------------------------------------------------------
    # Fetch config data for carrier_dim table
    # -------------------------------------------------------------------------------
    cfg = uh.get_config_data("carrier_dim")
    upper_pattern = uh.get_config_data("validations")["upper_pattern"]

    carriers_map = cfg["carrier_sla_map"]              # name -> sla
    internal_carriers = set(cfg["internal_carriers"])  # brand names
    carrier_types = set(cfg["carrier_type"])           # internal / 3pl

    # -------------------------------------------------------------------------------
    # Normalise column values
    # -------------------------------------------------------------------------------
    carrier_name = data["carrier_name"].str.lower().str.strip()
    carrier_type = data["carrier_type"].str.lower().str.strip()
    sla_days = data["sla_days"]

    # -------------------------------------------------------------------------------
    # carrier name validation
    # -------------------------------------------------------------------------------
    invalid_carrier_name = ~carrier_name.isin(carriers_map.keys())

    # enforce UPPERCASE storage rule
    invalid_carrier_format = ~data["carrier_name"].str.match(upper_pattern)

    # -------------------------------------------------------------------------------
    # SLA validation
    # -------------------------------------------------------------------------------
    invalid_sla_negative = sla_days < 0
    invalid_sla_mismatch = sla_days != carrier_name.map(carriers_map)

    # -------------------------------------------------------------------------------
    # carrier type validation
    # -------------------------------------------------------------------------------
    invalid_carrier_type = ~carrier_type.isin(carrier_types)

    invalid_internal_carrier = (
        carrier_name.isin(internal_carriers) &
        (carrier_type != "internal")
    )

    invalid_external_carrier = (
        ~carrier_name.isin(internal_carriers) &
        (carrier_type != "3pl")
    )

    # -------------------------------------------------------------------------------
    # aggregate violations (row-level)
    # -------------------------------------------------------------------------------
    violations_data = {
        "carrier_name": invalid_carrier_name | invalid_carrier_format,
        "carrier_type": (
            invalid_carrier_type |
            invalid_internal_carrier |
            invalid_external_carrier
        ),
        "sla_days": invalid_sla_negative | invalid_sla_mismatch
    }

    violations_df = pd.DataFrame(violations_data)

    if violations_df.any(axis=1).any():
        raise ValueError(
            "Violations found post TRANSFORM MODEL.\n"
            f"{violations_df[violations_df.any(axis=1)]}"
        )


def _validate_date_dim(data: pd.DataFrame) -> None:
    # -------------------------------------------------------------------------------
    # Normalise column values
    # -------------------------------------------------------------------------------
    date = pd.to_datetime(data["date"], errors="coerce")
    year = data["year"]
    month = data["month"]
    day = data["day"]
    day_of_week = data["day_of_week"]
    is_weekend = data["is_weekend"]

    today = pd.Timestamp.today().normalize()

    # -------------------------------------------------------------------------------
    # validations
    # -------------------------------------------------------------------------------
    invalid_date = (date.isna()) | (date < pd.Timestamp("2000-01-01")) | (date > today)
    invalid_year = (year < 2000) | (year > today.year)
    invalid_month = (month < 1) | (month > 12)

    is_leap = (year % 400 == 0) | ((year % 4 == 0) & (year % 100 != 0))
    invalid_feb_leap = is_leap & (month == 2) & ((day < 1) | (day > 29))
    invalid_feb_non_leap = (~is_leap) & (month == 2) & ((day < 1) | (day > 28))

    invalid_30_day_months = month.isin([4, 6, 9, 11]) & ((day < 1) | (day > 30))
    invalid_31_day_months = ~month.isin([2, 4, 6, 9, 11]) & ((day < 1) | (day > 31))

    invalid_day = (
            invalid_feb_leap
            | invalid_feb_non_leap
            | invalid_30_day_months
            | invalid_31_day_months
    )

    invalid_day_of_week = ~day_of_week.isin(
        ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    )

    invalid_weekend = day_of_week.isin(["Saturday", "Sunday"]) & (is_weekend != 1)
    invalid_non_weekend = ~day_of_week.isin(["Saturday", "Sunday"]) & (is_weekend != 0)

    # -------------------------------------------------------------------------------
    # aggregate violations
    # -------------------------------------------------------------------------------
    violations_df = pd.DataFrame({
        "date": invalid_date,
        "year": invalid_year,
        "month": invalid_month,
        "day": invalid_day,
        "day_of_week": invalid_day_of_week,
        "is_weekend": invalid_weekend | invalid_non_weekend
    })

    if violations_df.any(axis=1).any():
        raise ValueError(
            "Violations found post TRANSFORM MODEL.\n"
            f"{violations_df[violations_df.any(axis=1)]}"
        )


def _validate_return_reason_dim(data: pd.DataFrame) -> None:
    """
    V3 Validation for return_reason_dim
    - Validates reason_category and is_customer_fault using config-driven rules
    - First-match-wins logic (priority order already enforced in config)
    """

    # ---------------------------------------------------------------------------
    # Fetch config
    # ---------------------------------------------------------------------------
    cfg = uh.get_config_data("return_reason_dim")
    rules = cfg["rules"]
    default_rule = cfg["default"]

    return_reason = data["return_reason"].fillna("").str.strip()
    reason_category = data["reason_category"]
    is_customer_fault = data["is_customer_fault"]

    violations = []

    # ---------------------------------------------------------------------------
    # Rule-based validation (top → bottom)
    # ---------------------------------------------------------------------------
    for rule in rules:
        pattern = "|".join(rule["keywords"])

        rule_match = return_reason.str.contains(
            pattern, case=False, na=False
        )

        invalid = rule_match & (
            (reason_category != rule["reason_category"]) |
            (is_customer_fault != rule["is_customer_fault"])
        )

        if invalid.any():
            violations.append(
                data.loc[
                    invalid,
                    ["order_id", "return_reason", "reason_category", "is_customer_fault"]
                ]
            )

    # ---------------------------------------------------------------------------
    # Default rule validation (no keyword matched)
    # ---------------------------------------------------------------------------
    any_rule_matched = pd.Series(False, index=data.index)
    for rule in rules:
        any_rule_matched |= return_reason.str.contains(
            "|".join(rule["keywords"]), case=False, na=False
        )

    default_invalid = (~any_rule_matched) & (
        (reason_category != default_rule["reason_category"]) |
        (is_customer_fault != default_rule["is_customer_fault"])
    )

    if default_invalid.any():
        violations.append(
            data.loc[
                default_invalid,
                ["order_id", "return_reason", "reason_category", "is_customer_fault"]
            ]
        )

    # ---------------------------------------------------------------------------
    # Raise if violations exist
    # ---------------------------------------------------------------------------
    if violations:
        violations_df = pd.concat(violations, ignore_index=True)
        raise ValueError(
            "V3 Validation Failed: return_reason_dim violations found\n"
            f"{violations_df}"
        )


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
