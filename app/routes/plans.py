from fastapi import APIRouter, Depends

from app.dependencies import get_plan_service
from app.schemas import PlanCreate, PlanRead
from app.services import PlanService

router = APIRouter(prefix="/plans", tags=["plans"])


@router.post("", response_model=PlanRead, status_code=201)
def create_plan(payload: PlanCreate, service: PlanService = Depends(get_plan_service)):
    return service.create_plan(payload)


@router.get("", response_model=list[PlanRead])
def list_plans(service: PlanService = Depends(get_plan_service)):
    return service.list_plans()


@router.get("/{plan_id}", response_model=PlanRead)
def get_plan(plan_id: int, service: PlanService = Depends(get_plan_service)):
    return service.get_plan(plan_id)
