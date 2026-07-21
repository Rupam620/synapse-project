from datetime import datetime

from pydantic import BaseModel, Field


class RestaurantCreate(BaseModel):
    name: str = Field(min_length=1)
    description: str | None = None
    address: str = Field(min_length=1)
    is_active: bool = True


class RestaurantUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1)
    description: str | None = None
    address: str | None = Field(default=None, min_length=1)
    is_active: bool | None = None


class RestaurantResponse(BaseModel):
    id: int
    owner_id: int
    name: str
    description: str | None
    address: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
