from datetime import timedelta
from decimal import Decimal

from app.errors import ConflictError, NotFoundError, ValidationError
from app.models import utcnow
from app.repositories import (
    CustomerRepository,
    InvoiceRepository,
    LedgerRepository,
    PaymentAttemptRepository,
    PlanRepository,
    SubscriptionRepository,
)


class PlanService:
    def __init__(self, plan_repo: PlanRepository):
        self.plan_repo = plan_repo

    def create_plan(self, data):
        if data.price <= 0:
            raise ValidationError("Plan price must be greater than 0")
        return self.plan_repo.create(**data.model_dump())

    def list_plans(self):
        return self.plan_repo.list()

    def get_plan(self, plan_id: int):
        plan = self.plan_repo.get(plan_id)
        if not plan:
            raise NotFoundError("Plan not found")
        return plan


class CustomerService:
    def __init__(self, customer_repo: CustomerRepository):
        self.customer_repo = customer_repo

    def create_customer(self, data):
        if self.customer_repo.get_by_email(str(data.email)):
            raise ConflictError("Customer email must be unique")
        return self.customer_repo.create(**data.model_dump())

    def list_customers(self):
        return self.customer_repo.list()

    def get_customer(self, customer_id: int):
        customer = self.customer_repo.get(customer_id)
        if not customer:
            raise NotFoundError("Customer not found")
        return customer


class SubscriptionService:
    def __init__(
        self,
        customer_repo: CustomerRepository,
        plan_repo: PlanRepository,
        subscription_repo: SubscriptionRepository,
    ):
        self.customer_repo = customer_repo
        self.plan_repo = plan_repo
        self.subscription_repo = subscription_repo

    def create_subscription(self, data):
        customer = self.customer_repo.get(data.customer_id)
        if not customer:
            raise NotFoundError("Customer not found")
        plan = self.plan_repo.get(data.plan_id)
        if not plan:
            raise NotFoundError("Plan not found")
        if not plan.is_active:
            raise ValidationError("Subscription cannot be created for an inactive plan")
        if self.subscription_repo.get_active_for_customer_plan(data.customer_id, data.plan_id):
            raise ConflictError("Customer already has an active subscription to this plan")
        return self.subscription_repo.create(customer_id=data.customer_id, plan_id=data.plan_id, status="active")

    def get_subscription(self, subscription_id: int):
        subscription = self.subscription_repo.get(subscription_id)
        if not subscription:
            raise NotFoundError("Subscription not found")
        return subscription


class LedgerService:
    def __init__(self, ledger_repo: LedgerRepository):
        self.ledger_repo = ledger_repo

    def create_entry(self, *, customer_id, invoice_id, event_type, amount, currency, reference_id):
        return self.ledger_repo.create(
            customer_id=customer_id,
            invoice_id=invoice_id,
            event_type=event_type,
            amount=amount,
            currency=currency,
            reference_id=reference_id,
        )

    def list_entries(self):
        return self.ledger_repo.list()


class InvoiceService:
    def __init__(
        self,
        subscription_repo: SubscriptionRepository,
        invoice_repo: InvoiceRepository,
        ledger_service: LedgerService,
    ):
        self.subscription_repo = subscription_repo
        self.invoice_repo = invoice_repo
        self.ledger_service = ledger_service

    def generate_invoice(self, data):
        subscription = self.subscription_repo.get(data.subscription_id)
        if not subscription:
            raise NotFoundError("Subscription not found")
        if subscription.status != "active":
            raise ValidationError("Invoice can only be generated for an active subscription")

        now = utcnow()
        period_start = getattr(data, "period_start", None) or now
        period_end = getattr(data, "period_end", None) or self._default_period_end(period_start, subscription.plan.interval)
        if period_end <= period_start:
            raise ValidationError("Invoice period_end must be after period_start")

        invoice = self.invoice_repo.create(
            subscription_id=subscription.id,
            customer_id=subscription.customer_id,
            amount_due=subscription.plan.price,
            amount_paid=Decimal("0"),
            currency=subscription.plan.currency,
            status="issued",
            period_start=period_start,
            period_end=period_end,
            due_date=period_end,
        )
        self.ledger_service.create_entry(
            customer_id=invoice.customer_id,
            invoice_id=invoice.id,
            event_type="invoice_created",
            amount=invoice.amount_due,
            currency=invoice.currency,
            reference_id=f"invoice:{invoice.id}",
        )
        return invoice

    @staticmethod
    def _default_period_end(period_start, interval: str):
        if interval == "yearly":
            return period_start + timedelta(days=365)
        return period_start + timedelta(days=30)

    def get_invoice(self, invoice_id: int):
        invoice = self.invoice_repo.get(invoice_id)
        if not invoice:
            raise NotFoundError("Invoice not found")
        return invoice


class PaymentService:
    def __init__(
        self,
        invoice_repo: InvoiceRepository,
        payment_attempt_repo: PaymentAttemptRepository,
        ledger_service: LedgerService,
    ):
        self.invoice_repo = invoice_repo
        self.payment_attempt_repo = payment_attempt_repo
        self.ledger_service = ledger_service

    def record_payment(self, data):
        invoice = self.invoice_repo.get(data.invoice_id)
        if not invoice:
            raise NotFoundError("Invoice not found")
        if data.currency != invoice.currency:
            raise ValidationError("Payment currency must match invoice currency")
        remaining = Decimal(invoice.amount_due) - Decimal(invoice.amount_paid)
        if data.status == "succeeded" and data.amount > remaining:
            raise ValidationError("Successful payment cannot exceed remaining unpaid amount")

        attempt = self.payment_attempt_repo.create(**data.model_dump())

        event_type = "payment_failure"
        if data.status == "succeeded":
            next_paid = Decimal(invoice.amount_paid) + data.amount
            next_status = "paid" if next_paid == Decimal(invoice.amount_due) else "partially_paid"
            invoice = self.invoice_repo.update_payment_state(invoice, next_paid, next_status)
            event_type = "payment_success"

        self.ledger_service.create_entry(
            customer_id=invoice.customer_id,
            invoice_id=invoice.id,
            event_type=event_type,
            amount=data.amount,
            currency=data.currency,
            reference_id=data.provider_reference,
        )
        attempt.invoice_status = invoice.status
        attempt.invoice_amount_paid = invoice.amount_paid
        return attempt
