# Personal Budget Manager - Practice 1 & 2

Programming with Python

## Description

This project contains two releases of a Personal Budget Manager.

- **Practice 1:** Transaction management, input validation, CSV storage, financial summaries, and backups.
- **Practice 2 (in progress):** pandas-based transaction validation, financial analysis by currency, monthly summaries, filtering, and CSV reports.

Practice 2 extends the original application while preserving the functionality of Practice 1.

## Requirements

- Python 3.14 or later
- uv
- pandas (installed through uv)

Install dependencies:

```bash
uv sync
```

## How to run

Open a terminal in the project folder.

### Practice 1

Interactive menu:

```bash
uv run python run.py
```

Display the available commands:

```bash
uv run python run.py --help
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

### Practice 2

Currently under development.

## Sample data

### Practice 1

- `data/transactions.csv`: working transaction file.
- `data/sample_transactions.csv`: valid sample transactions.
- `data/invalid_transactions.csv`: examples of invalid transactions.

To calculate the sample summary:

```bash
uv run python run.py --data data/sample_transactions.csv summary
```

### Practice 2

- `data/practice2_transactions.csv`: 24 valid transactions covering October and November 2026 in EUR and USD.
- `data/practice2_invalid.csv`: seven invalid records for testing data validation.

## Tests

Run all automated tests:

```bash
uv run python -m unittest discover -s tests -v
```

The tests cover financial calculations, invalid inputs, duplicate IDs, empty datasets, CSV persistence, file failures, backups, interactive menu behaviour and pandas analysis.

## Validation

The program checks transaction IDs, dates, amounts, categories, transaction types and currencies.

Amounts must be positive and finite.

Practice 1 supports EUR. Practice 2 supports EUR and USD, calculating financial totals separately for each currency.

Practice 2 identifies invalid records and duplicate IDs without modifying the original CSV file.

## Known limitations

- Practice 1 only supports EUR.
- Practice 2 currently supports EUR and USD.
- No currency conversion is performed.
- Transactions cannot be edited or deleted.
- Categories are predefined.
- Concurrent modification of the same CSV is not supported.
- Amounts use float, which can introduce rounding errors in financial calculations.

## Project structure

- `run.py`: application entry point.
- `cli.py`: command-line interface and interactive menu.
- `models.py`: transaction creation.
- `validation.py`: transaction validation.
- `services.py`: financial calculations.
- `storage.py`: CSV persistence and backups.
- `pandas_analysis.py`: data validation and financial analysis with pandas.
- `data/`: transaction datasets.
- `tests/`: automated tests.
- `DESIGN.md`: design rationale.
- `AI_DISCLOSURE.md`: disclosure of AI assistance.
