from enum import Enum
from typing import Dict, List
from pydantic import BaseModel
from .stats import AttributeType, SkillType


class LifepathType(Enum):
    NOMAD = "nomad"
    STREET_KID = "street_kid"
    CORPO = "corpo"


class LifepathBonus(BaseModel):
    attribute_bonuses: Dict[AttributeType, int] = {}
    skill_bonuses: Dict[SkillType, int] = {}
    starting_money: int = 0
    special_contacts: List[str] = []
    background_knowledge: List[str] = []


class Lifepath(BaseModel):
    type: LifepathType
    name: str
    description: str
    bonuses: LifepathBonus

    @property
    def display_name(self) -> str:
        return self.name.replace("_", " ").title()


LIFEPATH_DATA = {
    LifepathType.NOMAD: Lifepath(
        type=LifepathType.NOMAD,
        name="Nomad",
        description="Raised in the Badlands outside Night City. Family-oriented, self-reliant, and distrustful of corps and city dwellers.",
        bonuses=LifepathBonus(
            attribute_bonuses={
                AttributeType.BODY: 2,
                AttributeType.TECHNICAL_ABILITY: 1,
            },
            skill_bonuses={
                SkillType.ATHLETICS: 2,
                SkillType.ENGINEERING: 3,
                SkillType.ASSAULT: 1,
            },
            starting_money=500,
            special_contacts=["Panam Palmer", "Saul Bright", "Mitch Anderson"],
            background_knowledge=[
                "Vehicle maintenance and repair",
                "Badlands survival skills",
                "Family clan politics",
                "Resource scavenging",
            ],
        ),
    ),
    LifepathType.STREET_KID: Lifepath(
        type=LifepathType.STREET_KID,
        name="Street Kid",
        description="Born and raised in Night City's streets. Knows the gangs, fixers, and how to survive in the urban jungle.",
        bonuses=LifepathBonus(
            attribute_bonuses={AttributeType.REFLEXES: 1, AttributeType.COOL: 2},
            skill_bonuses={
                SkillType.HANDGUNS: 2,
                SkillType.STEALTH: 2,
                SkillType.STREET_BRAWLER: 2,
            },
            starting_money=750,
            special_contacts=["Jackie Welles", "Mama Welles", "El Padre"],
            background_knowledge=[
                "Gang territories and politics",
                "Street vendors and black markets",
                "NCPD patrol patterns",
                "Urban survival tactics",
            ],
        ),
    ),
    LifepathType.CORPO: Lifepath(
        type=LifepathType.CORPO,
        name="Corpo",
        description="Former Arasaka corporate employee. Understands corporate politics but lost everything in the corpo wars.",
        bonuses=LifepathBonus(
            attribute_bonuses={AttributeType.INTELLIGENCE: 2, AttributeType.COOL: 1},
            skill_bonuses={
                SkillType.BREACH_PROTOCOL: 3,
                SkillType.QUICKHACKING: 2,
                SkillType.HANDGUNS: 1,
            },
            starting_money=1000,
            special_contacts=["Arthur Jenkins", "Susan Abernathy", "Hanako Arasaka"],
            background_knowledge=[
                "Corporate hierarchy and politics",
                "Advanced technology and cyberware",
                "Financial markets and economics",
                "Executive protection protocols",
            ],
        ),
    ),
}


class LifepathManager(BaseModel):
    selected_lifepath: LifepathType

    @property
    def lifepath(self) -> Lifepath:
        return LIFEPATH_DATA[self.selected_lifepath]

    def get_available_lifepaths(self) -> List[Lifepath]:
        return list(LIFEPATH_DATA.values())

    def get_lifepath_by_type(self, lifepath_type: LifepathType) -> Lifepath:
        return LIFEPATH_DATA[lifepath_type]

    def apply_lifepath_bonuses(self, stat_system) -> None:
        bonuses = self.lifepath.bonuses

        for attr_type, bonus in bonuses.attribute_bonuses.items():
            current_value = stat_system.attributes[attr_type].value
            stat_system.attributes[attr_type].value = min(current_value + bonus, 20)

        for skill_type, bonus in bonuses.skill_bonuses.items():
            skill = stat_system.skills[skill_type]
            skill.level = min(skill.level + bonus, 20)
            skill.experience = 0

    def get_dialogue_options(self, context: str) -> List[str]:
        options = []

        if self.selected_lifepath == LifepathType.NOMAD:
            options.extend(
                [
                    "[Nomad] I know how to survive in the Badlands.",
                    "[Nomad] Family comes first, always.",
                    "[Nomad] Corps can't be trusted.",
                ]
            )
        elif self.selected_lifepath == LifepathType.STREET_KID:
            options.extend(
                [
                    "[Street Kid] I know these streets like the back of my hand.",
                    "[Street Kid] Got connections in the gangs.",
                    "[Street Kid] Street rules apply here.",
                ]
            )
        elif self.selected_lifepath == LifepathType.CORPO:
            options.extend(
                [
                    "[Corpo] I understand corporate structure.",
                    "[Corpo] This is standard corporate procedure.",
                    "[Corpo] I have insider knowledge.",
                ]
            )

        return options
