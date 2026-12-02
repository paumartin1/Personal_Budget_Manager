
# Personal Budget Manager - Practice 1 & 2

Programming with Python

## Description

This project contains two releases of a Personal Budget Manager.

- **Practice 1:** Transaction management, input validation, CSV storage, financial summaries and backups.
- **Practice 2:** Data validation and financial analysis using pandas, including summaries by currency and month, expense rankings, transaction filtering and CSV report exports.

Practice 2 extends the original application while preserving the functionality of Practice 1.

## Requirements

- Python 3.14 or later
- uv
- pandas

Install the project dependencies from the repository folder:

```bash
uv sync --locked
```

The dependencies are defined in `pyproject.toml` and their resolved versions are recorded in `uv.lock`.

## How to run

Open a terminal in the project folder.

Display the available commands:

```bash
uv run python run.py --help
```

### Practice 1

Open the interactive menu:

```bash
uv run python run.py
```

Add an expense:

```bash
uv run python run.py add 18.50 --kind expense --category food
```

Display transactions:

```bash
uv run python run.py list
```

Show the financial summary:

```bash
uv run python run.py summary
```

Create a backup:

```bash
uv run python run.py backup
```

Analyze the original Practice 1 sample data:

```bash
uv run python run.py --data data/sample_transactions.csv summary
```

### Practice 2

#### Financial analysis

```bash
uv run python run.py --data data/practice2_transactions.csv analyze
```

The command displays:

- Number of valid and invalid transactions.
- Financial overview by currency.
- Monthly income, expenses and balance.
- Expense ranking by category and currency.
- Percentage of total expenses represented by each category.

#### Filter transactions by month

```bash
uv run python run.py --data data/practice2_transactions.csv filter --month 2026-10
```

#### Filter transactions by category

```bash
uv run python run.py --data data/practice2_transactions.csv filter --category food
```

#### Combine month and category filters

```bash
uv run python run.py --data data/practice2_transactions.csv filter --month 2026-10 --category food
```

This example returns three transactions, with total expenses of 155 EUR and 100 USD.

The financial overview is calculated using only the matching transactions.

#### Export financial reports

```bash
uv run python run.py --data data/practice2_transactions.csv export --output-dir reports
```

The following files are generated:

- `reports/monthly_summary.csv`
- `reports/expense_ranking.csv`

Existing reports can be updated, but the original transaction file cannot be overwritten by the export operation.

#### Analyze invalid data

```bash
uv run python run.py --data data/practice2_invalid.csv analyze
```

The program identifies seven invalid transactions and displays the reasons for their rejection.

If a dataset contains both valid and invalid transactions, only the valid transactions are included in the financial calculations.

## Transaction schema

Both releases use the same CSV structure:

| Column | Description |
|---|---|
| id | Unique transaction identifier |
| date | Transaction date in YYYY-MM-DD format |
| kind | income or expense |
| category | Transaction category |
| amount | Positive and finite numerical amount |
| currency | Transaction currency |

Supported categories:

- food
- housing
- transport
- utilities
- entertainment
- salary
- other

## Data validation

Practice 1 supports EUR. Practice 2 supports EUR and USD.

Practice 2 applies the following validation rules:

- Transaction IDs must start with T followed by digits.
- All records sharing a duplicate ID are rejected.
- Dates must be valid and follow the YYYY-MM-DD format.
- Transaction types must be income or expense.
- Categories must belong to the predefined list.
- Amounts must be positive, numerical and finite.
- Currencies must be EUR or USD.
- Missing field values result in invalid transactions.
- Missing required columns, duplicate column names and malformed CSV structures result in a dataset error.

Leading and trailing whitespace is removed during validation. Transaction types and categories are converted to lowercase, and currency codes to uppercase.

Invalid transactions are reported with their identifiers, record numbers and rejection reasons. They are excluded from calculations without modifying the original CSV file.

Missing files, empty datasets and file operation errors are handled with informative messages.

## Financial calculations

All monetary calculations are performed separately for each currency. EUR and USD amounts are never added together.

The financial balance is calculated as:

