from abc import ABC, abstractmethod
from enum import Enum
from typing import Dict, List, TYPE_CHECKING
from pydantic import BaseModel, Field

from ..character.stats import SkillType, AttributeType
from .effects import (
    DamageType,
    StatusEffect,
    BleedEffect,
    BurnEffect,
    HackEffect,
    StunEffect,
)

if TYPE_CHECKING:
    from ..character.character import Character


class WeaponType(Enum):
    MELEE = "melee"
    HANDGUN = "handgun"
    ASSAULT = "assault"
    SMART = "smart"
    TECH = "tech"
    POWER = "power"


class WeaponBase(BaseModel, ABC):
    name: str
    weapon_type: WeaponType
    base_damage: int = Field(ge=1)
    damage_type: DamageType
    required_skill: SkillType
    required_attribute: AttributeType
    critical_multiplier: float = Field(default=1.5, ge=1.0)
    range_modifier: int = Field(default=0)
    special_effects: List[str] = Field(default_factory=list)

    @abstractmethod
    def calculate_damage(self, attacker: "Character") -> int:
        pass

    @abstractmethod
    def get_critical_chance(self, attacker: "Character") -> float:
        pass

    def get_status_effects(self) -> List[StatusEffect]:
        effects = []
        for effect_name in self.special_effects:
            if effect_name == "bleed":
                effects.append(BleedEffect(intensity=2))
            elif effect_name == "burn":
                effects.append(BurnEffect(intensity=2))
            elif effect_name == "hack":
                effects.append(HackEffect(intensity=3))
            elif effect_name == "stun":
                effects.append(StunEffect())
        return effects


class MeleeWeapon(WeaponBase):
    weapon_type: WeaponType = Field(default=WeaponType.MELEE, init=False)
    damage_type: DamageType = Field(default=DamageType.PHYSICAL, init=False)
    required_attribute: AttributeType = Field(default=AttributeType.BODY, init=False)

    def calculate_damage(self, attacker: "Character") -> int:
        body_bonus = attacker.get_effective_attribute(AttributeType.BODY)
        skill_bonus = attacker.get_effective_skill_level(self.required_skill)
        cyberware_bonus = attacker.cyberware.get_total_damage_modifier()

        total_damage = (
            self.base_damage + (body_bonus * 2) + skill_bonus + cyberware_bonus
        )
        return max(1, total_damage)

    def get_critical_chance(self, attacker: "Character") -> float:
        cool = attacker.get_effective_attribute(AttributeType.COOL)
        base_chance = cool * 0.02
        return min(0.5, base_chance)


class RangedWeapon(WeaponBase):
    required_attribute: AttributeType = Field(
        default=AttributeType.REFLEXES, init=False
    )

    def calculate_damage(self, attacker: "Character") -> int:
        reflexes_bonus = attacker.get_effective_attribute(AttributeType.REFLEXES)
        skill_bonus = attacker.get_effective_skill_level(self.required_skill)
        cyberware_bonus = attacker.cyberware.get_total_damage_modifier()

        total_damage = self.base_damage + reflexes_bonus + skill_bonus + cyberware_bonus
        return max(1, total_damage)

    def get_critical_chance(self, attacker: "Character") -> float:
        cool = attacker.get_effective_attribute(AttributeType.COOL)
        reflexes = attacker.get_effective_attribute(AttributeType.REFLEXES)
        base_chance = (cool + reflexes) * 0.01
        return min(0.4, base_chance)


class HandgunWeapon(RangedWeapon):
    weapon_type: WeaponType = Field(default=WeaponType.HANDGUN, init=False)
    required_skill: SkillType = Field(default=SkillType.HANDGUNS, init=False)
    damage_type: DamageType = Field(default=DamageType.PHYSICAL, init=False)


class AssaultWeapon(RangedWeapon):
    weapon_type: WeaponType = Field(default=WeaponType.ASSAULT, init=False)
    required_skill: SkillType = Field(default=SkillType.ASSAULT, init=False)
    damage_type: DamageType = Field(default=DamageType.PHYSICAL, init=False)


class SmartWeapon(RangedWeapon):
    weapon_type: WeaponType = Field(default=WeaponType.SMART, init=False)
    required_attribute: AttributeType = Field(
        default=AttributeType.TECHNICAL_ABILITY, init=False
    )
    damage_type: DamageType = Field(default=DamageType.ELECTRICAL, init=False)

    def calculate_damage(self, attacker: "Character") -> int:
        tech_bonus = attacker.get_effective_attribute(AttributeType.TECHNICAL_ABILITY)
        skill_bonus = attacker.get_effective_skill_level(self.required_skill)
        cyberware_bonus = attacker.cyberware.get_total_damage_modifier()

        total_damage = (
            self.base_damage + tech_bonus + (skill_bonus * 1.2) + cyberware_bonus
        )
        return max(1, int(total_damage))

    def get_critical_chance(self, attacker: "Character") -> float:
        cool = attacker.get_effective_attribute(AttributeType.COOL)
        tech = attacker.get_effective_attribute(AttributeType.TECHNICAL_ABILITY)
        base_chance = (cool + tech) * 0.015
        return min(0.6, base_chance)


