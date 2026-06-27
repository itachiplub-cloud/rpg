from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from app.models.enums import SeasonStatus


class SeasonReward(BaseModel):
    rank_min: int = 1
    rank_max: int = 10
    rewards: dict[str, int] = {}
    title: str = ""


class SeasonModel(BaseModel):
    season_id: str
    name: str
    number: int = 1
    status: SeasonStatus = SeasonStatus.UPCOMING
    start_date: datetime
    end_date: datetime
    description: str = ""
    rewards: list[SeasonReward] = []
    battle_pass_item_id: Optional[str] = None
    top_players: list[int] = []
    min_level: int = 1
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        arbitrary_types_allowed = True
        use_enum_values = True


class QuestModel(BaseModel):
    quest_id: str
    user_id: int
    title: str
    description: str = ""
    quest_type: str = "daily"
    objective_type: str = "win_matches"
    objective_target: int = 1
    objective_progress: int = 0
    rewards: dict[str, int] = {}
    status: str = "active"
    expires_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None


class LeaderboardEntry(BaseModel):
    user_id: int
    username: str = ""
    score: int = 0
    rank: int = 0
    season_id: str = ""
    category: str = "pvp"
    updated_at: datetime = Field(default_factory=datetime.utcnow)
