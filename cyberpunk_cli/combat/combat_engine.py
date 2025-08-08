from enum import Enum
from typing import Dict, List, Optional
from pydantic import BaseModel, Field
import random

from ..character.character import Character
from ..character.stats import AttributeType
from .weapons import WeaponBase, WEAPON_CATALOG
from .effects import EffectManager, DamageType, StatusEffect


class CombatState(Enum):
    WAITING = "waiting"
    ACTIVE = "active"
    STUNNED = "stunned"
    DEAD = "dead"


class ActionType(Enum):
    ATTACK = "attack"
    DEFEND = "defend"
    USE_ITEM = "use_item"
    MOVE = "move"
    SPECIAL = "special"


class DamageResult(BaseModel):
    base_damage: int
    final_damage: int
    damage_type: DamageType
    is_critical: bool
    effects_applied: List[StatusEffect] = Field(default_factory=list)
    blocked: bool = False
    armor_reduction: int = 0


class CombatAction(BaseModel):
    action_type: ActionType
    target_id: str
    weapon_name: Optional[str] = None
    item_name: Optional[str] = None
    special_ability: Optional[str] = None


class CombatParticipant(BaseModel):
    participant_id: str
    name: str
    health_current: int
    health_max: int
    initiative: int = Field(default=0)
    state: CombatState = Field(default=CombatState.WAITING)
    stunned: bool = Field(default=False)
    defending: bool = Field(default=False)
    effects: EffectManager = Field(default_factory=EffectManager)
    equipped_weapon: Optional[str] = None

    character_ref: Optional[Character] = Field(default=None, exclude=True)

    @classmethod
    def from_character(
        cls, character: Character, equipped_weapon: Optional[str] = None
    ) -> "CombatParticipant":
        return cls(
            participant_id=f"player_{character.name}",
            name=character.name,
            health_current=character.resources.health_current,
            health_max=character.resources.health_max,
            equipped_weapon=equipped_weapon,
            character_ref=character,
        )

    def take_damage(self, amount: int, damage_type: DamageType) -> int:
        if self.state == CombatState.DEAD:
            return 0

        armor_reduction = 0
        if self.character_ref:
            body_value = self.character_ref.get_effective_attribute(AttributeType.BODY)
            armor_reduction = body_value // 3

        final_damage = max(1, amount - armor_reduction)

        self.health_current = max(0, self.health_current - final_damage)

        if self.character_ref:
            self.character_ref.resources.health_current = self.health_current

        if self.health_current == 0:
            self.state = CombatState.DEAD

        return final_damage

    def heal(self, amount: int) -> int:
        if self.state == CombatState.DEAD:
            return 0

        healed = min(amount, self.health_max - self.health_current)
        self.health_current += healed

        if self.character_ref:
            self.character_ref.resources.health_current = self.health_current

        return healed

    def is_alive(self) -> bool:
        return self.state != CombatState.DEAD

    def can_act(self) -> bool:
        return self.is_alive() and not self.stunned

    def reset_turn_state(self):
        self.defending = False
        if self.is_alive() and not self.stunned:
            self.state = CombatState.WAITING


