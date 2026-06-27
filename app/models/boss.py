from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from app.models.enums import BossTier, Rarity


class BossDrop(BaseModel):
    item_id: str
    chance: float
    min_quantity: int = 1
    max_quantity: int = 1


class BossSkill(BaseModel):
    name: str
    description: str
    damage_multiplier: float = 1.0
    accuracy: float = 80.0
    cooldown: int = 0
    current_cooldown: int = 0
    is_ultimate: bool = False


class BossModel(BaseModel):
    boss_id: str
    name: str
    tier: BossTier = BossTier.NORMAL
    level: int = 1
    hp: int = 50000
    max_hp: int = 50000
    attack: int = 200
    defense: int = 100
    speed: int = 50
    crit_rate: float = 10.0
    crit_damage: float = 150.0
    image: str = ""
    description: str = ""
    skills: list[BossSkill] = []
    drops: list[BossDrop] = []
    xp_reward: int = 500
    orb_reward: int = 100
    min_level: int = 1
    max_players: int = 1
    respawn_time: int = 300
    is_alive: bool = True
    defeated_by: Optional[int] = None
    defeated_at: Optional[datetime] = None
    spawn_count: int = 0
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        arbitrary_types_allowed = True
        use_enum_values = True

    @property
    def power_score(self) -> int:
        return self.attack * 2 + self.defense + self.hp // 10 + self.speed * 2


class DungeonRoom(BaseModel):
    room_id: int
    name: str
    description: str = ""
    enemy_hp: int = 1000
    enemy_attack: int = 50
    enemy_defense: int = 25
    enemy_speed: int = 30
    drops: list[BossDrop] = []
    xp_reward: int = 50
    orb_reward: int = 10


class DungeonModel(BaseModel):
    dungeon_id: str
    name: str
    dungeon_type: str = "fire"
    difficulty: str = "normal"
    level_required: int = 1
    rooms: list[DungeonRoom] = []
    current_room: int = 0
    total_rooms: int = 5
    xp_reward: int = 300
    orb_reward: int = 50
    boss_room: Optional[DungeonRoom] = None
    image: str = ""
    cooldown: int = 60
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        arbitrary_types_allowed = True
        use_enum_values = True
