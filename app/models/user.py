from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from app.models.enums import ArenaRank


class UserStats(BaseModel):
    hp: int = 1000
    max_hp: int = 1000
    attack: int = 100
    defense: int = 50
    speed: int = 100
    energy: int = 100
    max_energy: int = 100
    mana: int = 50
    max_mana: int = 50
    crit_rate: float = 5.0
    crit_damage: float = 150.0
    luck: float = 5.0
    strength: int = 10
    dexterity: int = 10
    vitality: int = 10
    intelligence: int = 10


class UserModel(BaseModel):
    user_id: int
    username: str = ""
    first_name: str = ""
    last_name: str = ""

    level: int = 1
    xp: int = 0
    rank: ArenaRank = ArenaRank.BRONZE
    title: str = ""

    stats: UserStats = Field(default_factory=UserStats)

    orbs: int = 100
    gems: int = 0
    tokens: int = 0
    event_coins: int = 0
    guild_coins: int = 0

    equipped_weapon: Optional[str] = None
    equipped_armor: Optional[str] = None
    equipped_accessory: Optional[str] = None
    equipped_pet: Optional[str] = None

    mmr: int = 1000
    arena_rank: ArenaRank = ArenaRank.BRONZE
    arena_points: int = 0
    wins: int = 0
    losses: int = 0
    draws: int = 0
    win_streak: int = 0
    best_win_streak: int = 0

    total_damage_dealt: int = 0
    total_damage_taken: int = 0
    total_critical_hits: int = 0
    total_boss_damage: int = 0
    dungeon_clears: int = 0
    boss_kills: int = 0

    total_matches: int = 0
    total_dungeons: int = 0
    total_boss_fights: int = 0

    last_daily: Optional[datetime] = None
    last_weekly: Optional[datetime] = None
    daily_streak: int = 0
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_active: datetime = Field(default_factory=datetime.utcnow)
    is_banned: bool = False
    is_premium: bool = False

    pity_counter: int = 0
    season_points: int = 0
    current_season_id: Optional[str] = None
    battle_pass_level: int = 0
    battle_pass_xp: int = 0

    class Config:
        arbitrary_types_allowed = True
        use_enum_values = True

    def add_xp(self, amount: int) -> bool:
        self.xp += amount
        leveled_up = False
        while self.xp >= self.xp_to_next_level() and self.level < 100:
            self.xp -= self.xp_to_next_level()
            self.level += 1
            leveled_up = True
            self._apply_level_up_stats()
        return leveled_up

    def xp_to_next_level(self) -> int:
        return 1000 * self.level

    def _apply_level_up_stats(self):
        self.stats.max_hp += 50
        self.stats.hp = self.stats.max_hp
        self.stats.attack += 10
        self.stats.defense += 5
        self.stats.speed += 2
        self.stats.max_energy += 5
        self.stats.energy = self.stats.max_energy
        self.stats.max_mana += 3
        self.stats.mana = self.stats.max_mana
        self.stats.crit_rate += 0.1
        self.stats.crit_damage += 0.5
        self.stats.luck += 0.2
        self.stats.strength += 1
        self.stats.dexterity += 1
        self.stats.vitality += 1
        self.stats.intelligence += 1

    @property
    def power_score(self) -> int:
        return (
            self.stats.attack * 2
            + self.stats.defense * 2
            + self.stats.max_hp
            + self.stats.speed * 1.5
            + self.stats.crit_rate * 10
            + self.stats.crit_damage
            + self.stats.luck * 20
        )

    @property
    def display_name(self) -> str:
        return self.first_name or self.username or str(self.user_id)
