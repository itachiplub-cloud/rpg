from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from redis import asyncio as aioredis
from app.config import Config


class Database:
    client: AsyncIOMotorClient | None = None
    db: AsyncIOMotorDatabase | None = None
    redis: aioredis.Redis | None = None

    @classmethod
    async def connect(cls):
        cls.client = AsyncIOMotorClient(Config.MONGO_URI)
        cls.db = cls.client[Config.MONGO_DB]
        cls.redis = aioredis.Redis(
            host=Config.REDIS_HOST,
            port=Config.REDIS_PORT,
            db=Config.REDIS_DB,
            password=Config.REDIS_PASSWORD or None,
            decode_responses=True,
        )
        await cls._create_indexes()

    @classmethod
    async def disconnect(cls):
        if cls.client:
            cls.client.close()
        if cls.redis:
            await cls.redis.close()

    @classmethod
    async def _create_indexes(cls):
        users = cls.db["users"]
        await users.create_index("user_id", unique=True)
        await users.create_index("username")

        items = cls.db["items"]
        await items.create_index("item_id", unique=True)

        inventory = cls.db["inventory"]
        await inventory.create_index([("user_id", 1), ("item_id", 1)])
        await inventory.create_index("user_id")

        weapons = cls.db["weapons"]
        await weapons.create_index("weapon_id", unique=True)
        await weapons.create_index("owner_id")

        matches = cls.db["matches"]
        await matches.create_index("match_id", unique=True)
        await matches.create_index("players")
        await matches.create_index("created_at")

        leaderboards = cls.db["leaderboards"]
        await leaderboards.create_index([("season_id", 1), ("category", 1), ("rank", 1)])

        seasons = cls.db["seasons"]
        await seasons.create_index("season_id", unique=True)
        await seasons.create_index("active", 1)

        admins = cls.db["admins"]
        await admins.create_index("user_id", unique=True)

        logs = cls.db["logs"]
        await logs.create_index([("timestamp", -1)])
        await logs.create_index("user_id")

        cooldowns = cls.db["cooldowns"]
        await cooldowns.create_index([("user_id", 1), ("type", 1)], unique=True)

        shops = cls.db["shop"]
        await shops.create_index("shop_id", unique=True)

        quests = cls.db["quests"]
        await quests.create_index([("user_id", 1), ("quest_id", 1)], unique=True)

        dungeons = cls.db["dungeons"]
        await dungeons.create_index("dungeon_id", unique=True)

        bosses = cls.db["bosses"]
        await bosses.create_index("boss_id", unique=True)

        battle_logs = cls.db["battle_logs"]
        await battle_logs.create_index("match_id", unique=True)
        await battle_logs.create_index("players")

    @classmethod
    def get_db(cls) -> AsyncIOMotorDatabase:
        if cls.db is None:
            raise RuntimeError("Database not connected")
        return cls.db

    @classmethod
    def get_redis(cls) -> aioredis.Redis:
        if cls.redis is None:
            raise RuntimeError("Redis not connected")
        return cls.redis
