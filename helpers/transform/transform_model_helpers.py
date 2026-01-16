"""
------------------------------------------------------------------------------------
Module Name: transform_model
------------------------------------------------------------------------------------
This module contains **Transform Model (T2) builder functions** responsible for
constructing **dimension and fact tables** from cleaned (T1) data.

Each builder:
- Assumes Transform Clean (T1) is already completed
- Produces **derived columns only**
- Does NOT perform validation (handled separately in V3/V4)
- Applies deterministic, config-driven transformations
- Returns a DataFrame ready for post-transform validation or load

The functions are intentionally **granular and table-specific** to maintain
clear data contracts between modeling, validation, and load stages.

------------------------------------------------------------------------------------
Responsibilities
------------------------------------------------------------------------------------
- Build fact and dimension tables using T2 logic
- Derive surrogate keys, measures, flags, and attributes
- Apply config-driven mappings and business derivations
- Preserve traceability through structured logging

------------------------------------------------------------------------------------
Design Notes
------------------------------------------------------------------------------------
- Operates on pandas DataFrames
- No mutation of input DataFrames beyond scoped copies
- No validation or error correction logic included
- Comments inside functions are preserved intentionally
------------------------------------------------------------------------------------
"""

import logging
from typing import List

import pandas as pd


def build_order_fulfillment_fact(
        data: pd.DataFrame,
        expected_columns: List[str],
        logger: logging.Logger,
        **kwargs
) -> pd.DataFrame:
    """
    Purpose: Build order_fulfillment_fact with T2-derived columns only.

    Scope:
        - Assumes T1 (type casting + null handling) already completed
        - No validations here (handled separately in V3/V4)
        - No business logic implemented in this skeleton

    :param data: Cleaned source DataFrame
    :param expected_columns: Base columns required for fact construction
    :param logger: Shared ETL logger
    :param kwargs: Dimension tables, derived columns, and lookup inputs
    :return: order_fulfillment_fact DataFrame
    """
    logger.info("Building order_fulfillment_fact.")

    data = data[expected_columns].copy()

    # ------------------------------------------------------------------
    # Extract kwargs
    # ------------------------------------------------------------------
    customers_dim = kwargs["customers_dim"]
    products_dim = kwargs["products_dim"]
    carrier_dim = kwargs["carrier_dim"]
    return_reason_dim = kwargs["return_reason_dim"]
    derived_columns = kwargs["derived_columns"]

    # ------------------------------------------------------------------
    # Date key derivations
    # ------------------------------------------------------------------
    data["order_date_key"] = data["order_ts"].dt.strftime("%Y%m%d").astype(int)
    data["ship_date_key"] = data["shipped_ts"].dt.strftime("%Y%m%d").astype(int)
    data["delivery_date_key"] = data["delivered_ts"].dt.strftime("%Y%m%d").astype(int)

    # ------------------------------------------------------------------
    # Dimension key lookups (surrogate keys)
    # ------------------------------------------------------------------
    merged_df = pd.merge(data, customers_dim, "left", "customer_id")
    merged_df = pd.merge(merged_df, products_dim, "left", "product_id")
    merged_df = pd.merge(merged_df, carrier_dim, "left", "carrier_id")

    merged_df["customer_key"] = merged_df["customer_id"]
    merged_df["product_key"] = merged_df["product_id"]
    merged_df["carrier_key"] = merged_df["carrier_id"]

    # ------------------------------------------------------------------
    # Measure derivations
    # ------------------------------------------------------------------
    merged_df["gross_amount"] = merged_df["qty"] * merged_df["unit_price"]
    merged_df["fulfillment_days"] = (
            merged_df["delivered_ts"] - merged_df["order_ts"]
    ).dt.days

    # ------------------------------------------------------------------
    # SLA-based flags
    # ------------------------------------------------------------------
    merged_df["is_delayed"] = (
            merged_df["fulfillment_days"] > merged_df["sla_days"]
    ).astype(int)

    # ------------------------------------------------------------------
    # Return flag
    # ------------------------------------------------------------------
    # is_returned ← order_id exists in return_reason_dim
    merged_df["is_returned"] = (
        merged_df["order_id"].isin(return_reason_dim["order_id"])
    ).astype(int)

    logger.info("Build completed for order_fulfillment_fact.")

    return merged_df[derived_columns + ["order_id"]]


