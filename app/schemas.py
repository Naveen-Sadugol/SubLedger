from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class PlanCreate(BaseModel):
    name: str
    price: Decimal = Field(gt=0)
    currency: str = Field(default="USD", min_length=3, max_length=3)
    interval: Literal["monthly", "yearly"] = "monthly"
    is_active: bool = True


class PlanRead(PlanCreate):
    id: int
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class CustomerCreate(BaseModel):
    email: EmailStr
    name: str


class CustomerRead(BaseModel):
    id: int
    email: EmailStr
    name: str
    status: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class SubscriptionCreate(BaseModel):
    customer_id: int
    plan_id: int


class SubscriptionRead(BaseModel):
    id: int
    customer_id: int
    plan_id: int
    status: str
    start_date: datetime
    end_date: datetime | None
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class InvoiceGenerate(BaseModel):
    subscription_id: int
    period_start: datetime | None = None
    period_end: datetime | None = None


class InvoiceRead(BaseModel):
    id: int
    subscription_id: int
    customer_id: int
    amount_due: Decimal
    amount_paid: Decimal
    currency: str
    status: str
    period_start: datetime
    period_end: datetime
    due_date: datetime
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class PaymentCreate(BaseModel):
    invoice_id: int
    amount: Decimal = Field(gt=0)
    currency: str = Field(min_length=3, max_length=3)
    status: Literal["succeeded", "failed"]
    provider_reference: str
    failure_reason: str | None = None


class PaymentRead(BaseModel):
    id: int
    invoice_id: int
    amount: Decimal
    currency: str
    status: str
    provider_reference: str
    failure_reason: str | None
    created_at: datetime
    invoice_status: str
    invoice_amount_paid: Decimal
    model_config = ConfigDict(from_attributes=True)


class LedgerEntryRead(BaseModel):
    id: int
    customer_id: int
    invoice_id: int | None
    event_type: str
    amount: Decimal
    currency: str
    reference_id: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)
