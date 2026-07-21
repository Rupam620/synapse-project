from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.restaurant import RestaurantCreate, RestaurantResponse, RestaurantUpdate
from app.security.dependencies import require_owner
from app.services.restaurant_service import RestaurantService

router = APIRouter(tags=["restaurants"])


@router.post("/restaurants", response_model=RestaurantResponse, status_code=status.HTTP_201_CREATED)
def create_restaurant(
    payload: RestaurantCreate,
    owner=Depends(require_owner),
    db: Session = Depends(get_db),
):
    return RestaurantService.create(db, owner, payload)


@router.get("/restaurants", response_model=list[RestaurantResponse])
def list_restaurants(limit: int = 50, offset: int = 0, db: Session = Depends(get_db)):
    return RestaurantService.list(db, limit=limit, offset=offset)


@router.get("/restaurants/{restaurant_id}", response_model=RestaurantResponse)
def get_restaurant(restaurant_id: int, db: Session = Depends(get_db)):
    return RestaurantService.get(db, restaurant_id)


@router.put("/restaurants/{restaurant_id}", response_model=RestaurantResponse)
def update_restaurant(
    restaurant_id: int,
    payload: RestaurantUpdate,
    owner=Depends(require_owner),
    db: Session = Depends(get_db),
):
    return RestaurantService.update(db, owner, restaurant_id, payload)


@router.patch("/restaurants/{restaurant_id}", response_model=RestaurantResponse)
def patch_restaurant(
    restaurant_id: int,
    payload: RestaurantUpdate,
    owner=Depends(require_owner),
    db: Session = Depends(get_db),
):
    return RestaurantService.update(db, owner, restaurant_id, payload)


@router.delete("/restaurants/{restaurant_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_restaurant(
    restaurant_id: int,
    owner=Depends(require_owner),
    db: Session = Depends(get_db),
):
    RestaurantService.delete(db, owner, restaurant_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
