import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")
    API_ID: int = int(os.getenv("API_ID", "0"))
    API_HASH: str = os.getenv("API_HASH", "")

    MONGO_URI: str = os.getenv("MONGO_URI", "mongodb://localhost:27017")
    MONGO_DB: str = os.getenv("MONGO_DB", "shadow_legends")

    REDIS_HOST: str = os.getenv("REDIS_HOST", "localhost")
    REDIS_PORT: int = int(os.getenv("REDIS_PORT", "6379"))
    REDIS_DB: int = int(os.getenv("REDIS_DB", "0"))
    REDIS_PASSWORD: str = os.getenv("REDIS_PASSWORD", "")

    OWNER_ID: int = int(os.getenv("OWNER_ID", "0"))
    SUPER_ADMIN_IDS: list[int] = [
        int(x.strip()) for x in os.getenv("SUPER_ADMIN_IDS", "").split(",") if x.strip()
    ]
    ADMIN_IDS: list[int] = [
        int(x.strip()) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip()
    ]

    DEFAULT_LUCK: float = 5.0
    BASE_HP: int = 1000
    BASE_ATTACK: int = 100
    BASE_DEFENSE: int = 50
    BASE_SPEED: int = 100
    BASE_ENERGY: int = 100
    BASE_MANA: int = 50
    BASE_CRIT_RATE: float = 5.0
    BASE_CRIT_DAMAGE: float = 150.0
    XP_PER_LEVEL: int = 1000
    MAX_LEVEL: int = 100
    STARTING_ORBS: int = 100
    INVENTORY_SLOTS: int = 50
    DUNGEON_COOLDOWN: int = 60
    BOSS_COOLDOWN: int = 60
    DAILY_RESET_HOUR: int = 0
    WEEKLY_RESET_DAY: int = 0
    SEASON_DURATION_DAYS: int = 30
    ARENA_CLEANUP_SECONDS: int = 10
    MATCHMAKING_TIMEOUT: int = 120

    DROP_RATE_COMMON: float = 40.0
    DROP_RATE_UNCOMMON: float = 25.0
    DROP_RATE_RARE: float = 17.0
    DROP_RATE_EPIC: float = 10.0
    DROP_RATE_LEGENDARY: float = 5.0
    DROP_RATE_MYTHIC: float = 2.0
    DROP_RATE_ANCIENT: float = 0.8
    DROP_RATE_DIVINE: float = 0.15
    DROP_RATE_CELESTIAL: float = 0.05

    PITY_COUNTER_MAX: int = 50
    PITY_MYTHIC_GUARANTEE: int = 100

    MMR_K_FACTOR: int = 32
    MMR_DEFAULT: int = 1000
    MMR_MIN: int = 100

    SHOP_REFRESH_HOURS: int = 24
    MAX_QUEUE_SIZE: int = 1000

    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")

    @classmethod
    def get_admin_ids(cls) -> list[int]:
        return list(set([cls.OWNER_ID] + cls.SUPER_ADMIN_IDS + cls.ADMIN_IDS))

    @classmethod
    def is_owner(cls, user_id: int) -> bool:
        return user_id == cls.OWNER_ID

    @classmethod
    def is_super_admin(cls, user_id: int) -> bool:
        return user_id == cls.OWNER_ID or user_id in cls.SUPER_ADMIN_IDS

    @classmethod
    def is_admin(cls, user_id: int) -> bool:
        return user_id in cls.get_admin_ids()
