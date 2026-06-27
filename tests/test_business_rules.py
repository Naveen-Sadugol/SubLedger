from decimal import Decimal

import pytest
from pydantic import BaseModel, ConfigDict
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db import Base
from app.repositories import (
    CustomerRepository,
    InvoiceRepository,
    LedgerRepository,
    PaymentAttemptRepository,
    PlanRepository,
    SubscriptionRepository,
)
from app.services import CustomerService, InvoiceService, LedgerService, PaymentService, PlanService, SubscriptionService


class Payload(BaseModel):
    model_config = ConfigDict(extra="allow")


@pytest.fixture()
def db():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    session = sessionmaker(bind=engine, autoflush=False, autocommit=False)()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def services(db):
    plan_repo = PlanRepository(db)
    customer_repo = CustomerRepository(db)
    subscription_repo = SubscriptionRepository(db)
    invoice_repo = InvoiceRepository(db)
    ledger_service = LedgerService(LedgerRepository(db))
    return {
        "plans": PlanService(plan_repo),
        "customers": CustomerService(customer_repo),
        "subscriptions": SubscriptionService(customer_repo, plan_repo, subscription_repo),
        "invoices": InvoiceService(subscription_repo, invoice_repo, ledger_service),
        "payments": PaymentService(invoice_repo, PaymentAttemptRepository(db), ledger_service),
        "ledger": ledger_service,
    }


def payload(**values):
    return Payload.model_validate(values)


def create_customer_plan_subscription(services, *, price="100.00", active=True):
    customer = services["customers"].create_customer(payload(email="buyer@example.com", name="Buyer"))
    plan = services["plans"].create_plan(
        payload(name="Growth", price=Decimal(price), currency="USD", interval="monthly", is_active=active)
    )
    subscription = services["subscriptions"].create_subscription(payload(customer_id=customer.id, plan_id=plan.id))
    return customer, plan, subscription


def test_plan_price_must_be_greater_than_zero(services):
    with pytest.raises(Exception, match="Plan price must be greater than 0"):
        services["plans"].create_plan(
            payload(name="Free-ish", price=Decimal("0.00"), currency="USD", interval="monthly", is_active=True)
        )


def test_customer_email_must_be_unique(services):
    services["customers"].create_customer(payload(email="same@example.com", name="First"))

    with pytest.raises(Exception, match="Customer email must be unique"):
        services["customers"].create_customer(payload(email="same@example.com", name="Second"))


def test_subscription_cannot_use_inactive_plan(services):
    customer = services["customers"].create_customer(payload(email="buyer@example.com", name="Buyer"))
    plan = services["plans"].create_plan(
        payload(name="Paused", price=Decimal("50.00"), currency="USD", interval="monthly", is_active=False)
    )

    with pytest.raises(Exception, match="inactive plan"):
        services["subscriptions"].create_subscription(payload(customer_id=customer.id, plan_id=plan.id))


def test_customer_cannot_have_two_active_subscriptions_to_same_plan(services):
    customer, plan, _subscription = create_customer_plan_subscription(services)

    with pytest.raises(Exception, match="already has an active subscription"):
        services["subscriptions"].create_subscription(payload(customer_id=customer.id, plan_id=plan.id))


def test_invoice_amount_uses_plan_price_snapshot(services, db):
    _customer, plan, subscription = create_customer_plan_subscription(services, price="100.00")
    invoice = services["invoices"].generate_invoice(payload(subscription_id=subscription.id))

    plan.price = Decimal("500.00")
    db.commit()

    assert invoice.amount_due == Decimal("100.00")


def test_successful_payment_cannot_exceed_remaining_amount(services):
    _customer, _plan, subscription = create_customer_plan_subscription(services, price="100.00")
    invoice = services["invoices"].generate_invoice(payload(subscription_id=subscription.id))

    with pytest.raises(Exception, match="cannot exceed remaining"):
        services["payments"].record_payment(
            payload(
                invoice_id=invoice.id,
                amount=Decimal("101.00"),
                currency="USD",
                status="succeeded",
                provider_reference="pay_over",
                failure_reason=None,
            )
        )


def test_partial_and_full_payments_update_invoice_status(services):
    _customer, _plan, subscription = create_customer_plan_subscription(services, price="100.00")
    invoice = services["invoices"].generate_invoice(payload(subscription_id=subscription.id))

    first = services["payments"].record_payment(
        payload(
            invoice_id=invoice.id,
            amount=Decimal("40.00"),
            currency="USD",
            status="succeeded",
            provider_reference="pay_1",
            failure_reason=None,
        )
    )
    second = services["payments"].record_payment(
        payload(
            invoice_id=invoice.id,
            amount=Decimal("60.00"),
            currency="USD",
            status="succeeded",
            provider_reference="pay_2",
            failure_reason=None,
        )
    )

    assert first.invoice_status == "partially_paid"
    assert second.invoice_status == "paid"
    assert second.invoice_amount_paid == Decimal("100.00")


def test_failed_payment_does_not_increase_amount_paid_and_creates_ledger(services):
    _customer, _plan, subscription = create_customer_plan_subscription(services, price="100.00")
    invoice = services["invoices"].generate_invoice(payload(subscription_id=subscription.id))

    result = services["payments"].record_payment(
        payload(
            invoice_id=invoice.id,
            amount=Decimal("40.00"),
            currency="USD",
            status="failed",
            provider_reference="pay_failed",
            failure_reason="card declined",
        )
    )
    entries = services["ledger"].list_entries()

    assert result.invoice_amount_paid == Decimal("0.00")
    assert result.invoice_status == "issued"
    assert entries[-1].event_type == "payment_failure"
    assert entries[-1].reference_id == "pay_failed"
