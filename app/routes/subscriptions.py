from fastapi import APIRouter, Depends

from app.dependencies import get_subscription_service
from app.schemas import SubscriptionCreate, SubscriptionRead
from app.services import SubscriptionService

router = APIRouter(prefix="/subscriptions", tags=["subscriptions"])


@router.post("", response_model=SubscriptionRead, status_code=201)
def create_subscription(
    payload: SubscriptionCreate,
    service: SubscriptionService = Depends(get_subscription_service),
):
    return service.create_subscription(payload)


@router.get("/{subscription_id}", response_model=SubscriptionRead)
def get_subscription(subscription_id: int, service: SubscriptionService = Depends(get_subscription_service)):
    return service.get_subscription(subscription_id)