class TechWeapon(RangedWeapon):
    weapon_type: WeaponType = Field(default=WeaponType.TECH, init=False)
    required_attribute: AttributeType = Field(
        default=AttributeType.TECHNICAL_ABILITY, init=False
    )
    damage_type: DamageType = Field(default=DamageType.THERMAL, init=False)

    def calculate_damage(self, attacker: "Character") -> int:
        tech_bonus = attacker.get_effective_attribute(AttributeType.TECHNICAL_ABILITY)
        skill_bonus = attacker.get_effective_skill_level(self.required_skill)
        cyberware_bonus = attacker.cyberware.get_total_damage_modifier()

        total_damage = (
            self.base_damage + (tech_bonus * 1.5) + skill_bonus + cyberware_bonus
        )
        return max(1, int(total_damage))


class PowerWeapon(RangedWeapon):
    weapon_type: WeaponType = Field(default=WeaponType.POWER, init=False)
    required_attribute: AttributeType = Field(default=AttributeType.BODY, init=False)
    damage_type: DamageType = Field(default=DamageType.PHYSICAL, init=False)

    def calculate_damage(self, attacker: "Character") -> int:
        body_bonus = attacker.get_effective_attribute(AttributeType.BODY)
        reflexes_bonus = attacker.get_effective_attribute(AttributeType.REFLEXES)
        skill_bonus = attacker.get_effective_skill_level(self.required_skill)
        cyberware_bonus = attacker.cyberware.get_total_damage_modifier()

        total_damage = (
            self.base_damage
            + body_bonus
            + reflexes_bonus
            + skill_bonus
            + cyberware_bonus
        )
        return max(1, total_damage)


WEAPON_CATALOG: Dict[str, WeaponBase] = {
    "katana": MeleeWeapon(
        name="Katana",
        base_damage=25,
        required_skill=SkillType.BLADES,
        critical_multiplier=2.0,
        special_effects=["bleed"],
    ),
    "mantis_blades": MeleeWeapon(
        name="Mantis Blades",
        base_damage=30,
        required_skill=SkillType.BLADES,
        critical_multiplier=2.5,
        special_effects=["bleed"],
    ),
    "baseball_bat": MeleeWeapon(
        name="Baseball Bat",
        base_damage=18,
        required_skill=SkillType.STREET_BRAWLER,
        critical_multiplier=1.8,
        special_effects=["stun"],
    ),
    "liberty": HandgunWeapon(
        name="Liberty", base_damage=22, critical_multiplier=2.2, special_effects=[]
    ),
    "skippy": HandgunWeapon(
        name="Skippy", base_damage=20, critical_multiplier=1.8, special_effects=["hack"]
    ),
    "dying_night": HandgunWeapon(
        name="Dying Night", base_damage=24, critical_multiplier=2.0, special_effects=[]
    ),
    "fenrir": AssaultWeapon(
        name="Fenrir",
        base_damage=35,
        required_skill=SkillType.ASSAULT,
        critical_multiplier=1.6,
        special_effects=["burn"],
    ),
    "ajax": AssaultWeapon(
        name="Ajax",
        base_damage=32,
        required_skill=SkillType.ASSAULT,
        critical_multiplier=1.8,
        special_effects=[],
    ),
    "divided_we_stand": SmartWeapon(
        name="Divided We Stand",
        base_damage=28,
        required_skill=SkillType.ASSAULT,
        critical_multiplier=1.9,
        special_effects=["hack"],
    ),
    "smart_link": SmartWeapon(
        name="Smart Link AR",
        base_damage=26,
        required_skill=SkillType.ASSAULT,
        critical_multiplier=1.7,
        special_effects=["hack"],
    ),
    "tech_sniper": TechWeapon(
        name="Tech Sniper Rifle",
        base_damage=55,
        required_skill=SkillType.ASSAULT,
        critical_multiplier=2.5,
        special_effects=["burn"],
    ),
    "charge_rifle": TechWeapon(
        name="Charge Rifle",
        base_damage=45,
        required_skill=SkillType.ASSAULT,
        critical_multiplier=2.0,
        special_effects=["burn"],
    ),
    "power_pistol": PowerWeapon(
        name="Power Pistol",
        base_damage=20,
        required_skill=SkillType.HANDGUNS,
        critical_multiplier=1.9,
        special_effects=[],
    ),
    "power_shotgun": PowerWeapon(
        name="Power Shotgun",
        base_damage=40,
        required_skill=SkillType.ASSAULT,
        critical_multiplier=1.7,
        special_effects=[],
    ),
    "annihilation_lmg": PowerWeapon(
        name="Annihilation LMG",
        base_damage=50,
        required_skill=SkillType.ANNIHILATION,
        critical_multiplier=1.5,
        special_effects=[],
    ),
}
