import asyncio
import random
import uuid
from datetime import datetime
from typing import Optional
from app.config import Config
from app.core.database import Database
from app.models.user import UserModel
from app.models.match import MatchModel
from app.models.enums import MatchStatus
from app.repositories.user_repo import UserRepository
from app.repositories.match_repo import MatchRepository


class MatchmakingService:
    def __init__(self):
        self.queue: list[tuple[int, asyncio.Event]] = []
        self._lock = asyncio.Lock()
        self.user_repo = UserRepository()
        self.match_repo = MatchRepository()

    async def join_queue(self, user_id: int) -> asyncio.Event:
        event = asyncio.Event()
        async with self._lock:
            self.queue.append((user_id, event))
        return event

    async def leave_queue(self, user_id: int):
        async with self._lock:
            self.queue[:] = [(uid, ev) for uid, ev in self.queue if uid != user_id]

    async def find_match(self, user_id: int, user: UserModel) -> Optional[MatchModel]:
        event = await self.join_queue(user_id)

        try:
            opponent = await self._find_opponent(user)
            if opponent is None:
                return None

            match_id = f"match_{uuid.uuid4().hex[:12]}"
            match = MatchModel(
                match_id=match_id,
                player1_id=user_id,
                player2_id=opponent.user_id,
                status=MatchStatus.FOUND,
                created_at=datetime.utcnow(),
            )

            await self.match_repo.create_match(match)
            await self.leave_queue(user_id)
            await self.leave_queue(opponent.user_id)

            return match

        except asyncio.TimeoutError:
            await self.leave_queue(user_id)
            return None

    async def _find_opponent(self, user: UserModel) -> Optional[UserModel]:
        async with self._lock:
            candidates = [(uid, ev) for uid, ev in self.queue if uid != user.user_id]

        if not candidates:
            return None

        best_match = None
        best_score = float("inf")

        for candidate_id, _ in candidates:
            candidate = await self.user_repo.get(candidate_id)
            if not candidate:
                continue

            score = self._match_score(user, candidate)
            if score < best_score:
                best_score = score
                best_match = candidate

        return best_match

    @staticmethod
    def _match_score(user1: UserModel, user2: UserModel) -> float:
        mmr_diff = abs(user1.mmr - user2.mmr)
        level_diff = abs(user1.level - user2.level) * 10
        power_diff = abs(user1.power_score - user2.power_score) * 0.5
        return mmr_diff + level_diff + power_diff

    async def get_queue_size(self) -> int:
        async with self._lock:
            return len(self.queue)

    async def is_in_queue(self, user_id: int) -> bool:
        async with self._lock:
            return any(uid == user_id for uid, _ in self.queue)
