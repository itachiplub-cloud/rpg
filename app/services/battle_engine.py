import random
import math
from typing import Optional
from app.models.user import UserModel
from app.models.item import WeaponModel
from app.models.match import MatchModel, BattleState, BattleAction, Buff
from app.models.enums import BuffType, MatchStatus


class BattleEngine:
    MAX_TURNS = 50

    @staticmethod
    def calculate_damage(
        attacker_atk: int,
        defender_def: int,
        crit_rate: float,
        crit_damage: float,
        luck: float = 0.0,
        weapon_damage: int = 0,
        is_skill: bool = False,
        skill_multiplier: float = 1.0,
    ) -> tuple[int, bool, bool]:
        miss_chance = max(5.0 - luck, 0.0)
        if random.random() * 100 < miss_chance:
            return 0, False, True

        base_damage = (attacker_atk + weapon_damage) - (defender_def * 0.5)
        base_damage = max(base_damage, 1)

        if is_skill:
            base_damage *= skill_multiplier

        variance = random.uniform(0.85, 1.15)
        raw_damage = base_damage * variance

        is_critical = random.random() * 100 < crit_rate + luck
        if is_critical:
            raw_damage *= crit_damage / 100.0

        return int(max(raw_damage, 1)), is_critical, False

    @staticmethod
    def create_battle_state(user: UserModel, weapon: Optional[WeaponModel] = None) -> BattleState:
        hp = user.stats.hp
        max_hp = user.stats.max_hp
        atk = user.stats.attack
        defense = user.stats.defense
        speed = user.stats.speed
        crit_rate = user.stats.crit_rate
        crit_damage = user.stats.crit_damage

        if weapon:
            hp += weapon.hp_bonus
            max_hp += weapon.hp_bonus
            atk += weapon.damage
            defense += weapon.defense_bonus
            speed += weapon.speed_bonus
            crit_rate += weapon.crit_rate_bonus
            crit_damage += weapon.crit_damage_bonus

        return BattleState(
            hp=int(hp),
            max_hp=int(max_hp),
            energy=user.stats.energy,
            max_energy=user.stats.max_energy,
            mana=user.stats.mana,
            max_mana=user.stats.max_mana,
            attack=int(atk),
            defense=int(defense),
            speed=int(speed),
            crit_rate=crit_rate,
            crit_damage=crit_damage,
        )

    @staticmethod
    def get_weapon_damage(weapon: Optional[WeaponModel]) -> int:
        if not weapon:
            return 0
        return int(weapon.damage * weapon.rarity_multiplier * (1 + weapon.upgrade_level * 0.1))

    async def simulate_battle(
        self,
        match: MatchModel,
        player1: UserModel,
        player2: UserModel,
        weapon1: Optional[WeaponModel] = None,
        weapon2: Optional[WeaponModel] = None,
    ) -> MatchModel:
        state1 = self.create_battle_state(player1, weapon1)
        state2 = self.create_battle_state(player2, weapon2)
        weapon_dmg1 = self.get_weapon_damage(weapon1)
        weapon_dmg2 = self.get_weapon_damage(weapon2)

        match.player1_state = state1
        match.player2_state = state2
        match.status = MatchStatus.IN_PROGRESS
        actions = []

        for turn in range(1, self.MAX_TURNS + 1):
            if state1.hp <= 0 or state2.hp <= 0:
                break

            attacker_state = state1 if state1.speed >= state2.speed else state2
            defender_state = state2 if state1.speed >= state2.speed else state1
            attacker_weapon_dmg = weapon_dmg1 if attacker_state == state1 else weapon_dmg2
            attacker_player = player1 if attacker_state == state1 else player2
            defender_player = player2 if attacker_state == state1 else player1
            attacker_is_p1 = attacker_state == state1

            self._apply_dot(attacker_state, turn)
            self._apply_dot(defender_state, turn)

            if defender_state.is_frozen or defender_state.is_stunned:
                action = BattleAction(
                    turn=turn,
                    actor_id=defender_player.user_id,
                    action_type="skip",
                    description=f"{defender_player.display_name} is incapacitated!",
                )
                actions.append(action)
                attacker_state, defender_state = defender_state, attacker_state
                attacker_weapon_dmg = weapon_dmg1 if attacker_state == state1 else weapon_dmg2
                attacker_player = player1 if attacker_state == state1 else player2
                defender_player = player2 if attacker_state == state1 else player1
                attacker_is_p1 = attacker_state == state1
                self._tick_buffs(attacker_state)
                continue

            dmg, is_crit, is_miss = self.calculate_damage(
                attacker_state.attack,
                defender_state.defense,
                attacker_state.crit_rate,
                attacker_state.crit_damage,
                attacker_player.stats.luck,
                attacker_weapon_dmg,
            )

            if defender_state.is_shielded and defender_state.shield_value > 0:
                absorbed = min(dmg, defender_state.shield_value)
                defender_state.shield_value -= absorbed
                dmg -= absorbed
                if defender_state.shield_value <= 0:
                    defender_state.is_shielded = False

            defender_state.hp = max(0, defender_state.hp - dmg)
            attacker_state.energy = max(0, attacker_state.energy - 2)

            action = BattleAction(
                turn=turn,
                actor_id=attacker_player.user_id,
                action_type="attack",
                damage=dmg,
                is_critical=is_crit,
                is_miss=is_miss,
                description=self._format_attack_desc(
                    attacker_player.display_name,
                    defender_player.display_name,
                    dmg,
                    is_crit,
                    is_miss,
                ),
            )
            actions.append(action)

            if defender_state.hp <= 0:
                break

            self._tick_buffs(attacker_state)
            self._tick_buffs(defender_state)

            state1, state2 = state2, state1
            weapon_dmg1, weapon_dmg2 = weapon_dmg2, weapon_dmg1
            player1, player2 = player2, player1

        match.actions = actions
        match.turns = len([a for a in actions if a.damage > 0])
        match.status = MatchStatus.COMPLETED

        if state1.hp <= 0 and state2.hp <= 0:
            match.is_draw = True
        elif state1.hp <= 0:
            match.winner_id = match.player2_id
            match.loser_id = match.player1_id
        elif state2.hp <= 0:
            match.winner_id = match.player1_id
            match.loser_id = match.player2_id
        else:
            if state1.hp > state2.hp:
                match.winner_id = match.player1_id
                match.loser_id = match.player2_id
            elif state2.hp > state1.hp:
                match.winner_id = match.player2_id
                match.loser_id = match.player1_id
            else:
                match.is_draw = True

        return match

    @staticmethod
    def _apply_dot(state: BattleState, turn: int):
        if state.is_burning and state.burn_damage > 0:
            state.hp = max(0, state.hp - state.burn_damage)
        if state.is_poisoned and state.poison_damage > 0:
            state.hp = max(0, state.hp - state.poison_damage)

    @staticmethod
    def _tick_buffs(state: BattleState):
        for buff in state.buffs[:]:
            buff.remaining_turns -= 1
            if buff.remaining_turns <= 0:
                if buff.type == BuffType.ATTACK_UP:
                    state.attack -= int(buff.value)
                elif buff.type == BuffType.DEFENSE_UP:
                    state.defense -= int(buff.value)
                elif buff.type == BuffType.SPEED_UP:
                    state.speed -= int(buff.value)
                elif buff.type == BuffType.ATTACK_DOWN:
                    state.attack += int(buff.value)
                elif buff.type == BuffType.DEFENSE_DOWN:
                    state.defense += int(buff.value)
                state.buffs.remove(buff)

    @staticmethod
    def _format_attack_desc(attacker: str, defender: str, dmg: int, crit: bool, miss: bool) -> str:
        if miss:
            return f"{attacker} attacked {defender} but missed!"
        if crit:
            return f"{attacker} lands a CRITICAL strike on {defender} for {dmg} damage!"
        return f"{attacker} strikes {defender} for {dmg} damage!"

    @staticmethod
    def calculate_mmr_change(winner_mmr: int, loser_mmr: int) -> tuple[int, int]:
        expected_winner = 1 / (1 + 10 ** ((loser_mmr - winner_mmr) / 400))
        mmr_change = int(32 * (1 - expected_winner))
        return mmr_change, -mmr_change
