from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models


class PlanRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, **data) -> models.Plan:
        plan = models.Plan(**data)
        self.db.add(plan)
        self.db.commit()
        self.db.refresh(plan)
        return plan

    def get(self, plan_id: int) -> models.Plan | None:
        return self.db.get(models.Plan, plan_id)

    def list(self) -> list[models.Plan]:
        return list(self.db.scalars(select(models.Plan).order_by(models.Plan.id)))


class CustomerRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, **data) -> models.Customer:
        customer = models.Customer(**data)
        self.db.add(customer)
        self.db.commit()
        self.db.refresh(customer)
        return customer

    def get(self, customer_id: int) -> models.Customer | None:
        return self.db.get(models.Customer, customer_id)

    def get_by_email(self, email: str) -> models.Customer | None:
        return self.db.scalar(select(models.Customer).where(models.Customer.email == email))

    def list(self) -> list[models.Customer]:
        return list(self.db.scalars(select(models.Customer).order_by(models.Customer.id)))


class SubscriptionRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, **data) -> models.Subscription:
        subscription = models.Subscription(**data)
        self.db.add(subscription)
        self.db.commit()
        self.db.refresh(subscription)
        return subscription

    def get(self, subscription_id: int) -> models.Subscription | None:
        return self.db.get(models.Subscription, subscription_id)

    def get_active_for_customer_plan(self, customer_id: int, plan_id: int) -> models.Subscription | None:
        return self.db.scalar(
            select(models.Subscription).where(
                models.Subscription.customer_id == customer_id,
                models.Subscription.plan_id == plan_id,
                models.Subscription.status == "active",
            )
        )


class InvoiceRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, **data) -> models.Invoice:
        invoice = models.Invoice(**data)
        self.db.add(invoice)
        self.db.commit()
        self.db.refresh(invoice)
        return invoice

    def get(self, invoice_id: int) -> models.Invoice | None:
        return self.db.get(models.Invoice, invoice_id)

    def update_payment_state(self, invoice: models.Invoice, amount_paid: Decimal, status: str) -> models.Invoice:
        invoice.amount_paid = amount_paid
        invoice.status = status
        self.db.commit()
        self.db.refresh(invoice)
        return invoice


class PaymentAttemptRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, **data) -> models.PaymentAttempt:
        attempt = models.PaymentAttempt(**data)
        self.db.add(attempt)
        self.db.commit()
        self.db.refresh(attempt)
        return attempt

    def list_by_invoice(self, invoice_id: int) -> list[models.PaymentAttempt]:
        return list(
            self.db.scalars(
                select(models.PaymentAttempt)
                .where(models.PaymentAttempt.invoice_id == invoice_id)
                .order_by(models.PaymentAttempt.id)
            )
        )


class LedgerRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, **data) -> models.LedgerEntry:
        entry = models.LedgerEntry(**data)
        self.db.add(entry)
        self.db.commit()
        self.db.refresh(entry)
        return entry

    def list(self) -> list[models.LedgerEntry]:
        return list(self.db.scalars(select(models.LedgerEntry).order_by(models.LedgerEntry.id)))
