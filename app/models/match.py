from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from app.models.enums import MatchStatus, BuffType


class Buff(BaseModel):
    type: BuffType
    value: float = 0.0
    duration: int = 0
    remaining_turns: int = 0
    source: str = ""


class BattleState(BaseModel):
    hp: int
    max_hp: int
    energy: int
    max_energy: int
    mana: int
    max_mana: int
    attack: int
    defense: int
    speed: int
    crit_rate: float
    crit_damage: float
    buffs: list[Buff] = []
    is_shielded: bool = False
    shield_value: int = 0
    is_frozen: bool = False
    is_stunned: bool = False
    is_burning: bool = False
    burn_damage: int = 0
    is_poisoned: bool = False
    poison_damage: int = 0


class BattleAction(BaseModel):
    turn: int
    actor_id: int
    action_type: str
    skill_name: str = ""
    damage: int = 0
    healing: int = 0
    is_critical: bool = False
    is_miss: bool = False
    is_blocked: bool = False
    applied_buffs: list[str] = []
    description: str = ""


class MatchModel(BaseModel):
    match_id: str
    player1_id: int
    player2_id: int
    player1_weapon: Optional[str] = None
    player2_weapon: Optional[str] = None
    status: MatchStatus = MatchStatus.SEARCHING
    arena_chat_id: Optional[int] = None
    arena_message_id: Optional[int] = None
    winner_id: Optional[int] = None
    loser_id: Optional[int] = None
    is_draw: bool = False
    turns: int = 0
    player1_state: Optional[BattleState] = None
    player2_state: Optional[BattleState] = None
    actions: list[BattleAction] = []
    orbs_reward: int = 0
    xp_reward: int = 0
    dropped_item: Optional[str] = None
    mmr_change_1: int = 0
    mmr_change_2: int = 0
    player1_rating_change: int = 0
    player2_rating_change: int = 0
    season_id: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    class Config:
        arbitrary_types_allowed = True
        use_enum_values = True


class BattleLogModel(BaseModel):
    log_id: str
    match_id: str
    player1_id: int
    player2_id: int
    winner_id: Optional[int] = None
    actions: list[BattleAction] = []
    player1_final_hp: int = 0
    player2_final_hp: int = 0
    total_damage_1: int = 0
    total_damage_2: int = 0
    critical_hits_1: int = 0
    critical_hits_2: int = 0
    skills_used_1: list[str] = []
    skills_used_2: list[str] = []
    duration_seconds: float = 0.0
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        arbitrary_types_allowed = True
        use_enum_values = True
