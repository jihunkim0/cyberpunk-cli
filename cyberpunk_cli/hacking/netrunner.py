from typing import Dict, List, Optional, Tuple
from pydantic import BaseModel, Field
import time
import random

from ..character.character import Character
from ..character.stats import AttributeType, SkillType, PerkType
from .quickhacks import QuickhackType, QuickhackResult, QuickhackCatalog, RAMSystem
from .ice import ICESystem
from .breach import BreachProtocolGame, BreachDifficulty


class NetrunnerSession(BaseModel):
    character_ref: Character = Field(exclude=True)
    ram_system: RAMSystem
    active_quickhacks: Dict[QuickhackType, float] = Field(default_factory=dict)
    session_start_time: float = Field(default_factory=time.time)
    total_ram_consumed: int = Field(default=0)
    successful_hacks: int = Field(default=0)
    failed_hacks: int = Field(default=0)

    def __init__(self, character: Character, **data):
        intelligence = character.get_effective_attribute(AttributeType.INTELLIGENCE)
        data["character_ref"] = character
        data["ram_system"] = RAMSystem(intelligence=intelligence)
        super().__init__(**data)

    def get_effective_quickhacking_skill(self) -> int:
        return self.character_ref.get_effective_skill_level(SkillType.QUICKHACKING)

    def get_effective_breach_protocol_skill(self) -> int:
        return self.character_ref.get_effective_skill_level(SkillType.BREACH_PROTOCOL)

    def get_stealth_rating(self) -> int:
        intelligence = self.character_ref.get_effective_attribute(
            AttributeType.INTELLIGENCE
        )
        quickhacking_skill = self.get_effective_quickhacking_skill()
        return intelligence + (quickhacking_skill // 2)

    def has_perk(self, perk_type: PerkType) -> bool:
        return self.character_ref.stats.perks[perk_type].unlocked

    def get_ram_recovery_rate(self) -> float:
        base_rate = 1.0
        intelligence = self.character_ref.get_effective_attribute(
            AttributeType.INTELLIGENCE
        )
        return base_rate + (intelligence * 0.1)

    def update_cooldowns(self, time_delta: float):
        expired_hacks = []
        for quickhack_type, remaining_time in self.active_quickhacks.items():
            new_time = remaining_time - time_delta
            if new_time <= 0:
                expired_hacks.append(quickhack_type)
            else:
                self.active_quickhacks[quickhack_type] = new_time

        for hack in expired_hacks:
            del self.active_quickhacks[hack]

    def is_quickhack_on_cooldown(self, quickhack_type: QuickhackType) -> bool:
        return quickhack_type in self.active_quickhacks

    def get_session_stats(self) -> Dict:
        session_time = time.time() - self.session_start_time
        return {
            "session_duration": session_time,
            "ram_status": f"{self.ram_system.current_ram}/{self.ram_system.max_ram}",
            "ram_percentage": self.ram_system.get_ram_percentage(),
            "total_ram_consumed": self.total_ram_consumed,
            "successful_hacks": self.successful_hacks,
            "failed_hacks": self.failed_hacks,
            "success_rate": (
                self.successful_hacks
                / max(1, self.successful_hacks + self.failed_hacks)
                * 100
            ),
            "active_cooldowns": len(self.active_quickhacks),
        }


class HackingTarget(BaseModel):
    target_id: str
    name: str
    target_type: str
    health: int = Field(default=100, ge=0)
    max_health: int = Field(default=100, ge=0)
    is_alive: bool = Field(default=True)
    vulnerabilities: List[QuickhackType] = Field(default_factory=list)
    resistances: List[QuickhackType] = Field(default_factory=list)
    active_effects: Dict[str, float] = Field(default_factory=dict)

    def take_damage(self, damage: int) -> int:
        actual_damage = min(damage, self.health)
        self.health -= actual_damage
        if self.health <= 0:
            self.is_alive = False
        return actual_damage

    def is_vulnerable_to(self, quickhack_type: QuickhackType) -> bool:
        return quickhack_type in self.vulnerabilities

    def is_resistant_to(self, quickhack_type: QuickhackType) -> bool:
        return quickhack_type in self.resistances

    def add_effect(self, effect_name: str, duration: float):
        self.active_effects[effect_name] = duration

    def update_effects(self, time_delta: float):
        expired_effects = []
        for effect, remaining_time in self.active_effects.items():
            new_time = remaining_time - time_delta
            if new_time <= 0:
                expired_effects.append(effect)
            else:
                self.active_effects[effect] = new_time

        for effect in expired_effects:
            del self.active_effects[effect]


class NetrunnerEngine(BaseModel):
    current_session: Optional[NetrunnerSession] = None
    ice_system: ICESystem = Field(default_factory=ICESystem)
    breach_game: BreachProtocolGame = Field(default_factory=BreachProtocolGame)
    available_targets: Dict[str, HackingTarget] = Field(default_factory=dict)
    environment_alert_level: int = Field(default=0, ge=0, le=10)

    def start_netrunner_session(self, character: Character) -> Dict:
        self.current_session = NetrunnerSession(character)

        intelligence = character.get_effective_attribute(AttributeType.INTELLIGENCE)
        quickhacking_skill = character.get_effective_skill_level(SkillType.QUICKHACKING)

        return {
            "session_started": True,
            "ram_capacity": self.current_session.ram_system.max_ram,
            "intelligence": intelligence,
            "quickhacking_skill": quickhacking_skill,
            "available_quickhacks": len(
                QuickhackCatalog.get_available_quickhacks(quickhacking_skill)
            ),
        }

    def end_netrunner_session(self) -> Optional[Dict]:
        if not self.current_session:
            return None

        stats = self.current_session.get_session_stats()

        xp_gained = self.current_session.successful_hacks * 25
        if self.current_session.character_ref:
            self.current_session.character_ref.level.add_experience(xp_gained)

        self.current_session = None
        return {**stats, "experience_gained": xp_gained}

    def execute_quickhack(
        self, quickhack_type: QuickhackType, target_id: str
    ) -> QuickhackResult:
        if not self.current_session:
            return QuickhackResult(
                success=False, ram_consumed=0, message="No active netrunner session"
            )

        quickhack = QuickhackCatalog.get_quickhack(quickhack_type)
        if not quickhack:
            return QuickhackResult(
                success=False, ram_consumed=0, message="Unknown quickhack type"
            )

        session = self.current_session

        if session.get_effective_quickhacking_skill() < quickhack.required_skill_level:
            return QuickhackResult(
                success=False,
                ram_consumed=0,
                message=f"Requires quickhacking skill level {quickhack.required_skill_level}",
            )

        if session.is_quickhack_on_cooldown(quickhack_type):
            return QuickhackResult(
                success=False,
                ram_consumed=0,
                message=f"{quickhack.name} is on cooldown",
            )

        if not session.ram_system.can_execute_quickhack(quickhack):
            return QuickhackResult(
                success=False,
                ram_consumed=0,
                message=f"Insufficient RAM (need {quickhack.ram_cost}, have {session.ram_system.current_ram})",
            )

        session.ram_system.consume_ram(quickhack.ram_cost)
        session.total_ram_consumed += quickhack.ram_cost
        session.active_quickhacks[quickhack_type] = quickhack.cooldown

        intelligence = session.character_ref.get_effective_attribute(
            AttributeType.INTELLIGENCE
        )
        quickhacking_skill = session.get_effective_quickhacking_skill()

        target = self.available_targets.get(target_id)
        if not target:
            session.failed_hacks += 1
            return QuickhackResult(
                success=False,
                ram_consumed=quickhack.ram_cost,
                message="Target not found",
            )

        success_chance = 0.7
        if target.is_vulnerable_to(quickhack_type):
            success_chance += 0.2
        if target.is_resistant_to(quickhack_type):
            success_chance -= 0.3

        if session.has_perk(PerkType.QUICKHACK_DAMAGE):
            success_chance += 0.1

        success_chance = max(0.1, min(0.95, success_chance))
        hack_successful = random.random() < success_chance

        if not hack_successful:
            session.failed_hacks += 1
            self.environment_alert_level = min(10, self.environment_alert_level + 1)
            return QuickhackResult(
                success=False,
                ram_consumed=quickhack.ram_cost,
                message=f"{quickhack.name} failed to execute",
            )

        session.successful_hacks += 1

        damage_dealt = quickhack.get_scaled_damage(intelligence, quickhacking_skill)
        effect_duration = quickhack.get_scaled_duration(
            intelligence, quickhacking_skill
        )

        actual_damage = 0
        if damage_dealt > 0:
            damage_multiplier = 1.0
            if session.has_perk(PerkType.QUICKHACK_DAMAGE):
                damage_multiplier += 0.25
            if target.is_vulnerable_to(quickhack_type):
                damage_multiplier += 0.5

            final_damage = int(damage_dealt * damage_multiplier)
            actual_damage = target.take_damage(final_damage)

        if effect_duration > 0:
            target.add_effect(quickhack.name, effect_duration)

        spread_targets = []
        if (
            quickhack.effects.spread_chance > 0
            and random.random() < quickhack.effects.spread_chance
        ):
            nearby_targets = [
                t
                for t in self.available_targets.values()
                if t.target_id != target_id and t.is_alive
            ]
            if nearby_targets:
                spread_target = random.choice(nearby_targets)
                spread_damage = actual_damage // 2
                if spread_damage > 0:
                    spread_target.take_damage(spread_damage)
                    spread_targets.append(spread_target.name)

        return QuickhackResult(
            success=True,
            damage_dealt=actual_damage,
            effect_duration=effect_duration,
            target_disabled=not target.is_alive,
            spread_to_targets=spread_targets,
            ram_consumed=quickhack.ram_cost,
            message=f"{quickhack.name} executed successfully on {target.name}",
        )

    def start_breach_protocol(self, difficulty: BreachDifficulty) -> Dict:
        if not self.current_session:
            return {"error": "No active netrunner session"}

        breach_skill = self.current_session.get_effective_breach_protocol_skill()

        time_bonus = 0
        if self.current_session.has_perk(PerkType.BREACH_TIME):
            time_bonus = 10

        self.breach_game.start_breach(difficulty, breach_skill)

        if time_bonus > 0:
            self.breach_game.time_limit += time_bonus
            self.breach_game.time_remaining += time_bonus

        return {
            "breach_started": True,
            "difficulty": difficulty.value,
            "time_limit": self.breach_game.time_limit,
            "buffer_size": self.breach_game.buffer_size,
            "daemon_count": len(self.breach_game.daemons),
            "grid": self.breach_game.grid.get_grid_display(),
        }

    def make_breach_move(self, row: int, col: int) -> Tuple[bool, str, Dict]:
        success, message = self.breach_game.make_move(row, col)
        game_state = self.breach_game.get_game_state()
        return success, message, game_state

    def end_breach_protocol(self) -> Dict:
        results = self.breach_game.end_breach()

        if self.current_session and results["eddies_earned"] > 0:
            self.current_session.character_ref.resources.add_money(
                results["eddies_earned"]
            )

        return results

    def add_hacking_target(self, target: HackingTarget):
        self.available_targets[target.target_id] = target

    def remove_hacking_target(self, target_id: str) -> bool:
        return self.available_targets.pop(target_id, None) is not None

    def get_available_quickhacks(self) -> List[Dict]:
        if not self.current_session:
            return []

        skill_level = self.current_session.get_effective_quickhacking_skill()
        available = QuickhackCatalog.get_available_quickhacks(skill_level)

        return [
            {
                "type": hack.type.value,
                "name": hack.name,
                "description": hack.description,
                "ram_cost": hack.ram_cost,
                "cooldown": hack.cooldown,
                "required_skill": hack.required_skill_level,
                "on_cooldown": self.current_session.is_quickhack_on_cooldown(hack.type),
            }
            for hack in available
        ]

    def get_system_status(self) -> Dict:
        if not self.current_session:
            return {"error": "No active session"}

        session_stats = self.current_session.get_session_stats()
        ice_status = self.ice_system.get_system_status()

        return {
            "session": session_stats,
            "ice_system": ice_status,
            "environment_alert": self.environment_alert_level,
            "active_targets": len(
                [t for t in self.available_targets.values() if t.is_alive]
            ),
            "breach_active": self.breach_game.game_active,
        }

    def update_systems(self, time_delta: float) -> List[str]:
        messages = []

        if self.current_session:
            self.current_session.update_cooldowns(time_delta)

            recovery_rate = self.current_session.get_ram_recovery_rate()
            self.current_session.ram_system.recovery_rate = recovery_rate
            ram_recovered = self.current_session.ram_system.recover_ram()
            if ram_recovered > 0:
                messages.append(f"RAM recovered: +{ram_recovered}")

        for target in self.available_targets.values():
            target.update_effects(time_delta)

        ice_messages = self.ice_system.update_system(time_delta)
        messages.extend(ice_messages)

        if self.breach_game.game_active:
            if not self.breach_game.update_timer(time_delta):
                messages.append("Breach protocol time expired!")

        if self.environment_alert_level > 0:
            self.environment_alert_level = max(
                0, int(self.environment_alert_level - (time_delta * 0.1))
            )

        return messages
