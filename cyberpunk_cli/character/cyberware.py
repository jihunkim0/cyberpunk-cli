from enum import Enum
from typing import Dict, List, Optional, TYPE_CHECKING
from pydantic import BaseModel, Field
from .stats import AttributeType, SkillType

if TYPE_CHECKING:
    from .stats import Attribute


class CyberwareSlot(Enum):
    FRONTAL_CORTEX = "frontal_cortex"
    OCULAR_SYSTEM = "ocular_system"
    CIRCULATORY_SYSTEM = "circulatory_system"
    IMMUNE_SYSTEM = "immune_system"
    NERVOUS_SYSTEM = "nervous_system"
    INTEGUMENTARY_SYSTEM = "integumentary_system"
    OPERATING_SYSTEM = "operating_system"
    SKELETON = "skeleton"
    HANDS = "hands"
    ARMS = "arms"
    LEGS = "legs"


class CyberwareRarity(Enum):
    COMMON = "common"
    UNCOMMON = "uncommon"
    RARE = "rare"
    EPIC = "epic"
    LEGENDARY = "legendary"


class CyberwareEffect(BaseModel):
    attribute_modifiers: Dict[AttributeType, int] = Field(default_factory=dict)
    skill_modifiers: Dict[SkillType, int] = Field(default_factory=dict)
    health_modifier: int = 0
    stamina_modifier: int = 0
    memory_modifier: int = 0
    cybercapacity_cost: int = 0
    special_abilities: List[str] = Field(default_factory=list)


class Cyberware(BaseModel):
    name: str
    description: str
    slot: CyberwareSlot
    rarity: CyberwareRarity
    price: int
    effects: CyberwareEffect
    requirements: Dict[AttributeType, int] = Field(default_factory=dict)

    def can_install(self, attributes: Dict[AttributeType, "Attribute"]) -> bool:
        for attr_type, required_value in self.requirements.items():
            if attributes[attr_type].value < required_value:
                return False
        return True


CYBERWARE_CATALOG = {
    "kerenzikov": Cyberware(
        name="Kerenzikov",
        description="Boosts reflexes and allows time dilation during combat",
        slot=CyberwareSlot.NERVOUS_SYSTEM,
        rarity=CyberwareRarity.EPIC,
        price=15000,
        effects=CyberwareEffect(
            attribute_modifiers={AttributeType.REFLEXES: 2},
            cybercapacity_cost=12,
            special_abilities=["Time Dilation", "Enhanced Reflexes"],
        ),
        requirements={AttributeType.REFLEXES: 12},
    ),
    "sandevistan": Cyberware(
        name="Sandevistan",
        description="Military-grade reflex enhancement for extreme time dilation",
        slot=CyberwareSlot.OPERATING_SYSTEM,
        rarity=CyberwareRarity.LEGENDARY,
        price=25000,
        effects=CyberwareEffect(
            attribute_modifiers={AttributeType.REFLEXES: 3, AttributeType.COOL: 1},
            cybercapacity_cost=16,
            special_abilities=["Extreme Time Dilation", "Combat Reflexes"],
        ),
        requirements={AttributeType.REFLEXES: 15, AttributeType.COOL: 12},
    ),
    "cyberdeck": Cyberware(
        name="Cyberdeck",
        description="Advanced netrunning interface for hacking",
        slot=CyberwareSlot.OPERATING_SYSTEM,
        rarity=CyberwareRarity.RARE,
        price=12000,
        effects=CyberwareEffect(
            attribute_modifiers={AttributeType.INTELLIGENCE: 2},
            memory_modifier=4,
            cybercapacity_cost=8,
            special_abilities=["Remote Hacking", "ICE Breaking"],
        ),
        requirements={AttributeType.INTELLIGENCE: 10},
    ),
    "mantis_blades": Cyberware(
        name="Mantis Blades",
        description="Retractable blade weapons integrated into forearms",
        slot=CyberwareSlot.ARMS,
        rarity=CyberwareRarity.EPIC,
        price=18000,
        effects=CyberwareEffect(
            skill_modifiers={SkillType.BLADES: 3},
            cybercapacity_cost=14,
            special_abilities=["Blade Leap", "Dismemberment"],
        ),
        requirements={AttributeType.REFLEXES: 11, AttributeType.BODY: 8},
    ),
    "gorilla_arms": Cyberware(
        name="Gorilla Arms",
        description="Cybernetic arms that greatly increase physical strength",
        slot=CyberwareSlot.ARMS,
        rarity=CyberwareRarity.RARE,
        price=16000,
        effects=CyberwareEffect(
            attribute_modifiers={AttributeType.BODY: 3},
            skill_modifiers={SkillType.STREET_BRAWLER: 2},
            cybercapacity_cost=12,
            special_abilities=["Enhanced Strength", "Force Opening"],
        ),
        requirements={AttributeType.BODY: 11},
    ),
    "optical_camo": Cyberware(
        name="Optical Camo",
        description="Advanced camouflage system for stealth operations",
        slot=CyberwareSlot.INTEGUMENTARY_SYSTEM,
        rarity=CyberwareRarity.LEGENDARY,
        price=22000,
        effects=CyberwareEffect(
            skill_modifiers={SkillType.STEALTH: 4},
            cybercapacity_cost=18,
            special_abilities=["Active Camouflage", "Heat Suppression"],
        ),
        requirements={AttributeType.COOL: 14, AttributeType.TECHNICAL_ABILITY: 12},
    ),
    "biomonitor": Cyberware(
        name="Biomonitor",
        description="Monitors and regulates vital functions",
        slot=CyberwareSlot.CIRCULATORY_SYSTEM,
        rarity=CyberwareRarity.UNCOMMON,
        price=8000,
        effects=CyberwareEffect(
            health_modifier=50,
            stamina_modifier=25,
            cybercapacity_cost=6,
            special_abilities=["Health Regeneration", "Status Monitoring"],
        ),
        requirements={AttributeType.BODY: 6},
    ),
    "kiroshi_optics": Cyberware(
        name="Kiroshi Optics",
        description="Enhanced cybernetic eyes with multiple vision modes",
        slot=CyberwareSlot.OCULAR_SYSTEM,
        rarity=CyberwareRarity.RARE,
        price=14000,
        effects=CyberwareEffect(
            skill_modifiers={SkillType.BREACH_PROTOCOL: 2},
            cybercapacity_cost=10,
            special_abilities=["Thermal Vision", "Night Vision", "Target Analysis"],
        ),
        requirements={AttributeType.INTELLIGENCE: 8},
    ),
}


