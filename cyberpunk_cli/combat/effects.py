from abc import ABC, abstractmethod
from enum import Enum
from typing import Dict, List, Optional, TYPE_CHECKING
from pydantic import BaseModel, Field

if TYPE_CHECKING:
    from .combat_engine import CombatParticipant


class EffectType(Enum):
    BLEED = "bleed"
    BURN = "burn"
    STUN = "stun"
    HACK = "hack"
    POISON = "poison"
    EMP = "emp"
    BUFF_DAMAGE = "buff_damage"
    BUFF_ARMOR = "buff_armor"
    DEBUFF_ACCURACY = "debuff_accuracy"


class DamageType(Enum):
    PHYSICAL = "physical"
    CHEMICAL = "chemical"
    ELECTRICAL = "electrical"
    THERMAL = "thermal"


class StatusEffect(BaseModel, ABC):
    effect_type: EffectType
    duration: int = Field(default=3, ge=0)
    intensity: int = Field(default=1, ge=1)
    stacks: int = Field(default=1, ge=1, le=5)

    @abstractmethod
    def apply_effect(self, target: "CombatParticipant") -> str:
        pass

    @abstractmethod
    def remove_effect(self, target: "CombatParticipant") -> str:
        pass

    def tick_duration(self) -> bool:
        self.duration -= 1
        return self.duration <= 0


class BleedEffect(StatusEffect):
    effect_type: EffectType = Field(default=EffectType.BLEED, init=False)

    def apply_effect(self, target: "CombatParticipant") -> str:
        damage = self.intensity * self.stacks * 2
        target.take_damage(damage, DamageType.PHYSICAL)
        return f"Bleeding causes {damage} damage"

    def remove_effect(self, target: "CombatParticipant") -> str:
        return "Bleeding stops"


class BurnEffect(StatusEffect):
    effect_type: EffectType = Field(default=EffectType.BURN, init=False)

    def apply_effect(self, target: "CombatParticipant") -> str:
        damage = self.intensity * self.stacks * 3
        target.take_damage(damage, DamageType.THERMAL)
        return f"Burn causes {damage} thermal damage"

    def remove_effect(self, target: "CombatParticipant") -> str:
        return "Burn extinguished"


class StunEffect(StatusEffect):
    effect_type: EffectType = Field(default=EffectType.STUN, init=False)
    duration: int = Field(default=2, ge=0)

    def apply_effect(self, target: "CombatParticipant") -> str:
        target.stunned = True
        return f"Target is stunned for {self.duration} turns"

    def remove_effect(self, target: "CombatParticipant") -> str:
        target.stunned = False
        return "Stun wears off"


class HackEffect(StatusEffect):
    effect_type: EffectType = Field(default=EffectType.HACK, init=False)

    def apply_effect(self, target: "CombatParticipant") -> str:
        damage = self.intensity * self.stacks * 4
        target.take_damage(damage, DamageType.ELECTRICAL)
        return f"Hack causes {damage} electrical damage"

    def remove_effect(self, target: "CombatParticipant") -> str:
        return "System restored"


class PoisonEffect(StatusEffect):
    effect_type: EffectType = Field(default=EffectType.POISON, init=False)

    def apply_effect(self, target: "CombatParticipant") -> str:
        damage = self.intensity * self.stacks
        target.take_damage(damage, DamageType.CHEMICAL)
        return f"Poison causes {damage} chemical damage"

    def remove_effect(self, target: "CombatParticipant") -> str:
        return "Poison neutralized"


class EffectManager(BaseModel):
    active_effects: Dict[EffectType, StatusEffect] = Field(default_factory=dict)

    def apply_effect(self, effect: StatusEffect, target: "CombatParticipant") -> str:
        if effect.effect_type in self.active_effects:
            existing = self.active_effects[effect.effect_type]
            if existing.stacks < 5:
                existing.stacks += 1
                existing.duration = max(existing.duration, effect.duration)
                return f"{effect.effect_type.value} stacks to {existing.stacks}"
            else:
                existing.duration = max(existing.duration, effect.duration)
                return f"{effect.effect_type.value} duration refreshed"
        else:
            self.active_effects[effect.effect_type] = effect
            return effect.apply_effect(target)

    def process_effects(self, target: "CombatParticipant") -> List[str]:
        messages = []
        expired_effects = []

        for effect_type, effect in self.active_effects.items():
            if effect.duration > 0:
                messages.append(effect.apply_effect(target))
                if effect.tick_duration():
                    expired_effects.append(effect_type)

        for effect_type in expired_effects:
            effect = self.active_effects.pop(effect_type)
            messages.append(effect.remove_effect(target))

        return messages

    def has_effect(self, effect_type: EffectType) -> bool:
        return effect_type in self.active_effects

    def remove_effect(
        self, effect_type: EffectType, target: "CombatParticipant"
    ) -> Optional[str]:
        if effect_type in self.active_effects:
            effect = self.active_effects.pop(effect_type)
            return effect.remove_effect(target)
        return None
