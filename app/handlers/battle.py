import uuid
from datetime import datetime
from typing import Optional
from pyrogram import Client, filters
from pyrogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from app.config import Config
from app.models.user import UserModel
from app.models.match import MatchModel
from app.models.enums import MatchStatus
from app.repositories.user_repo import UserRepository
from app.repositories.match_repo import MatchRepository
from app.repositories.item_repo import ItemRepository
from app.services.battle_engine import BattleEngine
from app.services.economy import EconomyService
from app.services.season_service import SeasonService
from app.services.loot_service import LootService
from app.handlers.errors import handle_error
from app.utils.constants import ARENA_TOPICS

user_repo = UserRepository()
match_repo = MatchRepository()
item_repo = ItemRepository()
battle_engine = BattleEngine()
economy = EconomyService()
season_service = SeasonService()
loot_service = LootService()


def register_handlers(app: Client):
    @app.on_message(filters.command("accept"))
    async def accept_duel(client: Client, message: Message):
        pass

    @app.on_message(filters.command("forfeit"))
    async def forfeit_match(client: Client, message: Message):
        pass


async def start_battle(client: Client, msg: Message, match: MatchModel, user: UserModel):
    weapons = await item_repo.get_user_weapons(user.user_id)
    keyboard = []
    for wpn in weapons:
        keyboard.append([
            InlineKeyboardButton(
                f"{wpn.name} [{wpn.rarity.upper()}] (+{wpn.power})",
                callback_data=f"select_weapon_{match.match_id}_{wpn.weapon_id}"
            )
        ])

    await msg.edit_text(
        f"⚔️ **Battle Preparation**\n\n"
        f"Select your weapon:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def handle_weapon_selection(
    client: Client,
    callback_query: CallbackQuery,
    match_id: str,
    weapon_id: str,
):
    match = await match_repo.get_match(match_id)
    if not match:
        await callback_query.answer("Match no longer exists", show_alert=True)
        return

    user_id = callback_query.from_user.id
    wpn = await item_repo.get_weapon(weapon_id)
    if not wpn or wpn.owner_id != user_id:
        await callback_query.answer("Invalid weapon", show_alert=True)
        return

    if user_id == match.player1_id:
        match.player1_weapon = weapon_id
    elif user_id == match.player2_id:
        match.player2_weapon = weapon_id
    else:
        await callback_query.answer("You are not part of this match", show_alert=True)
        return

    await match_repo.update_match(match_id, {
        "player1_weapon": match.player1_weapon,
        "player2_weapon": match.player2_weapon,
    })

    await callback_query.answer("Weapon selected!", show_alert=False)

    if match.player1_weapon and match.player2_weapon:
        await execute_battle(client, callback_query.message, match)
    else:
        await callback_query.message.edit_text(
            f"⚔️ **Waiting for opponent...**\n\n"
            f"Your weapon: {wpn.name}\n"
            f"Opponent is still choosing..."
        )


async def execute_battle(client: Client, msg: Message, match: MatchModel):
    user1 = await user_repo.get(match.player1_id)
    user2 = await user_repo.get(match.player2_id)

    if not user1 or not user2:
        await msg.edit_text("Error: Player data not found")
        return

    wpn1 = await item_repo.get_weapon(match.player1_weapon) if match.player1_weapon else None
    wpn2 = await item_repo.get_weapon(match.player2_weapon) if match.player2_weapon else None

    await msg.edit_text("⚔️ **Battle commencing!**\n\nPrepare to fight!")

    match = await battle_engine.simulate_battle(match, user1, user2, wpn1, wpn2)
    match.completed_at = datetime.utcnow()

    mmr_change_1, mmr_change_2 = battle_engine.calculate_mmr_change(user1.mmr, user2.mmr)
    match.mmr_change_1 = mmr_change_1 if match.winner_id == match.player1_id else mmr_change_2
    match.mmr_change_2 = mmr_change_2 if match.winner_id == match.player2_id else mmr_change_1

    await process_battle_results(match, user1, user2, wpn1, wpn2)

    await match_repo.update_match(match.match_id, {
        "status": match.status,
        "winner_id": match.winner_id,
        "loser_id": match.loser_id,
        "is_draw": match.is_draw,
        "turns": match.turns,
        "actions": [a.model_dump() for a in match.actions],
        "mmr_change_1": match.mmr_change_1,
        "mmr_change_2": match.mmr_change_2,
        "completed_at": match.completed_at,
    })

    await display_battle_result(client, msg, match, user1, user2)


