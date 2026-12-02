
# Design Rationale

I separated the project into different modules to keep the code organized and easier to test.

The CLI handles user interaction, services.py handles transaction management and financial calculations, validation.py checks transaction data, and storage.py manages the CSV files.

The pandas_analysis.py module handles data validation, financial analysis, monthly summaries, expense rankings, filtering and report exports. Keeping these functions separate allows the application to be extended without changing the original transaction management functionality.

I used CSV because it is simple to read and works well for a small local project.

Invalid transactions are reported and excluded from financial calculations without modifying the original CSV file. All records sharing a duplicate ID are rejected because there is no reliable way to determine which record is correct. Missing values are not replaced with invented data, and malformed CSV structures are rejected.

Financial calculations are performed separately for each currency. Monthly summaries group transactions by year-month and currency, while expense percentages are calculated using total expenses in the corresponding currency.

Reports are exported to separate CSV files to protect the original transaction data.

One limitation is that CSV is not designed for concurrent updates, so the application is intended for a single user.

The separation also makes it easier to change the storage format, test individual components or add new features later.