def build_customers_dim(
        data: pd.DataFrame,
        expected_columns: List[str],
        logger: logging.Logger,
        **kwargs
) -> pd.DataFrame:
    """
    Purpose: Build customers_dim with derived customer attributes.

    :param data: Cleaned source DataFrame
    :param expected_columns: Base columns required for dimension
    :param logger: Shared ETL logger
    :param kwargs: Optional runtime/config inputs
    :return: customers_dim DataFrame
    """
    logger.info("Building customers_dim.")

    data = data[expected_columns].copy()

    # ------------------------------------------------------------------
    # customer_full_name
    # ------------------------------------------------------------------
    data["customer_full_name"] = (
            data["first_name"].fillna("").str.strip()
            + " "
            + data["last_name"].fillna("").str.strip()
    ).str.strip()

    # ------------------------------------------------------------------
    # email_domain (safe extraction)
    # ------------------------------------------------------------------
    email_clean = data["email"].fillna("").str.strip()
    data["email_domain"] = email_clean.str.split("@").str[-1]

    # ------------------------------------------------------------------
    # customer_tenure_days (INTEGER DAYS)
    # ------------------------------------------------------------------
    run_date = pd.Timestamp.utcnow()
    signup_dt = pd.to_datetime(data["signup_date"], utc=True, errors="coerce")

    data["customer_tenure_days"] = (
        (run_date - signup_dt).dt.days
    )

    # ------------------------------------------------------------------
    # customer_tenure_bucket (LOCKED LABELS)
    # ------------------------------------------------------------------
    data["customer_tenure_bucket"] = ">365"  # default

    bucket1 = data["customer_tenure_days"].between(0, 30, inclusive="both")
    bucket2 = data["customer_tenure_days"].between(31, 180, inclusive="both")
    bucket3 = data["customer_tenure_days"].between(181, 365, inclusive="both")

    data.loc[bucket1, "customer_tenure_bucket"] = "0–30"
    data.loc[bucket2, "customer_tenure_bucket"] = "31–180"
    data.loc[bucket3, "customer_tenure_bucket"] = "181–365"

    logger.info("Build completed for customers_dim.")
    return data


def build_products_dim(
        data: pd.DataFrame,
        expected_columns: List[str],
        logger: logging.Logger,
        **kwargs
) -> pd.DataFrame:
    """
    Purpose: Build products_dim with pricing and category attributes.

    :param data: Cleaned source DataFrame
    :param expected_columns: Base columns required for dimension
    :param logger: Shared ETL logger
    :param kwargs: Runtime configuration (e.g., premium_threshold)
    :return: products_dim DataFrame
    """
    logger.info("Building products_dim.")

    data = data[expected_columns].copy()
    premium_threshold = kwargs["premium_threshold"]

    # ------------------------------------------------------------------
    # Normalize category
    # ------------------------------------------------------------------
    data["category_normalized"] = data["category"].str.strip().str.upper()

    # ------------------------------------------------------------------
    # Assign price band
    # ------------------------------------------------------------------
    budget_band = data["unit_price"] < 500
    low_band = (data["unit_price"] >= 500) & (data["unit_price"] < 2000)
    mid_band = (data["unit_price"] >= 2000) & (data["unit_price"] < 10000)

    data["price_band"] = "high"
    data.loc[low_band, "price_band"] = "low"
    data.loc[budget_band, "price_band"] = "budget"
    data.loc[mid_band, "price_band"] = "mid"

    # ------------------------------------------------------------------
    # Assign is_premium_product
    # ------------------------------------------------------------------
    data["is_premium_product"] = (data["unit_price"] >= premium_threshold).astype(int)

    logger.info("Build completed for products_dim.")
    return data


