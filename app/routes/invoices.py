from fastapi import APIRouter, Depends

from app.dependencies import get_invoice_service
from app.schemas import InvoiceGenerate, InvoiceRead
from app.services import InvoiceService

router = APIRouter(prefix="/invoices", tags=["invoices"])


@router.post("/generate", response_model=InvoiceRead, status_code=201)
def generate_invoice(payload: InvoiceGenerate, service: InvoiceService = Depends(get_invoice_service)):
    return service.generate_invoice(payload)


@router.get("/{invoice_id}", response_model=InvoiceRead)
def get_invoice(invoice_id: int, service: InvoiceService = Depends(get_invoice_service)):
    return service.get_invoice(invoice_id)
