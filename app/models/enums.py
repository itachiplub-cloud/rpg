from enum import Enum


class Rarity(str, Enum):
    COMMON = "common"
    UNCOMMON = "uncommon"
    RARE = "rare"
    EPIC = "epic"
    LEGENDARY = "legendary"
    MYTHIC = "mythic"
    ANCIENT = "ancient"
    DIVINE = "divine"
    CELESTIAL = "celestial"

    @classmethod
    def order(cls) -> dict[str, int]:
        return {
            cls.COMMON: 0,
            cls.UNCOMMON: 1,
            cls.RARE: 2,
            cls.EPIC: 3,
            cls.LEGENDARY: 4,
            cls.MYTHIC: 5,
            cls.ANCIENT: 6,
            cls.DIVINE: 7,
            cls.CELESTIAL: 8,
        }

    @property
    def level(self) -> int:
        return self.order()[self.value]

    @property
    def color(self) -> str:
        return {
            self.COMMON: "#9d9d9d",
            self.UNCOMMON: "#1eff00",
            self.RARE: "#0070dd",
            self.EPIC: "#a335ee",
            self.LEGENDARY: "#ff8000",
            self.MYTHIC: "#e6cc80",
            self.ANCIENT: "#00ffcc",
            self.DIVINE: "#ffd700",
            self.CELESTIAL: "#ff6bff",
        }[self.value]

    @classmethod
    def from_value(cls, value: str) -> "Rarity":
        for r in cls:
            if r.value == value:
                return r
            return cls.COMMON


class WeaponType(str, Enum):
    SWORD = "sword"
    KATANA = "katana"
    AXE = "axe"
    BOW = "bow"
    DAGGER = "dagger"
    HAMMER = "hammer"
    MAGIC_STAFF = "magic_staff"
    SCYTHE = "scythe"
    SPEAR = "spear"


class ItemType(str, Enum):
    WEAPON = "weapon"
    ARMOR = "armor"
    ACCESSORY = "accessory"
    POTION = "potion"
    MATERIAL = "material"
    CHEST = "chest"
    ARTIFACT = "artifact"
    RUNE = "rune"
    PET = "pet"
    TITLE = "title"
    KEY = "key"
    TOKEN = "token"
    SPECIAL = "special"


class DungeonType(str, Enum):
    FIRE = "fire"
    WATER = "water"
    EARTH = "earth"
    WIND = "wind"
    LIGHT = "light"
    DARK = "dark"
    CHAOS = "chaos"


class BossTier(str, Enum):
    NORMAL = "normal"
    ELITE = "elite"
    LEGENDARY = "legendary"
    MYTHIC = "mythic"
    DIVINE = "divine"
    CELESTIAL = "celestial"


class MatchStatus(str, Enum):
    SEARCHING = "searching"
    FOUND = "found"
    ARENA_CREATED = "arena_created"
    WEAPON_SELECT = "weapon_select"
    READY = "ready"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    TIMEOUT = "timeout"


class ArenaRank(str, Enum):
    BRONZE = "bronze"
    SILVER = "silver"
    GOLD = "gold"
    PLATINUM = "platinum"
    DIAMOND = "diamond"
    MASTER = "master"
    GRANDMASTER = "grandmaster"
    LEGEND = "legend"
    MYTHIC = "mythic"


class AdminLevel(str, Enum):
    MODERATOR = "moderator"
    ADMIN = "admin"
    SUPER_ADMIN = "super_admin"
    OWNER = "owner"


class SeasonStatus(str, Enum):
    UPCOMING = "upcoming"
    ACTIVE = "active"
    ENDED = "ended"


class QuestType(str, Enum):
    DAILY = "daily"
    WEEKLY = "weekly"
    SEASONAL = "seasonal"
    EVENT = "event"


class QuestStatus(str, Enum):
    ACTIVE = "active"
    COMPLETED = "completed"
    CLAIMED = "claimed"
    EXPIRED = "expired"


class DungeonDifficulty(str, Enum):
    NORMAL = "normal"
    HARD = "hard"
    EXPERT = "expert"
    NIGHTMARE = "nightmare"
    HELL = "hell"


class BuffType(str, Enum):
    ATTACK_UP = "attack_up"
    DEFENSE_UP = "defense_up"
    SPEED_UP = "speed_up"
    CRIT_UP = "crit_up"
    ATTACK_DOWN = "attack_down"
    DEFENSE_DOWN = "defense_down"
    SPEED_DOWN = "speed_down"
    POISON = "poison"
    BURN = "burn"
    FREEZE = "freeze"
    SHIELD = "shield"
    HEAL = "heal"
    REGEN = "regen"
    STUN = "stun"


class SkillTarget(str, Enum):
    SELF = "self"
    SINGLE_ENEMY = "single_enemy"
    ALL_ENEMIES = "all_enemies"
    ALL_ALLIES = "all_allies"
    RANDOM_ENEMY = "random_enemy"
    ALL = "all"
