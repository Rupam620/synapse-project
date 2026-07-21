from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.order import OrderCreate, OrderResponse
from app.security.dependencies import get_current_user, require_customer, require_owner
from app.services.order_service import OrderService

router = APIRouter(tags=["orders"])


@router.post("/orders", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def create_order(payload: OrderCreate, customer=Depends(require_customer), db: Session = Depends(get_db)):
    return OrderService.create(db, customer, payload)


@router.get("/orders/my", response_model=list[OrderResponse])
def my_orders(customer=Depends(require_customer), db: Session = Depends(get_db)):
    return OrderService.list_customer_orders(db, customer)


@router.get("/orders/{order_id}", response_model=OrderResponse)
def get_order(order_id: int, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    return OrderService.get_order_for_user(db, current_user, order_id)


@router.get("/owners/orders", response_model=list[OrderResponse])
def owner_orders(owner=Depends(require_owner), db: Session = Depends(get_db)):
    return OrderService.list_owner_orders(db, owner)
