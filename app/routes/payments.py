from fastapi import APIRouter, Depends

from app.dependencies import get_payment_service
from app.schemas import PaymentCreate, PaymentRead
from app.services import PaymentService

router = APIRouter(prefix="/payments", tags=["payments"])


@router.post("", response_model=PaymentRead, status_code=201)
def record_payment(payload: PaymentCreate, service: PaymentService = Depends(get_payment_service)):
    return service.record_payment(payload)
