from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from app.models.enums import Rarity, ItemType


class ShopItem(BaseModel):
    item_id: str
    name: str
    description: str = ""
    type: ItemType = ItemType.MATERIAL
    rarity: Rarity = Rarity.COMMON
    price_currency: str = "orbs"
    price_amount: int = 50
    stock: int = -1
    max_stock: int = -1
    level_required: int = 1
    discount: float = 0.0
    is_featured: bool = False
    season_id: Optional[str] = None
    event_only: bool = False


class ShopModel(BaseModel):
    shop_id: str
    name: str = "Weapon Shop"
    items: list[ShopItem] = []
    refresh_hours: int = 24
    last_refresh: Optional[datetime] = None
    next_refresh: Optional[datetime] = None
    shop_type: str = "general"
    is_active: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)


class PurchaseLog(BaseModel):
    purchase_id: str
    user_id: int
    item_id: str
    quantity: int = 1
    currency: str = "orbs"
    total_price: int = 0
    purchased_at: datetime = Field(default_factory=datetime.utcnow)
