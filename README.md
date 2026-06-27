# SubLedger

SubLedger is a simplified SaaS billing backend for plans, customers, subscriptions, invoices, payment attempts, and append-only ledger events.

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Run tests:

```bash
pytest
```

Docker:

```bash
docker compose up --build
```

## API List

- `POST /plans` create a plan
- `GET /plans` list plans
- `GET /plans/{plan_id}` get plan
- `POST /customers` create a customer
- `GET /customers` list customers
- `GET /customers/{customer_id}` get customer
- `POST /subscriptions` create subscription
- `GET /subscriptions/{subscription_id}` get subscription
- `POST /invoices/generate` generate invoice for a subscription
- `GET /invoices/{invoice_id}` get invoice
- `POST /payments` record a payment attempt
- `GET /ledger` list ledger entries

Swagger docs are available at `/docs` when the server is running.

## Assumptions And Limitations

- SQLite is used by default for local development.
- Authentication, authorization, proration, taxes, discounts, retries, refunds, and webhooks are out of scope.
- Plan price is copied to `Invoice.amount_due` when an invoice is generated so historical invoices do not change if a plan price changes later.
- Ledger entries are append-only at the application layer: repositories expose create/list reads only.

See [DESIGN.md](DESIGN.md) for the low-level design.
