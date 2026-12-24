# Loans in More Than One Currency

## Goal

Epasi lends in Zambia (ZMW) and South Africa (ZAR). Each loan keeps one currency from the plan to the last repayment, and amounts in different currencies are never added together.

## Decisions

| Topic | Decision |
| --- | --- |
| Loan currency | Set on the Loan Plan. The application, loan, repayments, collateral and commission copy it. The currency of a plan cannot change after it is saved. |
| Exchange rates | None. There is no combined total. |
| Countries | A `Lending Country` DocType that managers edit. Zambia and South Africa are added on install. Each currency belongs to one country, so the currency of a plan also gives its country. |
| Team | One team. Managers see all countries. |
| Borrower country | Zambia by default. It sets the phone code and the label of the ID number. A borrower can have loans in both currencies. An existing borrower keeps their country when they apply again. |
| ZAR plans | Managers create them. None are added on install. |
| Commission | One rate for each agent, and a minimum principal for each currency. No minimum for a currency means no commission on its loans. The terms are locked when the loan is submitted. |
| New agent | An agent saved without a minimum gets ZMW 0, so ZMW loans earn from the first loan, as before. |
| Expenses | Currency is chosen on each expense, ZMW by default. A commission expense uses the currency of its loan. |
| Dashboard | One money table (a row for each figure, a column for each currency) replaces the seven money cards. "Epasi Today" splits its totals. |
| Charts and reports | A currency filter that starts on ZMW. Each money chart names its currency. |
| Website | A country switch on the home page and the application form. It starts on Zambia and remembers the choice. A country shows only when it has an active plan. |
| Old records | A patch marks them as ZMW and Zambia. |

## Data model

### Lending Country (new)

Named by `country` (Link to Country). Loan Manager can edit.

- `currency` (Link, unique, set once), `phone_code`, `phone_example`, `identity_label`.

### Child tables (new)

- `Borrower Total`: `currency`, `total_borrowed`, `total_outstanding`. Replaces the two total fields on Borrower.
- `Commission Minimum`: `currency`, `minimum_principal`. Replaces `minimum_principal` on Sales Agent.
- `Commission Total`: `currency`, `earned`, `paid`, `unpaid`. Replaces the three total fields on Sales Agent.

### Changed

- `currency` on Loan Plan, Loan Application, Loan, Loan Repayment, Collateral, Commission and Expense.
- `country` on Borrower.

## API

- `epasi.api.public.get_lending_countries()`: guest, GET. Countries that have an active plan, Zambia first.
- `epasi.api.public.get_loan_plans()`: also gives `currency`.
- `epasi.api.public.submit_application(...)`: the plan gives the country of a new borrower.
- `epasi.api.dashboard.get_money_table()`: the figures for each currency.

## Phases

### Phase 19: A ZAR loan from plan to closing

- `Lending Country`, `currency` on the loan DocTypes, borrower totals for each currency, patch for old records.
- Tests: a ZAR loan keeps its currency on every record, borrower totals stay apart, an unknown currency is refused.

### Phase 20: Phone numbers and IDs

- `country` on Borrower, phone code and ID label from the country, reviews match South African numbers.

### Phase 21: Website

- Country switch, plans and money in the currency of the country.

### Phase 22: Commission and expenses

- Minimum and totals for each currency, currency on expenses, referrer page.

### Phase 23: Dashboard and reports

- Money table, chart filter, report filter, "Epasi Today".

### Phase 24: Test data and user guide

- Sample ZAR plan, borrower, loan and repayment. Guide text and screenshots.