class CombatEngine(BaseModel):
    participants: Dict[str, CombatParticipant] = Field(default_factory=dict)
    turn_queue: List[str] = Field(default_factory=list)
    current_turn: int = Field(default=0)
    combat_active: bool = Field(default=False)
    combat_log: List[str] = Field(default_factory=list)

    def add_participant(self, participant: CombatParticipant):
        self.participants[participant.participant_id] = participant

    def start_combat(self) -> List[str]:
        self.combat_active = True
        self.combat_log = []
        self.current_turn = 0

        self._calculate_initiative()
        self._setup_turn_queue()

        self.log_message("Combat begins!")
        for participant_id in self.turn_queue:
            participant = self.participants[participant_id]
            self.log_message(f"{participant.name} initiative: {participant.initiative}")

        return self.combat_log.copy()

    def _calculate_initiative(self):
        for participant in self.participants.values():
            if participant.character_ref:
                reflexes = participant.character_ref.get_effective_attribute(
                    AttributeType.REFLEXES
                )
            else:
                reflexes = 8

            initiative_roll = random.randint(1, 10)
            participant.initiative = reflexes + initiative_roll

    def _setup_turn_queue(self):
        sorted_participants = sorted(
            self.participants.values(), key=lambda p: p.initiative, reverse=True
        )
        self.turn_queue = [p.participant_id for p in sorted_participants]

    def get_current_participant(self) -> Optional[CombatParticipant]:
        if not self.combat_active or not self.turn_queue:
            return None

        current_id = self.turn_queue[self.current_turn % len(self.turn_queue)]
        return self.participants.get(current_id)

    def process_action(self, action: CombatAction) -> List[str]:
        if not self.combat_active:
            return ["Combat is not active"]

        current_participant = self.get_current_participant()
        if not current_participant or not current_participant.can_act():
            return ["Current participant cannot act"]

        messages = []

        if action.action_type == ActionType.ATTACK:
            messages.extend(self._process_attack(current_participant, action))
        elif action.action_type == ActionType.DEFEND:
            messages.extend(self._process_defend(current_participant))
        elif action.action_type == ActionType.USE_ITEM:
            messages.extend(self._process_use_item(current_participant, action))

        self._advance_turn()

        if self._check_combat_end():
            messages.extend(self._end_combat())

        return messages

    def _process_attack(
        self, attacker: CombatParticipant, action: CombatAction
    ) -> List[str]:
        messages = []

        target = self.participants.get(action.target_id)
        if not target or not target.is_alive():
            return ["Invalid target"]

        weapon = None
        if action.weapon_name:
            weapon = WEAPON_CATALOG.get(action.weapon_name)
        elif attacker.equipped_weapon:
            weapon = WEAPON_CATALOG.get(attacker.equipped_weapon)

        if not weapon or not attacker.character_ref:
            return ["No valid weapon"]

        damage_result = self._calculate_damage(attacker, target, weapon)

        messages.append(f"{attacker.name} attacks {target.name} with {weapon.name}")

        if damage_result.is_critical:
            messages.append("CRITICAL HIT!")

        final_damage = target.take_damage(
            damage_result.final_damage, damage_result.damage_type
        )
        messages.append(
            f"{target.name} takes {final_damage} {damage_result.damage_type.value} damage"
        )

        for effect in damage_result.effects_applied:
            effect_msg = target.effects.apply_effect(effect, target)
            messages.append(effect_msg)

        if not target.is_alive():
            messages.append(f"{target.name} is defeated!")

        return messages

    def _calculate_damage(
        self, attacker: CombatParticipant, target: CombatParticipant, weapon: WeaponBase
    ) -> DamageResult:
        base_damage = weapon.calculate_damage(attacker.character_ref)

        is_critical = random.random() < weapon.get_critical_chance(
            attacker.character_ref
        )
        critical_multiplier = weapon.critical_multiplier if is_critical else 1.0

        defense_bonus = 0
        if target.defending:
            defense_bonus = 5

        final_damage = int(base_damage * critical_multiplier) - defense_bonus
        final_damage = max(1, final_damage)

        effects_applied = []
        if is_critical or random.random() < 0.1:
            effects_applied = weapon.get_status_effects()

        return DamageResult(
            base_damage=base_damage,
            final_damage=final_damage,
            damage_type=weapon.damage_type,
            is_critical=is_critical,
            effects_applied=effects_applied,
        )

    def _process_defend(self, participant: CombatParticipant) -> List[str]:
        participant.defending = True
        return [f"{participant.name} takes a defensive stance"]

    def _process_use_item(
        self, participant: CombatParticipant, action: CombatAction
    ) -> List[str]:
        if action.item_name == "health_pack":
            healed = participant.heal(50)
            return [f"{participant.name} uses health pack and recovers {healed} health"]
        return [f"{participant.name} uses {action.item_name}"]

    def process_turn_effects(self) -> List[str]:
        messages = []

        for participant in self.participants.values():
            if participant.is_alive():
                effect_messages = participant.effects.process_effects(participant)
                for msg in effect_messages:
                    messages.append(f"{participant.name}: {msg}")

                if not participant.is_alive():
                    messages.append(f"{participant.name} succumbs to their injuries!")

        return messages

    def _advance_turn(self):
        self.current_turn += 1

        for participant in self.participants.values():
            participant.reset_turn_state()

        if self.current_turn % len(self.turn_queue) == 0:
            effect_messages = self.process_turn_effects()
            self.combat_log.extend(effect_messages)

    def _check_combat_end(self) -> bool:
        alive_participants = [p for p in self.participants.values() if p.is_alive()]

        if len(alive_participants) <= 1:
            return True

        player_alive = any(
            p.participant_id.startswith("player_") for p in alive_participants
        )
        enemy_alive = any(
            p.participant_id.startswith("enemy_") for p in alive_participants
        )

        return not (player_alive and enemy_alive)

    def _end_combat(self) -> List[str]:
        self.combat_active = False

        alive_participants = [p for p in self.participants.values() if p.is_alive()]

        if not alive_participants:
            return ["All participants have fallen! Combat ends in a draw."]
        elif all(p.participant_id.startswith("player_") for p in alive_participants):
            return ["Victory! All enemies defeated."]
        elif all(p.participant_id.startswith("enemy_") for p in alive_participants):
            return ["Defeat! All players have fallen."]
        else:
            return ["Combat ends."]

    def log_message(self, message: str):
        self.combat_log.append(message)

    def get_combat_state(self) -> Dict:
        return {
            "active": self.combat_active,
            "turn": self.current_turn,
            "current_participant": (
                current_participant.name
                if (current_participant := self.get_current_participant())
                else None
            ),
            "participants": {
                pid: {
                    "name": p.name,
                    "health": f"{p.health_current}/{p.health_max}",
                    "state": p.state.value,
                    "effects": list(p.effects.active_effects.keys()),
                }
                for pid, p in self.participants.items()
            },
        }
