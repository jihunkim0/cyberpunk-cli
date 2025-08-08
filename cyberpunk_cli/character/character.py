from typing import Dict, List, Optional, Union
from pydantic import BaseModel, Field
from .stats import StatSystem, AttributeType, SkillType, PerkType
from .lifepath import LifepathManager, LifepathType
from .cyberware import CyberwareManager, Cyberware, CYBERWARE_CATALOG


class CharacterLevel(BaseModel):
    level: int = Field(default=1, ge=1, le=50)
    experience: int = Field(default=0, ge=0)
    street_cred: int = Field(default=0, ge=0)

    @property
    def experience_to_next_level(self) -> int:
        return self.level * 1500

    @property
    def street_cred_level(self) -> int:
        return min(self.street_cred // 500, 50)

    def add_experience(self, amount: int) -> bool:
        self.experience += amount
        leveled_up = False

        while self.experience >= self.experience_to_next_level and self.level < 50:
            self.experience -= self.experience_to_next_level
            self.level += 1
            leveled_up = True

        return leveled_up

    def add_street_cred(self, amount: int):
        self.street_cred += amount


class CharacterResources(BaseModel):
    health_current: int = Field(default=100, ge=0)
    health_max: int = Field(default=100, gt=0)
    stamina_current: int = Field(default=100, ge=0)
    stamina_max: int = Field(default=100, gt=0)
    money: int = Field(default=1000, ge=0)

    @property
    def health_percentage(self) -> float:
        return (self.health_current / self.health_max) * 100

    @property
    def stamina_percentage(self) -> float:
        return (self.stamina_current / self.stamina_max) * 100

    def heal(self, amount: int):
        self.health_current = min(self.health_current + amount, self.health_max)

    def take_damage(self, amount: int):
        self.health_current = max(self.health_current - amount, 0)

    def restore_stamina(self, amount: int):
        self.stamina_current = min(self.stamina_current + amount, self.stamina_max)

    def use_stamina(self, amount: int) -> bool:
        if self.stamina_current >= amount:
            self.stamina_current -= amount
            return True
        return False

    def spend_money(self, amount: int) -> bool:
        if self.money >= amount:
            self.money -= amount
            return True
        return False

    def add_money(self, amount: int):
        self.money += amount


class Character(BaseModel):
    name: str
    level: CharacterLevel = Field(default_factory=CharacterLevel)
    stats: StatSystem = Field(default_factory=StatSystem)
    lifepath: LifepathManager
    cyberware: CyberwareManager = Field(default_factory=CyberwareManager)
    resources: CharacterResources = Field(default_factory=CharacterResources)

    def __init__(self, name: str, lifepath_type: LifepathType, **data):
        data["name"] = name
        data["lifepath"] = LifepathManager(selected_lifepath=lifepath_type)
        super().__init__(**data)
        self._apply_lifepath_bonuses()
        self._update_derived_stats()

    def _apply_lifepath_bonuses(self):
        self.lifepath.apply_lifepath_bonuses(self.stats)
        self.resources.money = self.lifepath.lifepath.bonuses.starting_money

    def _update_derived_stats(self):
        body_value = self.get_effective_attribute(AttributeType.BODY)

        base_health = 100 + (body_value * 10)
        base_stamina = 100 + (body_value * 5)

        cyberware_health = self.cyberware.get_total_health_modifier()
        cyberware_stamina = self.cyberware.get_total_stamina_modifier()

        self.resources.health_max = base_health + cyberware_health
        self.resources.stamina_max = base_stamina + cyberware_stamina

        if self.resources.health_current > self.resources.health_max:
            self.resources.health_current = self.resources.health_max
        if self.resources.stamina_current > self.resources.stamina_max:
            self.resources.stamina_current = self.resources.stamina_max

    def get_effective_attribute(self, attr_type: AttributeType) -> int:
        base_value = self.stats.attributes[attr_type].value
        cyberware_modifier = self.cyberware.get_total_attribute_modifiers().get(
            attr_type, 0
        )
        return min(base_value + cyberware_modifier, 20)

    def get_effective_skill_level(self, skill_type: SkillType) -> int:
        base_level = self.stats.get_effective_skill_level(skill_type)
        cyberware_modifier = self.cyberware.get_total_skill_modifiers().get(
            skill_type, 0
        )
        return min(base_level + cyberware_modifier, 20)

    def level_up(
        self, experience_gained: int
    ) -> Dict[str, Union[bool, List[SkillType]]]:
        skills_leveled: List[SkillType] = []
        character_leveled = False

        if self.level.add_experience(experience_gained):
            character_leveled = True
            self.stats.attribute_points += 1
            self.stats.perk_points += 1

        for skill in self.stats.skills.values():
            if skill.add_experience(experience_gained // 10):
                skills_leveled.append(skill.type)

        self._update_derived_stats()
        return {
            "character_leveled": character_leveled,
            "skills_leveled": skills_leveled,
        }

    def increase_attribute(self, attr_type: AttributeType) -> bool:
        success = self.stats.increase_attribute(attr_type)
        if success:
            self._update_derived_stats()
        return success

    def unlock_perk(self, perk_type: PerkType) -> bool:
        return self.stats.unlock_perk(perk_type)

    def install_cyberware(self, cyberware_name: str) -> bool:
        if cyberware_name not in CYBERWARE_CATALOG:
            return False

        cyberware = CYBERWARE_CATALOG[cyberware_name]

        if not self.resources.spend_money(cyberware.price):
            return False

        if self.cyberware.install_cyberware(cyberware, self.stats.attributes):
            self._update_derived_stats()
            return True
        else:
            self.resources.add_money(cyberware.price)
            return False

    def remove_cyberware(self, slot) -> Optional[Cyberware]:
        cyberware = self.cyberware.remove_cyberware(slot)
        if cyberware:
            self._update_derived_stats()
        return cyberware

    def get_character_summary(self) -> Dict:
        return {
            "name": self.name,
            "level": self.level.level,
            "street_cred_level": self.level.street_cred_level,
            "lifepath": self.lifepath.lifepath.display_name,
            "health": f"{self.resources.health_current}/{self.resources.health_max}",
            "stamina": f"{self.resources.stamina_current}/{self.resources.stamina_max}",
            "money": self.resources.money,
            "attributes": {
                attr_type.value: self.get_effective_attribute(attr_type)
                for attr_type in AttributeType
            },
            "skill_highlights": {
                skill_type.value: self.get_effective_skill_level(skill_type)
                for skill_type in SkillType
                if self.get_effective_skill_level(skill_type) > 3
            },
            "cyberware_count": len(
                [cw for cw in self.cyberware.installed_cyberware.values() if cw]
            ),
            "cybercapacity_used": f"{self.cyberware.cybercapacity_current}/{self.cyberware.cybercapacity_max}",
            "special_abilities": self.cyberware.get_all_special_abilities(),
        }

    def can_perform_action(
        self,
        required_attribute: AttributeType,
        required_value: int,
        required_skill: Optional[SkillType] = None,
        required_skill_level: int = 0,
    ) -> bool:

        if self.get_effective_attribute(required_attribute) < required_value:
            return False

        if (
            required_skill
            and self.get_effective_skill_level(required_skill) < required_skill_level
        ):
            return False

        return True

    def get_dialogue_options(self, context: str = "") -> List[str]:
        options = self.lifepath.get_dialogue_options(context)

        abilities = self.cyberware.get_all_special_abilities()
        if "Enhanced Reflexes" in abilities:
            options.append("[Enhanced Reflexes] React with superhuman speed")
        if "Active Camouflage" in abilities:
            options.append("[Optical Camo] Disappear from sight")
        if "Remote Hacking" in abilities:
            options.append("[Cyberdeck] Hack the system remotely")

        return options
