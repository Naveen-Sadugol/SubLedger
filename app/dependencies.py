from sqlalchemy.orm import Session
from fastapi import Depends

from app.db import get_db
from app.repositories import (
    CustomerRepository,
    InvoiceRepository,
    LedgerRepository,
    PaymentAttemptRepository,
    PlanRepository,
    SubscriptionRepository,
)
from app.services import CustomerService, InvoiceService, LedgerService, PaymentService, PlanService, SubscriptionService


def get_plan_service(db: Session = Depends(get_db)):
    return PlanService(PlanRepository(db))


def get_customer_service(db: Session = Depends(get_db)):
    return CustomerService(CustomerRepository(db))


def get_subscription_service(db: Session = Depends(get_db)):
    return SubscriptionService(CustomerRepository(db), PlanRepository(db), SubscriptionRepository(db))


def get_ledger_service(db: Session = Depends(get_db)):
    return LedgerService(LedgerRepository(db))


def get_invoice_service(db: Session = Depends(get_db)):
    return InvoiceService(SubscriptionRepository(db), InvoiceRepository(db), get_ledger_service(db))


def get_payment_service(db: Session = Depends(get_db)):
    return PaymentService(InvoiceRepository(db), PaymentAttemptRepository(db), get_ledger_service(db))
