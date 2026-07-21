from sqlalchemy import select
from sqlalchemy.orm import Session

from app.exceptions.custom_exceptions import ForbiddenException, NotFoundException
from app.models.restaurant import Restaurant
from app.models.user import User
from app.schemas.restaurant import RestaurantCreate, RestaurantUpdate


class RestaurantService:
    @staticmethod
    def create(db: Session, owner: User, payload: RestaurantCreate) -> Restaurant:
        restaurant = Restaurant(owner_id=owner.id, **payload.model_dump())
        db.add(restaurant)
        db.flush()
        db.refresh(restaurant)
        return restaurant

    @staticmethod
    def list(db: Session, limit: int, offset: int) -> list[Restaurant]:
        return list(db.execute(select(Restaurant).offset(offset).limit(limit)).scalars().all())

    @staticmethod
    def get(db: Session, restaurant_id: int) -> Restaurant:
        restaurant = db.get(Restaurant, restaurant_id)
        if not restaurant:
            raise NotFoundException("Restaurant not found")
        return restaurant

    @staticmethod
    def update(db: Session, owner: User, restaurant_id: int, payload: RestaurantUpdate) -> Restaurant:
        restaurant = RestaurantService.get(db, restaurant_id)
        if restaurant.owner_id != owner.id:
            raise ForbiddenException("You do not own this restaurant")

        for k, v in payload.model_dump(exclude_unset=True).items():
            setattr(restaurant, k, v)
        db.flush()
        db.refresh(restaurant)
        return restaurant

    @staticmethod
    def delete(db: Session, owner: User, restaurant_id: int) -> None:
        restaurant = RestaurantService.get(db, restaurant_id)
        if restaurant.owner_id != owner.id:
            raise ForbiddenException("You do not own this restaurant")
        db.delete(restaurant)
        db.flush()
