# SubLedger Low-Level Design

## Architecture

SubLedger uses a layered backend:

- Routes validate HTTP input and return API responses.
- Schemas define request and response contracts.
- Services own business rules and orchestration.
- Repositories own database reads and writes.
- Models define SQLAlchemy persistence entities.
- Database/config modules own engine, sessions, and runtime settings.

## ERD

```mermaid
erDiagram
  CUSTOMER ||--o{ SUBSCRIPTION : has
  CUSTOMER ||--o{ LEDGER_ENTRY : has
  PLAN ||--o{ SUBSCRIPTION : has
  SUBSCRIPTION ||--o{ INVOICE : has
  INVOICE ||--o{ PAYMENT_ATTEMPT : has
  INVOICE ||--o{ LEDGER_ENTRY : has

  CUSTOMER {
    int id
    string email
    string name
    string status
    datetime created_at
  }
  PLAN {
    int id
    string name
    numeric price
    string currency
    string interval
    bool is_active
    datetime created_at
  }
  SUBSCRIPTION {
    int id
    int customer_id
    int plan_id
    string status
    datetime start_date
    datetime end_date
    datetime created_at
  }
  INVOICE {
    int id
    int subscription_id
    int customer_id
    numeric amount_due
    numeric amount_paid
    string currency
    string status
    datetime period_start
    datetime period_end
    datetime due_date
    datetime created_at
  }
  PAYMENT_ATTEMPT {
    int id
    int invoice_id
    numeric amount
    string currency
    string status
    string provider_reference
    string failure_reason
    datetime created_at
  }
  LEDGER_ENTRY {
    int id
    int customer_id
    int invoice_id
    string event_type
    numeric amount
    string currency
    string reference_id
    datetime created_at
  }
```

## Service Responsibilities

| Service | Responsibility |
| --- | --- |
| `PlanService` | Create/list plans and enforce positive plan pricing. |
| `CustomerService` | Create/list customers and enforce unique customer emails. |
| `SubscriptionService` | Create subscriptions, reject inactive plans, and prevent duplicate active plan subscriptions per customer. |
| `InvoiceService` | Generate invoices from active subscriptions and snapshot plan price/currency. |
| `PaymentService` | Record payment attempts, update invoice payment state for successful attempts, and write ledger events. |
| `LedgerService` | Append traceable billing events and expose read-only ledger queries. |

## Repository Responsibilities

| Repository | Responsibility |
| --- | --- |
| `PlanRepository` | Plan CRUD reads and creates. |
| `CustomerRepository` | Customer CRUD reads and email lookup. |
| `SubscriptionRepository` | Subscription reads, creates, and active-subscription lookup. |
| `InvoiceRepository` | Invoice reads, creates, and amount/status updates. |
| `PaymentAttemptRepository` | Payment attempt creation and reads by invoice. |
| `LedgerRepository` | Append ledger entries and list entries. |

## Business Rule Ownership

| Rule | Owner |
| --- | --- |
| Plan price must be greater than 0. | `PlanService.create_plan` |
| Customer email must be unique. | `CustomerService.create_customer` |
| A subscription cannot be created for an inactive plan. | `SubscriptionService.create_subscription` |
| A customer cannot have two active subscriptions to the same plan. | `SubscriptionService.create_subscription` |
| Invoice amount comes from plan price at generation time. | `InvoiceService.generate_invoice` |
| A successful payment cannot exceed remaining unpaid invoice amount. | `PaymentService.record_payment` |
| Fully paid invoices become `paid`; partial payments become `partially_paid`. | `PaymentService.record_payment` |
| Failed payments do not increase `amount_paid`. | `PaymentService.record_payment` |
| Ledger entries are append-only and traceable by `reference_id`. | `LedgerService.create_entry` |

## Design Pattern

The project uses a Service Repository pattern. Routes depend on services for use cases; services depend on repositories for persistence. This keeps HTTP concerns separate from business rules and keeps database code out of route handlers.

## Invoice Generation Flow

1. Route receives `subscription_id` and optional billing period.
2. `InvoiceService` fetches the subscription through `SubscriptionRepository`.
3. `InvoiceService` verifies the subscription exists and is active.
4. `InvoiceService` uses the subscription plan as the price source.
5. `InvoiceService` calculates `amount_due`, `period_start`, `period_end`, and `due_date`.
6. `InvoiceRepository` creates an issued invoice.
7. `LedgerService` creates an `invoice_created` ledger entry.
8. Route returns the invoice response.

## Payment Recording Flow

1. Route receives `invoice_id`, `amount`, `currency`, `status`, and provider details.
2. `PaymentService` fetches the invoice through `InvoiceRepository`.
3. `PaymentService` validates invoice existence, currency, amount, and remaining balance.
4. `PaymentAttemptRepository` creates a payment attempt record.
5. Failed attempts store failure reason and do not update `amount_paid`.
6. Successful attempts update `amount_paid` and invoice status.
7. `LedgerService` creates `payment_success` or `payment_failure`.
8. Route returns the payment attempt and updated invoice status.
