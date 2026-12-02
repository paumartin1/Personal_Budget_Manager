import csv

from datetime import date
from math import isfinite
from pathlib import Path

import pandas as pd


from .validation import CATEGORIES, FIELDNAMES


ALLOWED_CURRENCIES = {"EUR", "USD"}


def check_csv_structure(path):
    try:
        with path.open("r", encoding="utf-8", newline="") as file:
            reader = csv.reader(file, strict=True)

            header = next((row for row in reader if row), [])

            if len(header) != len(set(header)):
                raise ValueError("Duplicate column names in CSV")

            for row in reader:
                if len(row) > len(header):
                    raise ValueError(
                        f"Malformed CSV near line {reader.line_num}: "
                        "too many fields"
                    )

    except csv.Error as error:
        raise ValueError(f"Malformed CSV: {error}") from error



def load_and_validate(file_path):
    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(f"CSV file not found: {path}")

    check_csv_structure(path)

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

    df = df[FIELDNAMES].copy().fillna("")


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

        if not (
            identifier.startswith("T")
            and identifier[1:].isascii()
            and identifier[1:].isdigit()
        ):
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


def expense_ranking(valid):
    expenses = valid.loc[valid["kind"] == "expense"].copy()

    ranking = expenses.groupby(
        ["currency", "category"], as_index=False
    ).agg(
        total_expenses=("amount", "sum")
    )

    ranking["percentage"] = pd.Series(
        index=ranking.index, dtype="object"
    )

    for currency in valid["currency"].unique():
        mask = ranking["currency"] == currency
        total = ranking.loc[mask, "total_expenses"].sum()

        if total > 0:
            ranking.loc[mask, "percentage"] = (
                100 * ranking.loc[mask, "total_expenses"] / total
            ).round(2)
        else:
            no_expenses = pd.DataFrame([{
                "currency": currency,
                "category": "N/A",
                "total_expenses": 0.0,
                "percentage": "N/A"
            }])

            ranking = pd.concat(
                [ranking, no_expenses], ignore_index=True
            )

    return ranking.sort_values(
        ["currency", "total_expenses", "category"],
        ascending=[True, False, True]
    ).reset_index(drop=True)



def filter_transactions(valid, month=None, category=None):
    filtered = valid.copy()

    if month is not None:
        try:
            parsed_month = date.fromisoformat(month + "-01")
        except ValueError:
            raise ValueError("Month must be YYYY-MM")

        if parsed_month.strftime("%Y-%m") != month:
            raise ValueError("Month must be YYYY-MM")

        months = (
            pd.to_datetime(filtered["date"])
            .dt.to_period("M")
            .astype(str)
        )

        filtered = filtered.loc[months == month]

    if category is not None:
        category = category.strip().lower()

        if category not in CATEGORIES:
            raise ValueError(f"Unknown category: {category}")

        filtered = filtered.loc[
            filtered["category"] == category
        ]

    return filtered.reset_index(drop=True)


def export_reports(valid, source_file, output_dir):
    source = Path(source_file).resolve()
    folder = Path(output_dir)

    monthly_path = folder / "monthly_summary.csv"
    ranking_path = folder / "expense_ranking.csv"

    for path in [monthly_path, ranking_path]:
        if path.resolve() == source:
            raise ValueError("Cannot overwrite the original transaction file")

        if path.exists() and source.exists():
            if path.samefile(source):
                raise ValueError(
                    "Cannot overwrite the original transaction file"
                )

    folder.mkdir(parents=True, exist_ok=True)

    monthly = monthly_summary(valid)
    ranking = expense_ranking(valid)

    monthly.to_csv(
        monthly_path,
        index=False,
        encoding="utf-8"
    )

    ranking.to_csv(
        ranking_path,
        index=False,
        encoding="utf-8"
    )

    return monthly_path, ranking_path




