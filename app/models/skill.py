from pydantic import BaseModel, Field
from app.models.enums import Rarity, SkillTarget, BuffType


class SkillEffect(BaseModel):
    type: str = "damage"
    value: float = 0.0
    target: SkillTarget = SkillTarget.SINGLE_ENEMY
    buff_type: BuffType | None = None
    buff_value: float = 0.0
    buff_duration: int = 0
    chance: float = 100.0
    hits_multiple: bool = False
    hit_count: int = 1
    heal_percent: float = 0.0
    mana_cost: int = 0
    energy_cost: int = 0
    cooldown: int = 0


class SkillModel(BaseModel):
    skill_id: str
    name: str
    description: str = ""
    rarity: Rarity = Rarity.COMMON
    skill_type: str = "active"
    effects: list[SkillEffect] = []
    level_required: int = 1
    weapon_type_required: str | None = None
    cooldown: int = 0
    current_cooldown: int = 0
    is_ultimate: bool = False
    animation: str = ""
    icon: str = ""

    class Config:
        use_enum_values = True


class PassiveSkill(BaseModel):
    skill_id: str
    name: str
    description: str = ""
    rarity: Rarity = Rarity.COMMON
    stat_bonus: dict[str, float] = {}
    proc_chance: float = 0.0
    proc_effect: str = ""
    weapon_type_required: str | None = None

    class Config:
        use_enum_values = True
