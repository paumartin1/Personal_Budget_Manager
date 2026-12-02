
import tempfile
import unittest

from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from pathlib import Path

from src.budget_manager.cli import main


DATA = Path(__file__).resolve().parents[1] / "data"


class AnalysisCLITests(unittest.TestCase):

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = Path(self.folder.name)

    def test_cli_analyze(self):
        output = StringIO()

        with redirect_stdout(output):
            result = main([
                "--data",
                str(DATA / "practice2_transactions.csv"),
                "analyze"
            ])

        self.assertEqual(result, 0)
        self.assertIn("Valid transactions: 24", output.getvalue())
        self.assertIn("Invalid transactions: 0", output.getvalue())
        self.assertIn("FINANCIAL OVERVIEW", output.getvalue())
        self.assertIn("MONTHLY SUMMARY", output.getvalue())
        self.assertIn("EXPENSE RANKING", output.getvalue())
        self.assertIn("2930.0", output.getvalue())

    def test_cli_filter(self):
        output = StringIO()

        with redirect_stdout(output):
            result = main([
                "--data",
                str(DATA / "practice2_transactions.csv"),
                "filter",
                "--month", "2026-10",
                "--category", "food"
            ])

        self.assertEqual(result, 0)
        self.assertIn("Matching transactions: 3", output.getvalue())
        self.assertIn("T003", output.getvalue())
        self.assertIn("T008", output.getvalue())
        self.assertIn("T010", output.getvalue())
        self.assertNotIn("T015", output.getvalue())

    def test_cli_filter_no_matches(self):
        output = StringIO()

        with redirect_stdout(output):
            result = main([
                "--data",
                str(DATA / "practice2_transactions.csv"),
                "filter",
                "--month", "2026-12"
            ])

        self.assertEqual(result, 0)
        self.assertIn("Matching transactions: 0", output.getvalue())
        self.assertIn(
            "No transactions match the selected filters.",
            output.getvalue()
        )

    def test_cli_invalid_month(self):
        output = StringIO()
        errors = StringIO()

        with redirect_stdout(output), redirect_stderr(errors):
            result = main([
                "--data",
                str(DATA / "practice2_transactions.csv"),
                "filter",
                "--month", "2026-13"
            ])

        self.assertEqual(result, 1)
        self.assertIn("Month must be YYYY-MM", errors.getvalue())

    def test_cli_invalid_transactions(self):
        output = StringIO()
        errors = StringIO()

        with redirect_stdout(output), redirect_stderr(errors):
            result = main([
                "--data",
                str(DATA / "practice2_invalid.csv"),
                "analyze"
            ])

        self.assertEqual(result, 1)
        self.assertIn("Valid transactions: 0", output.getvalue())
        self.assertIn("Invalid transactions: 7", output.getvalue())
        self.assertIn(
            "No valid transactions available for analysis.",
            output.getvalue()
        )
        self.assertIn("Duplicate transaction ID", errors.getvalue())
        self.assertIn("Invalid date", errors.getvalue())

    def test_cli_mixed_transactions(self):
        source = self.path / "mixed.csv"

        source.write_text(
            "id,date,kind,category,amount,currency\n"
            "T001,2026-10-01,income,salary,1000,EUR\n"
            "T002,2026-10-02,expense,food,-50,EUR\n",
            encoding="utf-8"
        )

        output = StringIO()
        errors = StringIO()

        with redirect_stdout(output), redirect_stderr(errors):
            result = main([
                "--data", str(source),
                "analyze"
            ])

        self.assertEqual(result, 0)
        self.assertIn("Valid transactions: 1", output.getvalue())
        self.assertIn("Invalid transactions: 1", output.getvalue())
        self.assertIn("FINANCIAL OVERVIEW", output.getvalue())
        self.assertIn("N/A", output.getvalue())
        self.assertIn("positive and finite", errors.getvalue())

    def test_cli_missing_file(self):
        errors = StringIO()

        with redirect_stderr(errors):
            result = main([
                "--data",
                str(self.path / "nonexistent.csv"),
                "analyze"
            ])

        self.assertEqual(result, 1)
        self.assertIn("CSV file not found", errors.getvalue())

    def test_cli_export(self):
        output = StringIO()
        reports = self.path / "reports"

        with redirect_stdout(output):
            result = main([
                "--data",
                str(DATA / "practice2_transactions.csv"),
                "export",
                "--output-dir", str(reports)
            ])

        self.assertEqual(result, 0)

        self.assertTrue(
            (reports / "monthly_summary.csv").is_file()
        )
        self.assertTrue(
            (reports / "expense_ranking.csv").is_file()
        )

        self.assertIn(
            "Monthly summary exported to:",
            output.getvalue()
        )
        self.assertIn(
            "Expense ranking exported to:",
            output.getvalue()
        )

    def test_cli_export_failure(self):
        destination = self.path / "invalid_directory"

        destination.write_text(
            "This is a file, not a directory",
            encoding="utf-8"
        )

        output = StringIO()
        errors = StringIO()

        with redirect_stdout(output), redirect_stderr(errors):
            result = main([
                "--data",
                str(DATA / "practice2_transactions.csv"),
                "export",
                "--output-dir", str(destination)
            ])

        self.assertEqual(result, 1)
        self.assertIn("Error:", errors.getvalue())


if __name__ == "__main__":
    unittest.main()
