
import tempfile
import unittest
from pathlib import Path

from src.budget_manager.pandas_analysis import ( load_and_validate, overview_by_currency, monthly_summary)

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




if __name__ == "__main__":
    unittest.main()
