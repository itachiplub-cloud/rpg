from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from app.models.enums import Rarity, ItemType


class ItemEffect(BaseModel):
    stat: str = ""
    value: float = 0.0
    duration: int = 0
    chance: float = 100.0


class ItemModel(BaseModel):
    item_id: str
    name: str
    description: str = ""
    type: ItemType = ItemType.MATERIAL
    rarity: Rarity = Rarity.COMMON
    value: int = 0
    sell_price: int = 10
    buy_price: int = 50
    stackable: bool = True
    max_stack: int = 99
    tradable: bool = True
    consumable: bool = False
    level_required: int = 1
    effects: list[ItemEffect] = []
    image: str = ""
    animation: str = ""
    drop_rate: float = 0.0
    season_id: Optional[str] = None
    event_only: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        arbitrary_types_allowed = True
        use_enum_values = True


class InventoryItem(BaseModel):
    user_id: int
    item_id: str
    quantity: int = 1
    acquired_at: datetime = Field(default_factory=datetime.utcnow)
    is_equipped: bool = False
    durability: int = 100
    max_durability: int = 100

    class Config:
        arbitrary_types_allowed = True


class WeaponModel(BaseModel):
    weapon_id: str
    owner_id: int
    name: str
    weapon_type: str = "sword"
    rarity: Rarity = Rarity.COMMON
    damage: int = 10
    crit_rate_bonus: float = 0.0
    crit_damage_bonus: float = 0.0
    speed_bonus: int = 0
    defense_bonus: int = 0
    hp_bonus: int = 0
    mana_bonus: int = 0
    luck_bonus: float = 0.0
    upgrade_level: int = 0
    max_upgrade: int = 15
    xp: int = 0
    xp_to_next: int = 100
    durability: int = 100
    max_durability: int = 100
    passive_skill: Optional[str] = None
    active_skill: Optional[str] = None
    evolution_level: int = 0
    max_evolution: int = 5
    bound: bool = False
    equipped: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        arbitrary_types_allowed = True
        use_enum_values = True

    @property
    def power(self) -> int:
        return int(
            self.damage
            + self.crit_rate_bonus * 2
            + self.crit_damage_bonus * 0.5
            + self.speed_bonus * 1.5
            + self.defense_bonus * 1.2
            + self.hp_bonus * 0.1
            + self.luck_bonus * 3
            + self.upgrade_level * 10
            + self.evolution_level * 50
        )

    @property
    def rarity_multiplier(self) -> float:
        return {
            "common": 1.0,
            "uncommon": 1.5,
            "rare": 2.5,
            "epic": 4.0,
            "legendary": 6.5,
            "mythic": 10.0,
            "ancient": 15.0,
            "divine": 22.0,
            "celestial": 35.0,
        }.get(self.rarity, 1.0)
