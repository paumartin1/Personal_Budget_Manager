
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from src.budget_manager.pandas_analysis import (
    load_and_validate,
    overview_by_currency,
    monthly_summary,
    expense_ranking,
    filter_transactions,
    export_reports
)

DATA = Path(__file__).resolve().parents[1] / "data"


class PandasValidationTests(unittest.TestCase):

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = Path(self.folder.name) / "test.csv"

    def test_valid_transactions(self):
        valid, invalid = load_and_validate(
            DATA / "practice2_transactions.csv"
        )

        self.assertEqual(len(valid), 24)
        self.assertEqual(len(invalid), 0)
        self.assertEqual(
            valid["currency"].value_counts().to_dict(),
            {"EUR": 16, "USD": 8}
        )
        self.assertEqual(valid.iloc[0]["amount"], 2500.0)

    def test_invalid_transactions(self):
        valid, invalid = load_and_validate(
            DATA / "practice2_invalid.csv"
        )

        self.assertEqual(len(valid), 0)
        self.assertEqual(len(invalid), 7)
        self.assertEqual(
            invalid["csv_row"].tolist(),
            [2, 3, 4, 5, 6, 7, 8]
        )

    def test_duplicate_ids(self):
        _, invalid = load_and_validate(
            DATA / "practice2_invalid.csv"
        )

        duplicates = invalid[
            invalid["reason"].str.contains("Duplicate transaction ID")
        ]

        self.assertEqual(len(duplicates), 2)

    def test_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            load_and_validate(self.path)

    def test_missing_columns(self):
        self.path.write_text(
            "id,date,kind,category,amount\n"
            "T001,2026-11-01,expense,food,10\n",
            encoding="utf-8"
        )

        with self.assertRaisesRegex(ValueError, "Missing columns: currency"):
            load_and_validate(self.path)

    def test_empty_dataset(self):
        self.path.write_text(
            "id,date,kind,category,amount,currency\n",
            encoding="utf-8"
        )

        with self.assertRaisesRegex(ValueError, "no transactions"):
            load_and_validate(self.path)

    def test_completely_empty_file(self):
        self.path.write_text("", encoding="utf-8")

        with self.assertRaisesRegex(ValueError, "CSV file is empty"):
            load_and_validate(self.path)

    def test_mixed_valid_and_invalid_rows(self):
        self.path.write_text(
            "id,date,kind,category,amount,currency\n"
            "T100,2026-11-01,expense,food,12.50,EUR\n"
            "T101,2026-11-02,expense,food,-5,EUR\n",
            encoding="utf-8"
        )

        valid, invalid = load_and_validate(self.path)

        self.assertEqual(len(valid), 1)
        self.assertEqual(len(invalid), 1)
        self.assertEqual(valid.iloc[0]["amount"], 12.50)
        self.assertEqual(invalid.iloc[0]["csv_row"], 3)
        self.assertIn("positive and finite", invalid.iloc[0]["reason"])

        # Validation must not change the original CSV
        self.assertIn("-5,EUR", self.path.read_text(encoding="utf-8"))


    def test_overview_by_currency(self):
        valid, _ = load_and_validate(
            DATA / "practice2_transactions.csv"
        )

        overview = overview_by_currency(valid)
        overview = overview.set_index("currency")

        self.assertEqual(overview.loc["EUR", "transactions"], 16)
        self.assertEqual(overview.loc["USD", "transactions"], 8)

        self.assertAlmostEqual(
            overview.loc["EUR", "total_income"], 5350.0
        )
        self.assertAlmostEqual(
            overview.loc["EUR", "total_expenses"], 2420.0
        )
        self.assertAlmostEqual(
            overview.loc["EUR", "balance"], 2930.0
        )

        self.assertAlmostEqual(
            overview.loc["USD", "total_income"], 2100.0
        )
        self.assertAlmostEqual(
            overview.loc["USD", "total_expenses"], 1100.0
        )
        self.assertAlmostEqual(
            overview.loc["USD", "balance"], 1000.0
        )

    def test_overview_without_expenses(self):
        valid, _ = load_and_validate(
            DATA / "practice2_transactions.csv"
        )

        income_only = valid.loc[
            (valid["kind"] == "income")
            & (valid["currency"] == "EUR")
        ].copy()

        overview = overview_by_currency(income_only)

        self.assertEqual(len(overview), 1)
        self.assertEqual(overview.iloc[0]["transactions"], 4)
        self.assertEqual(overview.iloc[0]["total_expenses"], 0)
        self.assertAlmostEqual(overview.iloc[0]["balance"], 5350.0)

    
    def test_monthly_summary(self):
        valid, _ = load_and_validate(
            DATA / "practice2_transactions.csv"
        )

        monthly = monthly_summary(valid)
        monthly = monthly.set_index(["month", "currency"])

        expected = {
            ("2026-10", "EUR"): (8, 2650.0, 1190.0, 1460.0),
            ("2026-10", "USD"): (4, 1000.0, 530.0, 470.0),
            ("2026-11", "EUR"): (8, 2700.0, 1230.0, 1470.0),
            ("2026-11", "USD"): (4, 1100.0, 570.0, 530.0)
        }

        self.assertEqual(len(monthly), 4)

        for key, values in expected.items():
            row = monthly.loc[key]

            self.assertEqual(row["transactions"], values[0])
            self.assertAlmostEqual(row["total_income"], values[1])
            self.assertAlmostEqual(row["total_expenses"], values[2])
            self.assertAlmostEqual(row["balance"], values[3])

        self.assertNotIn("month", valid.columns)

    
    def test_expense_ranking(self):
        valid, _ = load_and_validate(
            DATA / "practice2_transactions.csv"
        )

        ranking = expense_ranking(valid)

        eur = ranking.loc[ranking["currency"] == "EUR"]
        usd = ranking.loc[ranking["currency"] == "USD"]

        self.assertEqual(len(eur), 5)
        self.assertEqual(len(usd), 3)

        self.assertEqual(eur.iloc[0]["category"], "housing")
        self.assertEqual(eur.iloc[0]["total_expenses"], 1700.0)
        self.assertAlmostEqual(eur.iloc[0]["percentage"], 70.25)

        self.assertEqual(usd.iloc[0]["category"], "housing")
        self.assertEqual(usd.iloc[0]["total_expenses"], 820.0)
        self.assertAlmostEqual(usd.iloc[0]["percentage"], 74.55)

        self.assertAlmostEqual(eur["total_expenses"].sum(), 2420.0)
        self.assertAlmostEqual(usd["total_expenses"].sum(), 1100.0)

    def test_expense_ranking_without_expenses(self):
        valid, _ = load_and_validate(
            DATA / "practice2_transactions.csv"
        )

        income_only = valid.loc[
            valid["kind"] == "income"
        ].copy()

        ranking = expense_ranking(income_only)

        self.assertEqual(len(ranking), 2)
        self.assertTrue((ranking["total_expenses"] == 0).all())
        self.assertTrue((ranking["percentage"] == "N/A").all())
        self.assertTrue((ranking["category"] == "N/A").all())


    def test_monthly_summary_empty(self):
        valid, _ = load_and_validate(
            DATA / "practice2_transactions.csv"
        )

        empty = valid.iloc[0:0]
        result = monthly_summary(empty)

        self.assertTrue(result.empty)
        self.assertEqual(
            result.columns.tolist(),
            [
                "month",
                "currency",
                "transactions",
                "total_income",
                "total_expenses",
                "balance"
            ]
        )

    
    def test_filter_by_month(self):
        valid, _ = load_and_validate(
            DATA / "practice2_transactions.csv"
        )

        filtered = filter_transactions(
            valid, month="2026-10"
        )

        self.assertEqual(len(filtered), 12)
        self.assertTrue(
            filtered["date"].str.startswith("2026-10").all()
        )
        self.assertEqual(len(valid), 24)

    def test_filter_by_category(self):
        valid, _ = load_and_validate(
            DATA / "practice2_transactions.csv"
        )

        filtered = filter_transactions(
            valid, category="food"
        )

        self.assertEqual(len(filtered), 6)
        self.assertTrue(
            (filtered["category"] == "food").all()
        )

    def test_filter_by_month_and_category(self):
        valid, _ = load_and_validate(
            DATA / "practice2_transactions.csv"
        )

        filtered = filter_transactions(
            valid,
            month="2026-10",
            category="food"
        )

        self.assertEqual(len(filtered), 3)
        self.assertEqual(
            filtered["id"].tolist(),
            ["T003", "T008", "T010"]
        )

        eur = filtered.loc[filtered["currency"] == "EUR"]
        usd = filtered.loc[filtered["currency"] == "USD"]

        self.assertAlmostEqual(eur["amount"].sum(), 155.0)
        self.assertAlmostEqual(usd["amount"].sum(), 100.0)

    def test_filter_no_matches(self):
        valid, _ = load_and_validate(
            DATA / "practice2_transactions.csv"
        )

        filtered = filter_transactions(
            valid, month="2026-12"
        )

        self.assertTrue(filtered.empty)
        self.assertEqual(
            filtered.columns.tolist(),
            valid.columns.tolist()
        )

    def test_invalid_filter_parameters(self):
        valid, _ = load_and_validate(
            DATA / "practice2_transactions.csv"
        )

        with self.assertRaisesRegex(ValueError, "Month must be"):
            filter_transactions(valid, month="2026-13")

        with self.assertRaisesRegex(ValueError, "Unknown category"):
            filter_transactions(valid, category="unknown")

    
    def test_export_and_read_back(self):
        self.path.write_bytes(
            (DATA / "practice2_transactions.csv").read_bytes()
        )

        original = self.path.read_bytes()
        valid, _ = load_and_validate(self.path)

        monthly_path, ranking_path = export_reports(
            valid,
            self.path,
            Path(self.folder.name) / "reports"
        )

        self.assertTrue(monthly_path.is_file())
        self.assertTrue(ranking_path.is_file())

        monthly = pd.read_csv(monthly_path, encoding="utf-8")
        ranking = pd.read_csv(ranking_path, encoding="utf-8")

        self.assertEqual(len(monthly), 4)
        self.assertEqual(len(ranking), 8)

        self.assertEqual(
            monthly.columns.tolist(),
            [
                "month",
                "currency",
                "transactions",
                "total_income",
                "total_expenses",
                "balance"
            ]
        )

        self.assertEqual(
            ranking.columns.tolist(),
            [
                "currency",
                "category",
                "total_expenses",
                "percentage"
            ]
        )

        monthly = monthly.set_index(["month", "currency"])

        self.assertAlmostEqual(
            monthly.loc[("2026-10", "EUR"), "balance"],
            1460.0
        )

        ranking = ranking.set_index(["currency", "category"])

        self.assertAlmostEqual(
            ranking.loc[("EUR", "housing"), "percentage"],
            70.25
        )

        self.assertEqual(self.path.read_bytes(), original)

    def test_export_protects_original_file(self):
        source = Path(self.folder.name) / "monthly_summary.csv"

        source.write_bytes(
            (DATA / "practice2_transactions.csv").read_bytes()
        )

        original = source.read_bytes()
        valid, _ = load_and_validate(source)

        with self.assertRaisesRegex(ValueError, "Cannot overwrite"):
            export_reports(valid, source, self.folder.name)

        self.assertEqual(source.read_bytes(), original)

        self.assertFalse(
            (Path(self.folder.name) / "expense_ranking.csv").exists()
        )

    def test_export_write_failure(self):
        source = DATA / "practice2_transactions.csv"
        valid, _ = load_and_validate(source)

        self.path.write_text("Not a directory", encoding="utf-8")

        with self.assertRaises(OSError):
            export_reports(valid, source, self.path)

    def test_export_without_expenses(self):
        source = DATA / "practice2_transactions.csv"
        valid, _ = load_and_validate(source)

        income_only = valid.loc[
            valid["kind"] == "income"
        ].copy()

        _, ranking_path = export_reports(
            income_only,
            source,
            self.folder.name
        )

        ranking = pd.read_csv(
            ranking_path,
            encoding="utf-8",
            keep_default_na=False
        )

        self.assertEqual(len(ranking), 2)
        self.assertTrue((ranking["total_expenses"] == 0).all())
        self.assertTrue((ranking["percentage"] == "N/A").all())

    
    def test_missing_values(self):
        self.path.write_text(
            "id,date,kind,category,amount,currency\n"
            "T001,2026-10-01,expense,food,20,EUR\n"
            "T002,2026-10-02,expense,food,,EUR\n"
            "T003,2026-10-03,expense,food,15\n"
            "T004,,expense,food,10,EUR\n",
            encoding="utf-8"
        )

        valid, invalid = load_and_validate(self.path)

        self.assertEqual(len(valid), 1)
        self.assertEqual(len(invalid), 3)

        invalid = invalid.set_index("id")

        self.assertIn("Invalid amount", invalid.loc["T002", "reason"])
        self.assertIn(
            "Unsupported currency",
            invalid.loc["T003", "reason"]
        )
        self.assertIn("Invalid date", invalid.loc["T004", "reason"])

    def test_invalid_id_and_currency(self):
        self.path.write_text(
            "id,date,kind,category,amount,currency\n"
            "X001,2026-10-01,expense,food,20,EUR\n"
            "T002,2026-10-02,expense,food,30,GBP\n",
            encoding="utf-8"
        )

        valid, invalid = load_and_validate(self.path)

        self.assertTrue(valid.empty)
        self.assertEqual(len(invalid), 2)

        self.assertIn(
            "Invalid transaction ID",
            invalid.iloc[0]["reason"]
        )

        self.assertIn(
            "Unsupported currency",
            invalid.iloc[1]["reason"]
        )

    def test_csv_too_many_fields(self):
        self.path.write_text(
            "id,date,kind,category,amount,currency\n"
            "T001,2026-10-01,expense,food,20,EUR,extra\n",
            encoding="utf-8"
        )

        with self.assertRaisesRegex(ValueError, "Malformed CSV"):
            load_and_validate(self.path)

    def test_duplicate_column_names(self):
        self.path.write_text(
            "id,date,kind,category,amount,currency,amount\n"
            "T001,2026-10-01,expense,food,20,EUR,30\n",
            encoding="utf-8"
        )

        with self.assertRaisesRegex(ValueError, "Duplicate column"):
            load_and_validate(self.path)

    def test_malformed_csv_quotes(self):
        self.path.write_text(
            "id,date,kind,category,amount,currency\n"
            'T001,2026-10-01,expense,"food,20,EUR\n',
            encoding="utf-8"
        )

        with self.assertRaisesRegex(ValueError, "Malformed CSV"):
            load_and_validate(self.path)







if __name__ == "__main__":
    unittest.main()
