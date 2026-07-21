from sqlalchemy import select
from sqlalchemy.orm import Session

from app.exceptions.custom_exceptions import ForbiddenException, NotFoundException
from app.models.menu_item import MenuItem
from app.models.restaurant import Restaurant
from app.models.user import User
from app.schemas.menu_item import MenuItemCreate, MenuItemUpdate


class MenuService:
    @staticmethod
    def create(db: Session, owner: User, restaurant_id: int, payload: MenuItemCreate) -> MenuItem:
        restaurant = db.get(Restaurant, restaurant_id)
        if not restaurant:
            raise NotFoundException("Restaurant not found")
        if restaurant.owner_id != owner.id:
            raise ForbiddenException("You do not own this restaurant")

        item = MenuItem(restaurant_id=restaurant_id, **payload.model_dump())
        db.add(item)
        db.flush()
        db.refresh(item)
        return item

    @staticmethod
    def list_by_restaurant(db: Session, restaurant_id: int, limit: int, offset: int) -> list[MenuItem]:
        return list(
            db.execute(select(MenuItem).where(MenuItem.restaurant_id == restaurant_id).offset(offset).limit(limit)).scalars().all()
        )

    @staticmethod
    def get(db: Session, menu_item_id: int) -> MenuItem:
        item = db.get(MenuItem, menu_item_id)
        if not item:
            raise NotFoundException("Menu item not found")
        return item

    @staticmethod
    def update(db: Session, owner: User, menu_item_id: int, payload: MenuItemUpdate) -> MenuItem:
        item = MenuService.get(db, menu_item_id)
        restaurant = db.get(Restaurant, item.restaurant_id)
        if not restaurant or restaurant.owner_id != owner.id:
            raise ForbiddenException("You do not own this menu item")

        for k, v in payload.model_dump(exclude_unset=True).items():
            setattr(item, k, v)
        db.flush()
        db.refresh(item)
        return item

    @staticmethod
    def delete(db: Session, owner: User, menu_item_id: int) -> None:
        item = MenuService.get(db, menu_item_id)
        restaurant = db.get(Restaurant, item.restaurant_id)
        if not restaurant or restaurant.owner_id != owner.id:
            raise ForbiddenException("You do not own this menu item")
        db.delete(item)
        db.flush()
