
# AI Use Disclosure

I used ChatGPT (OpenAI) to help prepare the initial project structure and documentation.

I used this assistance to understand how to organize the application, separate responsibilities and handle validation and boundary cases.

I reviewed the code in VS Code and used the automated tests to check the implementation.

AI assistance also included the automated tests, sample datasets, dependency configuration and documentation.

## Verification

### Financial summary

- Input: practice2_transactions.csv.
- Expected result: a balance of 2930 EUR and 1000 USD.
- Actual result: both balances matched the expected values.
- Correction: none required.

### Malformed CSV

- Input: a CSV transaction with an extra field.
- Expected result: a clear validation error.
- Actual result: the initial test produced a TypeError.
- Correction: I corrected the indentation of the CSV structure validation call. The test then passed.