from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.menu_item import MenuItemCreate, MenuItemResponse, MenuItemUpdate
from app.security.dependencies import require_owner
from app.services.menu_service import MenuService

router = APIRouter(tags=["menu"])


@router.post("/restaurants/{restaurant_id}/menu-items", response_model=MenuItemResponse, status_code=status.HTTP_201_CREATED)
def create_menu_item(
    restaurant_id: int,
    payload: MenuItemCreate,
    owner=Depends(require_owner),
    db: Session = Depends(get_db),
):
    return MenuService.create(db, owner, restaurant_id, payload)


@router.get("/restaurants/{restaurant_id}/menu-items", response_model=list[MenuItemResponse])
def list_restaurant_menu(restaurant_id: int, limit: int = 50, offset: int = 0, db: Session = Depends(get_db)):
    return MenuService.list_by_restaurant(db, restaurant_id, limit=limit, offset=offset)


@router.get("/menu-items/{menu_item_id}", response_model=MenuItemResponse)
def get_menu_item(menu_item_id: int, db: Session = Depends(get_db)):
    return MenuService.get(db, menu_item_id)


@router.put("/menu-items/{menu_item_id}", response_model=MenuItemResponse)
def update_menu_item(
    menu_item_id: int,
    payload: MenuItemUpdate,
    owner=Depends(require_owner),
    db: Session = Depends(get_db),
):
    return MenuService.update(db, owner, menu_item_id, payload)


@router.patch("/menu-items/{menu_item_id}", response_model=MenuItemResponse)
def patch_menu_item(
    menu_item_id: int,
    payload: MenuItemUpdate,
    owner=Depends(require_owner),
    db: Session = Depends(get_db),
):
    return MenuService.update(db, owner, menu_item_id, payload)


@router.delete("/menu-items/{menu_item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_menu_item(menu_item_id: int, owner=Depends(require_owner), db: Session = Depends(get_db)):
    MenuService.delete(db, owner, menu_item_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