async def process_battle_results(
    match: MatchModel,
    user1: UserModel,
    user2: UserModel,
    wpn1: Optional["WeaponModel"],
    wpn2: Optional["WeaponModel"],
):
    winner_id = match.winner_id
    loser_id = match.loser_id

    if winner_id:
        winner = user1 if winner_id == user1.user_id else user2
        loser = user2 if winner_id == user1.user_id else user1

        rewards = await economy.calculate_battle_rewards(winner, True)
        loser_rewards = await economy.calculate_battle_rewards(loser, False)

        match.orbs_reward = rewards["orbs"]
        match.xp_reward = rewards["xp"]

        await user_repo.add_xp(winner_id, rewards["xp"])
        await user_repo.add_orbs(winner_id, rewards["orbs"])
        await user_repo.add_xp(loser_id, loser_rewards["xp"])
        await user_repo.add_orbs(loser_id, loser_rewards["orbs"])

        winner_data = {
            "wins": winner.wins + 1,
            "win_streak": winner.win_streak + 1,
            "best_win_streak": max(winner.best_win_streak, winner.win_streak + 1),
            "total_matches": winner.total_matches + 1,
            "mmr": max(Config.MMR_MIN, winner.mmr + match.mmr_change_1 if winner_id == user1.user_id else winner.mmr + match.mmr_change_2),
        }
        loser_data = {
            "losses": loser.losses + 1,
            "win_streak": 0,
            "total_matches": loser.total_matches + 1,
            "mmr": max(Config.MMR_MIN, loser.mmr + match.mmr_change_2 if loser_id == user2.user_id else loser.mmr + match.mmr_change_1),
        }

        await user_repo.update_after_battle(winner_id, winner_data)
        await user_repo.update_after_battle(loser_id, loser_data)

        await season_service.add_points(winner_id, 10)
        await season_service.add_battle_pass_xp(winner_id, 50)

        player1_dmg = sum(a.damage for a in match.actions if a.actor_id == match.player1_id)
        player2_dmg = sum(a.damage for a in match.actions if a.actor_id == match.player2_id)
        await user_repo.increment_stat(match.player1_id, "total_damage_dealt", player1_dmg)
        await user_repo.increment_stat(match.player1_id, "total_damage_taken", player2_dmg)
        await user_repo.increment_stat(match.player2_id, "total_damage_dealt", player2_dmg)
        await user_repo.increment_stat(match.player2_id, "total_damage_taken", player1_dmg)

        drop = await loot_service.roll_drop(
            winner.stats.luck,
            winner.pity_counter
        )
        if drop:
            await item_repo.add_to_inventory(winner_id, drop.item_id)
            match.dropped_item = drop.item_id

        if winner.pity_counter > 0:
            await user_repo.update(winner_id, {"pity_counter": 0})
        await user_repo.update(loser_id, {"pity_counter": loser.pity_counter + 1})

    elif match.is_draw:
        await user_repo.update_after_battle(match.player1_id, {"draws": user1.draws + 1, "total_matches": user1.total_matches + 1})
        await user_repo.update_after_battle(match.player2_id, {"draws": user2.draws + 1, "total_matches": user2.total_matches + 1})


async def display_battle_result(
    client: Client,
    msg: Message,
    match: MatchModel,
    user1: UserModel,
    user2: UserModel,
):
    if match.is_draw:
        result_text = "🤝 **It's a Draw!**"
    else:
        winner_name = user1.display_name if match.winner_id == user1.user_id else user2.display_name
        result_text = f"🏆 **{winner_name} wins!**"

    action_summary = ""
    for action in match.actions[-5:]:
        action_summary += f"• {action.description}\n"

    drop_text = ""
    if match.dropped_item:
        item = await item_repo.get_item(match.dropped_item)
        if item:
            drop_text = f"\n🎁 **Item Dropped:** {item.name} [{item.rarity.upper()}]"

    rating_text = ""
    if match.mmr_change_1:
        c1 = "+" if match.mmr_change_1 > 0 else ""
        c2 = "+" if match.mmr_change_2 > 0 else ""
        rating_text = f"\n📊 Rating: P1 {c1}{match.mmr_change_1} | P2 {c2}{match.mmr_change_2}"

    await msg.edit_text(
        f"{result_text}\n\n"
        f"⚔️ **Battle Log** (last 5 actions):\n{action_summary}\n"
        f"━━━━━━━━━━━━━━\n"
        f"Turns: {match.turns}\n"
        f"XP Earned: +{match.xp_reward} ⭐\n"
        f"Orbs Earned: +{match.orbs_reward} 💠"
        f"{drop_text}"
        f"{rating_text}\n"
        f"━━━━━━━━━━━━━━",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("◀️ Back to Lobby", callback_data="back_lobby")]
        ])
    )


async def send_global_announcement(client: Client, match: MatchModel, user1: UserModel, user2: UserModel):
    winner_name = user1.display_name if match.winner_id == user1.user_id else user2.display_name
    loser_name = user2.display_name if match.winner_id == user1.user_id else user1.display_name

    announcement = (
        f"⚔️ **Battle Result!**\n\n"
        f"{winner_name} defeated {loser_name}\n"
        f"+{match.orbs_reward} 💠 Orbs | +{match.xp_reward} ⭐ XP"
    )

    if match.dropped_item:
        item = await item_repo.get_item(match.dropped_item)
        if item:
            announcement += f"\n🎁 {item.name} [{item.rarity.upper()}] dropped!"

    return announcement
