
from datetime import date
from math import isfinite
from pathlib import Path

import pandas as pd

from .validation import CATEGORIES, FIELDNAMES


ALLOWED_CURRENCIES = {"EUR", "USD"}


def load_and_validate(file_path):
    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(f"CSV file not found: {path}")

    try:
        df = pd.read_csv(
            path,
            sep=",",
            encoding="utf-8",
            dtype=str,
            keep_default_na=False
        )
    except pd.errors.EmptyDataError:
        raise ValueError("The CSV file is empty")

    missing = [column for column in FIELDNAMES if column not in df.columns]

    if missing:
        raise ValueError(f"Missing columns: {', '.join(missing)}")

    if df.empty:
        raise ValueError("The CSV contains no transactions")

    df = df[FIELDNAMES].copy()

    duplicate_ids = df["id"].str.strip().duplicated(keep=False)

    valid_indices = []
    invalid_indices = []
    errors = {}

    for index, row in df.iterrows():
        reasons = []

        identifier = row["id"].strip()
        transaction_date = row["date"].strip()
        kind = row["kind"].strip().lower()
        category = row["category"].strip().lower()
        currency = row["currency"].strip().upper()

        if not (identifier.startswith("T") and identifier[1:].isdigit()):
            reasons.append("Invalid transaction ID")

        if duplicate_ids.loc[index]:
            reasons.append("Duplicate transaction ID")

        try:
            parsed_date = date.fromisoformat(transaction_date)

            if parsed_date.isoformat() != transaction_date:
                reasons.append("Invalid date format")

        except ValueError:
            reasons.append("Invalid date")

        if kind not in {"income", "expense"}:
            reasons.append("Invalid transaction kind")

        if category not in CATEGORIES:
            reasons.append("Unknown category")

        try:
            amount = float(row["amount"])

            if not isfinite(amount) or amount <= 0:
                reasons.append("Amount must be positive and finite")

        except (ValueError, TypeError):
            reasons.append("Invalid amount")

        if currency not in ALLOWED_CURRENCIES:
            reasons.append("Unsupported currency")

        if reasons:
            invalid_indices.append(index)
            errors[index] = "; ".join(reasons)
        else:
            valid_indices.append(index)

    valid = df.loc[valid_indices].copy()

    valid["id"] = valid["id"].str.strip()
    valid["date"] = valid["date"].str.strip()
    valid["kind"] = valid["kind"].str.strip().str.lower()
    valid["category"] = valid["category"].str.strip().str.lower()
    valid["currency"] = valid["currency"].str.strip().str.upper()
    valid["amount"] = valid["amount"].astype(float)

    invalid = df.loc[invalid_indices].copy()
    invalid.insert(0, "csv_row", [index + 2 for index in invalid_indices])
    invalid["reason"] = [errors[index] for index in invalid_indices]

    return valid, invalid


def overview_by_currency(valid):
    df = valid.copy()

    df["income_amount"] = (
        df["amount"] * (df["kind"] == "income")
    )

    df["expense_amount"] = (
        df["amount"] * (df["kind"] == "expense")
    )

    overview = df.groupby("currency", as_index=False).agg(
        transactions=("id", "size"),
        total_income=("income_amount", "sum"),
        total_expenses=("expense_amount", "sum")
    )

    overview["balance"] = (
        overview["total_income"] - overview["total_expenses"]
    )

    return overview.sort_values("currency").reset_index(drop=True)


def monthly_summary(valid):
    df = valid.copy()

    df["month"] = (
        pd.to_datetime(df["date"])
        .dt.to_period("M")
        .astype(str)
    )

    df["income_amount"] = (
        df["amount"] * (df["kind"] == "income")
    )

    df["expense_amount"] = (
        df["amount"] * (df["kind"] == "expense")
    )

    monthly = df.groupby(
        ["month", "currency"], as_index=False
    ).agg(
        transactions=("id", "size"),
        total_income=("income_amount", "sum"),
        total_expenses=("expense_amount", "sum")
    )

    monthly["balance"] = (
        monthly["total_income"] - monthly["total_expenses"]
    )

    return monthly.sort_values(
        ["month", "currency"]
    ).reset_index(drop=True)


