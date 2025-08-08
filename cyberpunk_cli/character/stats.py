from enum import Enum
from typing import Dict
from pydantic import BaseModel, Field


class AttributeType(Enum):
    BODY = "body"
    REFLEXES = "reflexes"
    TECHNICAL_ABILITY = "technical_ability"
    INTELLIGENCE = "intelligence"
    COOL = "cool"


class SkillType(Enum):
    ATHLETICS = "athletics"
    ANNIHILATION = "annihilation"
    STREET_BRAWLER = "street_brawler"

    ASSAULT = "assault"
    HANDGUNS = "handguns"
    BLADES = "blades"

    CRAFTING = "crafting"
    ENGINEERING = "engineering"

    BREACH_PROTOCOL = "breach_protocol"
    QUICKHACKING = "quickhacking"

    STEALTH = "stealth"
    COLD_BLOOD = "cold_blood"


class PerkType(Enum):
    PACK_MULE = "pack_mule"
    REGENERATION = "regeneration"
    INVINCIBLE = "invincible"

    RIFLE_DAMAGE = "rifle_damage"
    PISTOL_DAMAGE = "pistol_damage"
    BLADE_DAMAGE = "blade_damage"

    CRAFTING_BONUS = "crafting_bonus"
    UPGRADE_SLOTS = "upgrade_slots"

    BREACH_TIME = "breach_time"
    QUICKHACK_DAMAGE = "quickhack_damage"

    MOVEMENT_NOISE = "movement_noise"
    CRITICAL_DAMAGE = "critical_damage"


SKILL_TO_ATTRIBUTE: Dict[SkillType, AttributeType] = {
    SkillType.ATHLETICS: AttributeType.BODY,
    SkillType.ANNIHILATION: AttributeType.BODY,
    SkillType.STREET_BRAWLER: AttributeType.BODY,
    SkillType.ASSAULT: AttributeType.REFLEXES,
    SkillType.HANDGUNS: AttributeType.REFLEXES,
    SkillType.BLADES: AttributeType.REFLEXES,
    SkillType.CRAFTING: AttributeType.TECHNICAL_ABILITY,
    SkillType.ENGINEERING: AttributeType.TECHNICAL_ABILITY,
    SkillType.BREACH_PROTOCOL: AttributeType.INTELLIGENCE,
    SkillType.QUICKHACKING: AttributeType.INTELLIGENCE,
    SkillType.STEALTH: AttributeType.COOL,
    SkillType.COLD_BLOOD: AttributeType.COOL,
}


PERK_TO_SKILL: Dict[PerkType, SkillType] = {
    PerkType.PACK_MULE: SkillType.ATHLETICS,
    PerkType.REGENERATION: SkillType.ATHLETICS,
    PerkType.INVINCIBLE: SkillType.ANNIHILATION,
    PerkType.RIFLE_DAMAGE: SkillType.ASSAULT,
    PerkType.PISTOL_DAMAGE: SkillType.HANDGUNS,
    PerkType.BLADE_DAMAGE: SkillType.BLADES,
    PerkType.CRAFTING_BONUS: SkillType.CRAFTING,
    PerkType.UPGRADE_SLOTS: SkillType.ENGINEERING,
    PerkType.BREACH_TIME: SkillType.BREACH_PROTOCOL,
    PerkType.QUICKHACK_DAMAGE: SkillType.QUICKHACKING,
    PerkType.MOVEMENT_NOISE: SkillType.STEALTH,
    PerkType.CRITICAL_DAMAGE: SkillType.COLD_BLOOD,
}


class Attribute(BaseModel):
    type: AttributeType
    value: int = Field(default=3, ge=1, le=20)

    def increase(self, amount: int = 1) -> bool:
        if self.value + amount <= 20:
            self.value += amount
            return True
        return False


class Skill(BaseModel):
    type: SkillType
    level: int = Field(default=1, ge=1, le=20)
    experience: int = Field(default=0, ge=0)

    @property
    def attribute_type(self) -> AttributeType:
        return SKILL_TO_ATTRIBUTE[self.type]

    @property
    def experience_to_next_level(self) -> int:
        return self.level * 1000

    def add_experience(self, amount: int) -> bool:
        self.experience += amount
        leveled_up = False

        while self.experience >= self.experience_to_next_level and self.level < 20:
            self.experience -= self.experience_to_next_level
            self.level += 1
            leveled_up = True

        return leveled_up


class Perk(BaseModel):
    type: PerkType
    unlocked: bool = False

    @property
    def skill_type(self) -> SkillType:
        return PERK_TO_SKILL[self.type]

    @property
    def required_skill_level(self) -> int:
        return 5

    def can_unlock(self, skill_level: int) -> bool:
        return not self.unlocked and skill_level >= self.required_skill_level


class StatSystem(BaseModel):
    attributes: Dict[AttributeType, Attribute] = Field(default_factory=dict)
    skills: Dict[SkillType, Skill] = Field(default_factory=dict)
    perks: Dict[PerkType, Perk] = Field(default_factory=dict)
    attribute_points: int = Field(default=7, ge=0)
    perk_points: int = Field(default=0, ge=0)

    def __init__(self, **data):
        super().__init__(**data)
        self._initialize_attributes()
        self._initialize_skills()
        self._initialize_perks()

    def _initialize_attributes(self):
        for attr_type in AttributeType:
            if attr_type not in self.attributes:
                self.attributes[attr_type] = Attribute(type=attr_type)

    def _initialize_skills(self):
        for skill_type in SkillType:
            if skill_type not in self.skills:
                self.skills[skill_type] = Skill(type=skill_type)

    def _initialize_perks(self):
        for perk_type in PerkType:
            if perk_type not in self.perks:
                self.perks[perk_type] = Perk(type=perk_type)

    def increase_attribute(self, attr_type: AttributeType) -> bool:
        if self.attribute_points > 0:
            if self.attributes[attr_type].increase():
                self.attribute_points -= 1
                return True
        return False

    def unlock_perk(self, perk_type: PerkType) -> bool:
        if self.perk_points > 0:
            perk = self.perks[perk_type]
            skill = self.skills[perk.skill_type]

            if perk.can_unlock(skill.level):
                perk.unlocked = True
                self.perk_points -= 1
                return True
        return False

    def get_effective_skill_level(self, skill_type: SkillType) -> int:
        skill = self.skills[skill_type]
        attribute = self.attributes[skill.attribute_type]
        return min(skill.level + (attribute.value // 2), 20)
