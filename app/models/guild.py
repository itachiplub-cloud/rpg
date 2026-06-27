from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class GuildMember(BaseModel):
    user_id: int
    role: str = "member"
    joined_at: datetime = Field(default_factory=datetime.utcnow)
    weekly_damage: int = 0
    total_damage: int = 0
    weekly_wins: int = 0


class GuildModel(BaseModel):
    guild_id: str
    name: str
    tag: str
    owner_id: int
    members: list[GuildMember] = []
    level: int = 1
    xp: int = 0
    description: str = ""
    logo: str = ""
    member_limit: int = 20
    is_recruiting: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)
    guild_wars_wins: int = 0
    guild_wars_losses: int = 0
    total_guild_damage: int = 0

    class Config:
        arbitrary_types_allowed = True