Balance = Total income - Total expenses

Monthly summaries group transactions by year-month and currency.

Expense rankings group expenses by currency and category and sort them in descending order of total expenses within each currency.

The percentage for each expense category is calculated as:

Category percentage = (Category expenses / Total expenses in the same currency) * 100

When a currency has no expenses, its percentage is reported as N/A.

## Sample data

### Practice 1

- `data/transactions.csv`: working transaction file.
- `data/sample_transactions.csv`: valid sample transactions.
- `data/invalid_transactions.csv`: invalid transaction examples.

### Practice 2

- `data/practice2_transactions.csv`: 24 valid transactions, including 16 EUR and 8 USD transactions across October and November 2026.
- `data/practice2_invalid.csv`: seven invalid records, including duplicate IDs, invalid dates, invalid amounts, an invalid transaction type and an unknown category.

The datasets are synthetic and are intended to demonstrate and test the application's functionality.

## Example results and interpretation

The financial overview of the Practice 2 sample dataset is:

| Currency | Transactions | Income | Expenses | Balance |
|---|---:|---:|---:|---:|
| EUR | 16 | 5350.00 | 2420.00 | 2930.00 |
| USD | 8 | 2100.00 | 1100.00 | 1000.00 |

Two findings from the analysis:

1. EUR transactions produced a positive balance of 2930 EUR. The monthly balance increased from 1460 EUR in October to 1470 EUR in November.

2. Housing was the largest expense category in both currencies, accounting for 70.25% of total EUR expenses and 74.55% of total USD expenses.

A limitation of this analysis is that the dataset contains only 24 synthetic transactions covering two months. Therefore, the results cannot be used to draw reliable conclusions about long-term spending habits.

## Tests

Run all automated tests:

```bash
uv run --locked python -m unittest discover -s tests -v
```

The project contains 58 automated tests:

| Test file | Number of tests |
|---|---:|
| test_budget_manager.py | 21 |
| test_pandas_analysis.py | 28 |
| test_analysis_cli.py | 9 |
| Total | 58 |

The tests cover:

- Transaction creation and validation.
- Financial calculations and currency separation.
- CSV persistence and backups.
- File failures and interactive menu behaviour.
- Missing values, duplicate IDs and malformed CSV files.
- Monthly summaries and expense rankings.
- Transaction filters and empty results.
- CSV export and read-back.
- Protection of the original transaction file.
- Command-line integration and error handling.

All 58 tests passed in the final local verification of the implementation using Python 3.14 and pandas 3.1.2.

## Known limitations

- Practice 1 only supports EUR.
- Practice 2 only supports EUR and USD.
- No currency conversion is performed.
- Transactions cannot be edited or deleted through the application.
- Categories are predefined.
- Practice 2 analysis is available through terminal commands rather than the interactive menu.
- Concurrent modification of the same CSV file is not supported.
- Monetary amounts use float, which may introduce rounding errors.
- Rounded category percentages may not add up to exactly 100%.
- CSV report exports are not atomic as a pair.
- Reported CSV record numbers may differ from physical line numbers when the input contains blank lines or multiline records.

## Project structure

```text
Practice1_Personal_Budget_Manager/
├── data/
├── reports/
│   ├── monthly_summary.csv
│   └── expense_ranking.csv
├── src/
│   └── budget_manager/
│       ├── __init__.py
│       ├── cli.py
│       ├── models.py
│       ├── validation.py
│       ├── services.py
│       ├── storage.py
│       └── pandas_analysis.py
├── tests/
│   ├── test_budget_manager.py
│   ├── test_pandas_analysis.py
│   └── test_analysis_cli.py
├── .gitignore
├── AI_DISCLOSURE.md
├── DESIGN.md
├── README.md
├── pyproject.toml
├── uv.lock
└── run.py
```

The project separates transaction management, validation, storage, financial analysis and command-line interaction into different modules.

Additional design decisions and information about AI assistance are documented in `DESIGN.md` and `AI_DISCLOSURE.md`.


## Submission

Final implementation commit:

`45761030e611f74e37442e60be43f09e38ceea18`