class CyberwareManager(BaseModel):
    installed_cyberware: Dict[CyberwareSlot, Optional[Cyberware]] = Field(
        default_factory=dict
    )
    cybercapacity_current: int = Field(default=0, ge=0)
    cybercapacity_max: int = Field(default=100, gt=0)

    def __init__(self, **data):
        super().__init__(**data)
        for slot in CyberwareSlot:
            if slot not in self.installed_cyberware:
                self.installed_cyberware[slot] = None

    @property
    def available_capacity(self) -> int:
        return self.cybercapacity_max - self.cybercapacity_current

    def can_install(
        self, cyberware: Cyberware, attributes: Dict[AttributeType, "Attribute"]
    ) -> bool:
        if self.installed_cyberware[cyberware.slot] is not None:
            return False

        if cyberware.effects.cybercapacity_cost > self.available_capacity:
            return False

        return cyberware.can_install(attributes)

    def install_cyberware(
        self, cyberware: Cyberware, attributes: Dict[AttributeType, "Attribute"]
    ) -> bool:
        if not self.can_install(cyberware, attributes):
            return False

        old_cyberware = self.installed_cyberware[cyberware.slot]
        if old_cyberware:
            self.cybercapacity_current -= old_cyberware.effects.cybercapacity_cost

        self.installed_cyberware[cyberware.slot] = cyberware
        self.cybercapacity_current += cyberware.effects.cybercapacity_cost

        return True

    def remove_cyberware(self, slot: CyberwareSlot) -> Optional[Cyberware]:
        cyberware = self.installed_cyberware[slot]
        if cyberware:
            self.installed_cyberware[slot] = None
            self.cybercapacity_current -= cyberware.effects.cybercapacity_cost
        return cyberware

    def get_total_attribute_modifiers(self) -> Dict[AttributeType, int]:
        modifiers = {}
        for attr_type in AttributeType:
            modifiers[attr_type] = 0

        for cyberware in self.installed_cyberware.values():
            if cyberware:
                for (
                    attr_type,
                    modifier,
                ) in cyberware.effects.attribute_modifiers.items():
                    modifiers[attr_type] += modifier

        return modifiers

    def get_total_skill_modifiers(self) -> Dict[SkillType, int]:
        modifiers = {}
        for skill_type in SkillType:
            modifiers[skill_type] = 0

        for cyberware in self.installed_cyberware.values():
            if cyberware:
                for skill_type, modifier in cyberware.effects.skill_modifiers.items():
                    modifiers[skill_type] += modifier

        return modifiers

    def get_all_special_abilities(self) -> List[str]:
        abilities = []
        for cyberware in self.installed_cyberware.values():
            if cyberware:
                abilities.extend(cyberware.effects.special_abilities)
        return abilities

    def get_total_health_modifier(self) -> int:
        total = 0
        for cyberware in self.installed_cyberware.values():
            if cyberware:
                total += cyberware.effects.health_modifier
        return total

    def get_total_stamina_modifier(self) -> int:
        total = 0
        for cyberware in self.installed_cyberware.values():
            if cyberware:
                total += cyberware.effects.stamina_modifier
        return total

    def get_total_damage_modifier(self) -> int:
        total = 0
        for cyberware in self.installed_cyberware.values():
            if cyberware and "Enhanced Damage" in cyberware.effects.special_abilities:
                total += 5
        return total

    def get_available_cyberware(self) -> Dict[str, Cyberware]:
        return CYBERWARE_CATALOG
