from fastapi import APIRouter, Depends

from app.dependencies import get_ledger_service
from app.schemas import LedgerEntryRead
from app.services import LedgerService

router = APIRouter(prefix="/ledger", tags=["ledger"])


@router.get("", response_model=list[LedgerEntryRead])
def list_ledger_entries(service: LedgerService = Depends(get_ledger_service)):
    return service.list_entries()
