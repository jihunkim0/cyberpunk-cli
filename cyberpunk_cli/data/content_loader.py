import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, Field


class ItemData(BaseModel):
    id: str
    name: str
    description: str
    category: str
    rarity: str = "common"
    value: int = 0
    weight: float = 0.0
    stackable: bool = False
    max_stack: int = 1
    properties: Dict[str, Any] = Field(default_factory=dict)


class WeaponData(ItemData):
    damage: int = 0
    damage_type: str = "physical"
    range_meters: float = 1.0
    accuracy: float = 1.0
    rate_of_fire: int = 1
    magazine_size: int = 1
    reload_time: float = 1.0
    attachments: List[str] = Field(default_factory=list)
    ammo_type: str = "standard"


class CyberwareData(ItemData):
    slot: str
    humanity_cost: int = 0
    power_consumption: int = 0
    compatibility: List[str] = Field(default_factory=list)
    effects: Dict[str, Any] = Field(default_factory=dict)
    prerequisites: Dict[str, Any] = Field(default_factory=dict)


class NPCData(BaseModel):
    id: str
    name: str
    description: str
    faction: str = "civilian"
    level: int = 1
    attributes: Dict[str, int] = Field(default_factory=dict)
    skills: Dict[str, int] = Field(default_factory=dict)
    equipment: List[str] = Field(default_factory=list)
    dialogue_tree: Optional[str] = None


class LocationData(BaseModel):
    id: str
    name: str
    description: str
    district: str
    connections: List[str] = Field(default_factory=list)
    npcs: List[str] = Field(default_factory=list)
    shops: List[str] = Field(default_factory=list)
    services: List[str] = Field(default_factory=list)
    security_level: int = 1


class QuestData(BaseModel):
    id: str
    title: str
    description: str
    type: str = "main"
    level_requirement: int = 1
    prerequisites: List[str] = Field(default_factory=list)
    rewards: Dict[str, Any] = Field(default_factory=dict)
    objectives: List[Dict[str, Any]] = Field(default_factory=list)


class ContentDatabase(BaseModel):
    items: Dict[str, ItemData] = Field(default_factory=dict)
    weapons: Dict[str, WeaponData] = Field(default_factory=dict)
    cyberware: Dict[str, CyberwareData] = Field(default_factory=dict)
    npcs: Dict[str, NPCData] = Field(default_factory=dict)
    locations: Dict[str, LocationData] = Field(default_factory=dict)
    quests: Dict[str, QuestData] = Field(default_factory=dict)


class ContentLoader:
    def __init__(self, content_directory: Optional[Path] = None):
        self.content_directory = (
            content_directory or Path(__file__).parent.parent / "assets" / "content"
        )
        self._database: Optional[ContentDatabase] = None

    @property
    def database(self) -> ContentDatabase:
        if self._database is None:
            self.load_all_content()
        return self._database  # type: ignore

    def load_all_content(self) -> ContentDatabase:
        self._database = ContentDatabase()

        self._load_items()
        self._load_weapons()
        self._load_cyberware()
        self._load_npcs()
        self._load_locations()
        self._load_quests()

        return self._database

    def _load_items(self) -> None:
        items_file = self.content_directory / "items.json"
        if items_file.exists():
            try:
                with items_file.open("r", encoding="utf-8") as f:
                    data = json.load(f)

                for item_data in data:
                    item = ItemData(**item_data)
                    assert self._database is not None
                    self._database.items[item.id] = item
            except Exception:
                pass

    def _load_weapons(self) -> None:
        weapons_file = self.content_directory / "weapons.json"
        if weapons_file.exists():
            try:
                with weapons_file.open("r", encoding="utf-8") as f:
                    data = json.load(f)

                for weapon_data in data:
                    weapon = WeaponData(**weapon_data)
                    assert self._database is not None
                    self._database.weapons[weapon.id] = weapon
            except Exception:
                pass

    def _load_cyberware(self) -> None:
        cyberware_file = self.content_directory / "cyberware.json"
        if cyberware_file.exists():
            try:
                with cyberware_file.open("r", encoding="utf-8") as f:
                    data = json.load(f)

                for cyberware_data in data:
                    cyberware = CyberwareData(**cyberware_data)
                    assert self._database is not None
                    self._database.cyberware[cyberware.id] = cyberware
            except Exception:
                pass

    def _load_npcs(self) -> None:
        npcs_file = self.content_directory / "npcs.json"
        if npcs_file.exists():
            try:
                with npcs_file.open("r", encoding="utf-8") as f:
                    data = json.load(f)

                for npc_data in data:
                    npc = NPCData(**npc_data)
                    assert self._database is not None
                    self._database.npcs[npc.id] = npc
            except Exception:
                pass

    def _load_locations(self) -> None:
        locations_file = self.content_directory / "locations.json"
        if locations_file.exists():
            try:
                with locations_file.open("r", encoding="utf-8") as f:
                    data = json.load(f)

                for location_data in data:
                    location = LocationData(**location_data)
                    assert self._database is not None
                    self._database.locations[location.id] = location
            except Exception:
                pass

    def _load_quests(self) -> None:
        quests_file = self.content_directory / "quests.json"
        if quests_file.exists():
            try:
                with quests_file.open("r", encoding="utf-8") as f:
                    data = json.load(f)

                for quest_data in data:
                    quest = QuestData(**quest_data)
                    assert self._database is not None
                    self._database.quests[quest.id] = quest
            except Exception:
                pass

    def get_item(self, item_id: str) -> Optional[ItemData]:
        return self.database.items.get(item_id)

    def get_weapon(self, weapon_id: str) -> Optional[WeaponData]:
        return self.database.weapons.get(weapon_id)

    def get_cyberware(self, cyberware_id: str) -> Optional[CyberwareData]:
        return self.database.cyberware.get(cyberware_id)

    def get_npc(self, npc_id: str) -> Optional[NPCData]:
        return self.database.npcs.get(npc_id)

    def get_location(self, location_id: str) -> Optional[LocationData]:
        return self.database.locations.get(location_id)

    def get_quest(self, quest_id: str) -> Optional[QuestData]:
        return self.database.quests.get(quest_id)

    def get_items_by_category(self, category: str) -> List[ItemData]:
        return [
            item for item in self.database.items.values() if item.category == category
        ]

    def get_weapons_by_type(self, damage_type: str) -> List[WeaponData]:
        return [
            weapon
            for weapon in self.database.weapons.values()
            if weapon.damage_type == damage_type
        ]

    def get_cyberware_by_slot(self, slot: str) -> List[CyberwareData]:
        return [
            cyberware
            for cyberware in self.database.cyberware.values()
            if cyberware.slot == slot
        ]

    def search_items(
        self, query: str
    ) -> List[Union[ItemData, WeaponData, CyberwareData]]:
        results = []
        query_lower = query.lower()

        for item in self.database.items.values():
            if (
                query_lower in item.name.lower()
                or query_lower in item.description.lower()
            ):
                results.append(item)

        for weapon in self.database.weapons.values():
            if (
                query_lower in weapon.name.lower()
                or query_lower in weapon.description.lower()
            ):
                results.append(weapon)

        for cyberware in self.database.cyberware.values():
            if (
                query_lower in cyberware.name.lower()
                or query_lower in cyberware.description.lower()
            ):
                results.append(cyberware)

        return results

    def reload_content(self) -> None:
        self._database = None
        self.load_all_content()