def build_carriers_dim(
        data: pd.DataFrame,
        expected_columns: List[str],
        logger: logging.Logger,
        **kwargs
) -> pd.DataFrame:
    """
    Purpose: Build carriers_dim with carrier attributes and SLA metadata.

    :param data: Cleaned source DataFrame
    :param expected_columns: Base columns required for dimension
    :param logger: Shared ETL logger
    :param kwargs: Carrier configuration (internal carriers, SLA map)
    :return: carriers_dim DataFrame
    """
    logger.info("Building carriers_dim.")

    data = data[expected_columns].copy()

    internal_carriers = kwargs["internal_carriers"]
    carrier_sla_map = kwargs["carrier_sla_map"]

    # ------------------------------------------------------------------
    # Normalize carrier name
    # ------------------------------------------------------------------
    data["carrier_name"] = data["carrier_name"].str.strip().str.lower()
    data["carrier_name_upper"] = data["carrier_name"].str.upper()

    # ------------------------------------------------------------------
    # carrier_type (config-driven)
    # ------------------------------------------------------------------
    data["carrier_type"] = "3pl"
    data.loc[
        data["carrier_name"].isin(internal_carriers), "carrier_type"
    ] = "internal"

    # ------------------------------------------------------------------
    # sla_days (config-driven lookup)
    # ------------------------------------------------------------------
    data["sla_days"] = data["carrier_name"].map(carrier_sla_map)

    logger.info("Build completed for carriers_dim.")
    return data


def build_return_reason_dim(
        data: pd.DataFrame,
        expected_columns: List[str],
        logger: logging.Logger,
        **kwargs
) -> pd.DataFrame:
    """
    Purpose: Build return_reason_dim using rule-based categorization.

    :param data: Cleaned source DataFrame
    :param expected_columns: Base columns required for dimension
    :param logger: Shared ETL logger
    :param kwargs: Rule definitions for reason categorization
    :return: return_reason_dim DataFrame
    """
    logger.info("Building return_reason_dim.")

    data = data[expected_columns].copy()
    rules = kwargs["return_reason_rules_map"]

    # ------------------------------------------------------------------
    # Initialize defaults (apply once)
    # ------------------------------------------------------------------
    data["reason_category"] = "OTHER"
    data["is_customer_fault"] = 0

    matched = pd.Series(False, index=data.index)

    # ------------------------------------------------------------------
    # Apply rules in priority order
    # ------------------------------------------------------------------
    for rule in rules:
        pattern = "|".join(rule["keywords"])

        rules_match = (
            data["return_reason"].str.contains(
                pattern, case=False, na=False
            ) & ~matched
        )

        if rules_match.any():
            data.loc[rules_match, "reason_category"] = rule["reason_category"]
            data.loc[rules_match, "is_customer_fault"] = rule["is_customer_fault"]
            matched |= rules_match

    logger.info("Build completed for return_reason_dim")
    return data


def build_date_dim(
        min_order_date: pd.Timestamp,
        max_order_date: pd.Timestamp,
        logger: logging.Logger
) -> pd.DataFrame:
    """
    Purpose: Build date_dim covering a continuous date range.

    :param min_order_date: Minimum order date observed
    :param max_order_date: Maximum order date observed
    :param logger: Shared ETL logger
    :return: date_dim DataFrame
    """
    logger.info("Building date_dim.")

    dates = pd.date_range(start=min_order_date, end=max_order_date)
    date_dim = pd.DataFrame({"date": dates})

    date_dim["year"] = date_dim["date"].dt.year
    date_dim["month"] = date_dim["date"].dt.month
    date_dim["day"] = date_dim["date"].dt.day
    date_dim["day_of_week"] = date_dim["date"].dt.day_of_week
    date_dim["is_weekend"] = date_dim["day_of_week"].isin([5, 6])

    return date_dim
