from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.exceptions.custom_exceptions import ForbiddenException, NotFoundException, ValidationException
from app.models.menu_item import MenuItem
from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.restaurant import Restaurant
from app.models.user import User
from app.schemas.order import OrderCreate


class OrderService:
    @staticmethod
    def create(db: Session, customer: User, payload: OrderCreate) -> Order:
        restaurant = db.get(Restaurant, payload.restaurant_id)
        if not restaurant:
            raise NotFoundException("Restaurant not found")

        if not payload.items:
            raise ValidationException("Order items cannot be empty")

        item_ids = [i.menu_item_id for i in payload.items]
        menu_items = list(db.execute(select(MenuItem).where(MenuItem.id.in_(item_ids))).scalars().all())
        menu_map = {m.id: m for m in menu_items}

        if len(menu_map) != len(set(item_ids)):
            raise ValidationException("One or more menu items do not exist")

        total = Decimal("0.00")
        order = Order(customer_id=customer.id, restaurant_id=payload.restaurant_id, total_amount=Decimal("0.00"))
        db.add(order)
        db.flush()

        for req_item in payload.items:
            if req_item.quantity <= 0:
                raise ValidationException("Quantity must be greater than zero")

            menu_item = menu_map.get(req_item.menu_item_id)
            if not menu_item:
                raise ValidationException("Menu item does not exist")
            if menu_item.restaurant_id != payload.restaurant_id:
                raise ValidationException("All items must belong to the same restaurant")
            if not menu_item.is_available:
                raise ValidationException("Menu item is not available")

            line_total = Decimal(menu_item.price) * req_item.quantity
            total += line_total

            db.add(
                OrderItem(
                    order_id=order.id,
                    menu_item_id=menu_item.id,
                    quantity=req_item.quantity,
                    unit_price=Decimal(menu_item.price),
                    line_total=line_total,
                    item_name_snapshot=menu_item.name,
                )
            )

        order.total_amount = total
        db.flush()
        db.refresh(order)

        return db.execute(
            select(Order).options(selectinload(Order.items)).where(Order.id == order.id)
        ).scalar_one()

    @staticmethod
    def list_customer_orders(db: Session, customer: User) -> list[Order]:
        return list(
            db.execute(
                select(Order)
                .options(selectinload(Order.items))
                .where(Order.customer_id == customer.id)
                .order_by(Order.id.desc())
            )
            .scalars()
            .all()
        )

    @staticmethod
    def get_order_for_user(db: Session, user: User, order_id: int) -> Order:
        order = db.execute(select(Order).options(selectinload(Order.items)).where(Order.id == order_id)).scalar_one_or_none()
        if not order:
            raise NotFoundException("Order not found")

        if user.role.value == "customer" and order.customer_id != user.id:
            raise ForbiddenException("You cannot view this order")

        if user.role.value == "owner":
            restaurant = db.get(Restaurant, order.restaurant_id)
            if not restaurant or restaurant.owner_id != user.id:
                raise ForbiddenException("You cannot view this order")

        return order

    @staticmethod
    def list_owner_orders(db: Session, owner: User) -> list[Order]:
        owned_restaurant_ids = [r.id for r in db.execute(select(Restaurant).where(Restaurant.owner_id == owner.id)).scalars().all()]
        if not owned_restaurant_ids:
            return []
        return list(
            db.execute(
                select(Order)
                .options(selectinload(Order.items))
                .where(Order.restaurant_id.in_(owned_restaurant_ids))
                .order_by(Order.id.desc())
            )
            .scalars()
            .all()
        )
