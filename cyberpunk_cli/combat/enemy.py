from abc import ABC, abstractmethod
from enum import Enum
from typing import Dict, List, Optional
from pydantic import BaseModel, Field
import random

from .combat_engine import CombatParticipant, CombatAction, ActionType
from .effects import EffectType


class EnemyType(Enum):
    SCAVENGER = "scavenger"
    GANG_MEMBER = "gang_member"
    CORPO_SECURITY = "corpo_security"
    CYBERPSYCHO = "cyberpsycho"
    NETRUNNER = "netrunner"


class AIBehavior(Enum):
    AGGRESSIVE = "aggressive"
    DEFENSIVE = "defensive"
    TACTICAL = "tactical"
    SUPPORT = "support"


class ThreatLevel(Enum):
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4


class EnemyAI(BaseModel, ABC):
    behavior_type: AIBehavior
    threat_assessment: Dict[str, ThreatLevel] = Field(default_factory=dict)
    preferred_range: int = Field(default=3)
    aggression_level: float = Field(default=0.7, ge=0.0, le=1.0)

    @abstractmethod
    def decide_action(
        self,
        self_participant: CombatParticipant,
        all_participants: Dict[str, CombatParticipant],
    ) -> CombatAction:
        pass

    def assess_threats(
        self, all_participants: Dict[str, CombatParticipant]
    ) -> Dict[str, ThreatLevel]:
        threats = {}

        for pid, participant in all_participants.items():
            if participant.is_alive() and pid.startswith("player_"):
                threat_level = ThreatLevel.LOW

                health_ratio = participant.health_current / participant.health_max
                if health_ratio > 0.8:
                    threat_level = ThreatLevel.HIGH
                elif health_ratio > 0.5:
                    threat_level = ThreatLevel.MEDIUM
                else:
                    threat_level = ThreatLevel.LOW

                if participant.effects.has_effect(EffectType.BUFF_DAMAGE):
                    threat_level = ThreatLevel(min(4, threat_level.value + 1))

                threats[pid] = threat_level

        self.threat_assessment = threats
        return threats

    def select_target(
        self, all_participants: Dict[str, CombatParticipant]
    ) -> Optional[str]:
        valid_targets = [
            pid
            for pid, p in all_participants.items()
            if p.is_alive() and pid.startswith("player_")
        ]

        if not valid_targets:
            return None

        threats = self.assess_threats(all_participants)

        if self.behavior_type == AIBehavior.AGGRESSIVE:
            highest_threat = max(threats.values()) if threats else ThreatLevel.LOW
            high_threat_targets = [
                pid for pid, threat in threats.items() if threat == highest_threat
            ]
            return random.choice(high_threat_targets)

        elif self.behavior_type == AIBehavior.DEFENSIVE:
            return min(
                threats.keys(), key=lambda pid: all_participants[pid].health_current
            )

        elif self.behavior_type == AIBehavior.TACTICAL:
            return min(
                threats.keys(), key=lambda pid: all_participants[pid].health_current
            )

        else:
            return random.choice(valid_targets)


class AggressiveAI(EnemyAI):
    behavior_type: AIBehavior = Field(default=AIBehavior.AGGRESSIVE, init=False)
    aggression_level: float = Field(default=0.9, ge=0.0, le=1.0)

    def decide_action(
        self,
        self_participant: CombatParticipant,
        all_participants: Dict[str, CombatParticipant],
    ) -> CombatAction:

        if self_participant.health_current < self_participant.health_max * 0.2:
            if random.random() < 0.3:
                return CombatAction(
                    action_type=ActionType.USE_ITEM,
                    target_id=self_participant.participant_id,
                    item_name="health_pack",
                )

        target_id = self.select_target(all_participants)
        if target_id:
            return CombatAction(
                action_type=ActionType.ATTACK,
                target_id=target_id,
                weapon_name=self_participant.equipped_weapon,
            )

        return CombatAction(
            action_type=ActionType.DEFEND, target_id=self_participant.participant_id
        )


class DefensiveAI(EnemyAI):
    behavior_type: AIBehavior = Field(default=AIBehavior.DEFENSIVE, init=False)
    aggression_level: float = Field(default=0.4, ge=0.0, le=1.0)

    def decide_action(
        self,
        self_participant: CombatParticipant,
        all_participants: Dict[str, CombatParticipant],
    ) -> CombatAction:

        if self_participant.health_current < self_participant.health_max * 0.5:
            if random.random() < 0.6:
                return CombatAction(
                    action_type=ActionType.DEFEND,
                    target_id=self_participant.participant_id,
                )
            elif random.random() < 0.3:
                return CombatAction(
                    action_type=ActionType.USE_ITEM,
                    target_id=self_participant.participant_id,
                    item_name="health_pack",
                )

        if random.random() < self.aggression_level:
            target_id = self.select_target(all_participants)
            if target_id:
                return CombatAction(
                    action_type=ActionType.ATTACK,
                    target_id=target_id,
                    weapon_name=self_participant.equipped_weapon,
                )

        return CombatAction(
            action_type=ActionType.DEFEND, target_id=self_participant.participant_id
        )


class TacticalAI(EnemyAI):
    behavior_type: AIBehavior = Field(default=AIBehavior.TACTICAL, init=False)
    aggression_level: float = Field(default=0.7, ge=0.0, le=1.0)

    def decide_action(
        self,
        self_participant: CombatParticipant,
        all_participants: Dict[str, CombatParticipant],
    ) -> CombatAction:

        self.assess_threats(all_participants)

        if self_participant.health_current < self_participant.health_max * 0.3:
            return CombatAction(
                action_type=ActionType.USE_ITEM,
                target_id=self_participant.participant_id,
                item_name="health_pack",
            )

        weakest_target = None
        lowest_health = float("inf")

        for pid, participant in all_participants.items():
            if participant.is_alive() and pid.startswith("player_"):
                if participant.health_current < lowest_health:
                    lowest_health = participant.health_current
                    weakest_target = pid

        if weakest_target and lowest_health < 30:
            return CombatAction(
                action_type=ActionType.ATTACK,
                target_id=weakest_target,
                weapon_name=self_participant.equipped_weapon,
            )

        target_id = self.select_target(all_participants)
        if target_id:
            return CombatAction(
                action_type=ActionType.ATTACK,
                target_id=target_id,
                weapon_name=self_participant.equipped_weapon,
            )

        return CombatAction(
            action_type=ActionType.DEFEND, target_id=self_participant.participant_id
        )


class SupportAI(EnemyAI):
    behavior_type: AIBehavior = Field(default=AIBehavior.SUPPORT, init=False)
    aggression_level: float = Field(default=0.3, ge=0.0, le=1.0)

    def decide_action(
        self,
        self_participant: CombatParticipant,
        all_participants: Dict[str, CombatParticipant],
    ) -> CombatAction:

        ally_needs_help = False
        for pid, participant in all_participants.items():
            if (
                participant.is_alive()
                and pid.startswith("enemy_")
                and participant.health_current < participant.health_max * 0.4
            ):
                ally_needs_help = True
                break

        if ally_needs_help and random.random() < 0.7:
            return CombatAction(
                action_type=ActionType.DEFEND, target_id=self_participant.participant_id
            )

        if random.random() < self.aggression_level:
            target_id = self.select_target(all_participants)
            if target_id:
                return CombatAction(
                    action_type=ActionType.ATTACK,
                    target_id=target_id,
                    weapon_name=self_participant.equipped_weapon,
                )

        return CombatAction(
            action_type=ActionType.DEFEND, target_id=self_participant.participant_id
        )


class EnemyBase(BaseModel):
    name: str
    enemy_type: EnemyType
    health_max: int
    base_attributes: Dict[str, int] = Field(default_factory=dict)
    equipped_weapons: List[str] = Field(default_factory=list)
    ai: EnemyAI
    level: int = Field(default=1, ge=1, le=50)

    def create_participant(self, participant_id: str) -> CombatParticipant:
        equipped_weapon = (
            self.equipped_weapons[0] if self.equipped_weapons else "power_pistol"
        )

        return CombatParticipant(
            participant_id=participant_id,
            name=self.name,
            health_current=self.health_max,
            health_max=self.health_max,
            equipped_weapon=equipped_weapon,
        )

    def get_ai_action(
        self,
        self_participant: CombatParticipant,
        all_participants: Dict[str, CombatParticipant],
    ) -> CombatAction:
        return self.ai.decide_action(self_participant, all_participants)


ENEMY_CATALOG: Dict[str, EnemyBase] = {
    "scavenger_grunt": EnemyBase(
        name="Scavenger Grunt",
        enemy_type=EnemyType.SCAVENGER,
        health_max=60,
        base_attributes={"body": 6, "reflexes": 5, "cool": 3},
        equipped_weapons=["power_pistol", "baseball_bat"],
        ai=AggressiveAI(),
        level=5,
    ),
    "gang_soldier": EnemyBase(
        name="Gang Soldier",
        enemy_type=EnemyType.GANG_MEMBER,
        health_max=80,
        base_attributes={"body": 7, "reflexes": 6, "cool": 4},
        equipped_weapons=["ajax", "katana"],
        ai=TacticalAI(),
        level=8,
    ),
    "corpo_guard": EnemyBase(
        name="Corporate Security",
        enemy_type=EnemyType.CORPO_SECURITY,
        health_max=100,
        base_attributes={"body": 8, "reflexes": 7, "cool": 6},
        equipped_weapons=["fenrir", "tech_sniper"],
        ai=DefensiveAI(),
        level=12,
    ),
    "netrunner_hacker": EnemyBase(
        name="Netrunner",
        enemy_type=EnemyType.NETRUNNER,
        health_max=70,
        base_attributes={"body": 5, "reflexes": 6, "intelligence": 9, "cool": 7},
        equipped_weapons=["skippy", "smart_link"],
        ai=SupportAI(),
        level=10,
    ),
    "cyberpsycho_berserker": EnemyBase(
        name="Cyberpsycho",
        enemy_type=EnemyType.CYBERPSYCHO,
        health_max=150,
        base_attributes={"body": 10, "reflexes": 9, "cool": 8},
        equipped_weapons=["mantis_blades", "annihilation_lmg"],
        ai=AggressiveAI(aggression_level=1.0),
        level=15,
    ),
}
