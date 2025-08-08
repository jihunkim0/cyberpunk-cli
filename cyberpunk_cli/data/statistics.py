import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class CombatStats(BaseModel):
    enemies_defeated: int = 0
    damage_dealt: float = 0.0
    damage_taken: float = 0.0
    critical_hits: int = 0
    kills_by_weapon_type: Dict[str, int] = Field(default_factory=dict)
    favorite_weapon: Optional[str] = None
    combat_encounters: int = 0
    deaths: int = 0


class ExplorationStats(BaseModel):
    locations_visited: int = 0
    locations_discovered: Dict[str, datetime] = Field(default_factory=dict)
    distance_traveled: float = 0.0
    secrets_found: int = 0
    items_looted: int = 0
    containers_opened: int = 0


class ProgressStats(BaseModel):
    level: int = 1
    experience_gained: int = 0
    skill_points_earned: int = 0
    skill_points_spent: int = 0
    attributes_increased: int = 0
    quests_completed: int = 0
    quests_failed: int = 0
    main_story_progress: float = 0.0


class EconomyStats(BaseModel):
    total_eurodollars_earned: int = 0
    total_eurodollars_spent: int = 0
    items_sold: int = 0
    items_bought: int = 0
    most_expensive_purchase: int = 0
    net_worth: int = 0
    transactions: int = 0


class HackingStats(BaseModel):
    successful_hacks: int = 0
    failed_hacks: int = 0
    ice_broken: int = 0
    data_stolen: int = 0
    systems_compromised: int = 0
    quickhacks_used: int = 0
    ram_consumed: int = 0


class CyberwareStats(BaseModel):
    cyberware_installed: int = 0
    humanity_lost: int = 0
    cyberware_slots_used: int = 0
    most_used_cyberware: Optional[str] = None
    malfunctions: int = 0


class SocialStats(BaseModel):
    conversations: int = 0
    npcs_met: int = 0
    reputation_gained: Dict[str, int] = Field(default_factory=dict)
    dialogue_choices: Dict[str, int] = Field(default_factory=dict)
    relationships_formed: int = 0


class SessionStats(BaseModel):
    session_start: datetime = Field(default_factory=datetime.now)
    session_end: Optional[datetime] = None
    playtime_minutes: float = 0.0
    actions_taken: int = 0
    saves_made: int = 0
    loads_made: int = 0


class GameStatistics(BaseModel):
    character_name: str = ""
    created_at: datetime = Field(default_factory=datetime.now)
    last_updated: datetime = Field(default_factory=datetime.now)
    total_playtime: float = 0.0

    combat: CombatStats = Field(default_factory=CombatStats)
    exploration: ExplorationStats = Field(default_factory=ExplorationStats)
    progress: ProgressStats = Field(default_factory=ProgressStats)
    economy: EconomyStats = Field(default_factory=EconomyStats)
    hacking: HackingStats = Field(default_factory=HackingStats)
    cyberware: CyberwareStats = Field(default_factory=CyberwareStats)
    social: SocialStats = Field(default_factory=SocialStats)

    session_history: List[SessionStats] = Field(default_factory=list)
    achievements: List[str] = Field(default_factory=list)
    milestones: Dict[str, datetime] = Field(default_factory=dict)
    custom_stats: Dict[str, Any] = Field(default_factory=dict)


class StatisticsTracker:
    def __init__(self, character_name: str, stats_directory: Optional[Path] = None):
        self.character_name = character_name
        self.stats_directory = (
            stats_directory or Path.home() / ".cyberpunk_cli" / "stats"
        )
        self.stats_directory.mkdir(parents=True, exist_ok=True)
        self.stats_path = self.stats_directory / f"{character_name}_stats.json"
        self._statistics: Optional[GameStatistics] = None
        self._current_session: Optional[SessionStats] = None

    @property
    def statistics(self) -> GameStatistics:
        if self._statistics is None:
            self.load_statistics()
        return self._statistics  # type: ignore

    def load_statistics(self) -> GameStatistics:
        try:
            if self.stats_path.exists():
                with self.stats_path.open("r", encoding="utf-8") as f:
                    data = json.load(f)
                    self._statistics = GameStatistics(**data)
            else:
                self._statistics = GameStatistics(character_name=self.character_name)
                self.save_statistics()
        except Exception:
            self._statistics = GameStatistics(character_name=self.character_name)
            self.save_statistics()

        return self._statistics

    def save_statistics(self) -> bool:
        try:
            if self._statistics is None:
                return False

            self._statistics.last_updated = datetime.now()

            with self.stats_path.open("w", encoding="utf-8") as f:
                json.dump(
                    self._statistics.model_dump(),
                    f,
                    indent=2,
                    ensure_ascii=False,
                    default=str,
                )
            return True
        except Exception:
            return False

    def start_session(self) -> None:
        self._current_session = SessionStats()

    def end_session(self) -> None:
        if self._current_session:
            self._current_session.session_end = datetime.now()
            session_duration = (
                self._current_session.session_end - self._current_session.session_start
            ).total_seconds() / 60.0
            self._current_session.playtime_minutes = session_duration

            self.statistics.session_history.append(self._current_session)
            self.statistics.total_playtime += session_duration
            self.save_statistics()
            self._current_session = None

    def track_combat_action(self, action: str, **kwargs) -> None:
        if action == "enemy_defeated":
            self.statistics.combat.enemies_defeated += 1
            weapon_type = kwargs.get("weapon_type")
            if weapon_type:
                current = self.statistics.combat.kills_by_weapon_type.get(
                    weapon_type, 0
                )
                self.statistics.combat.kills_by_weapon_type[weapon_type] = current + 1

        elif action == "damage_dealt":
            self.statistics.combat.damage_dealt += kwargs.get("amount", 0)
            if kwargs.get("critical"):
                self.statistics.combat.critical_hits += 1

        elif action == "damage_taken":
            self.statistics.combat.damage_taken += kwargs.get("amount", 0)

        elif action == "combat_start":
            self.statistics.combat.combat_encounters += 1

        elif action == "death":
            self.statistics.combat.deaths += 1

        self._increment_session_actions()

    def track_exploration_action(self, action: str, **kwargs) -> None:
        if action == "location_visited":
            location = kwargs.get("location")
            if (
                location
                and location not in self.statistics.exploration.locations_discovered
            ):
                self.statistics.exploration.locations_discovered[location] = (
                    datetime.now()
                )
                self.statistics.exploration.locations_visited += 1

        elif action == "travel":
            self.statistics.exploration.distance_traveled += kwargs.get("distance", 0)

        elif action == "secret_found":
            self.statistics.exploration.secrets_found += 1

        elif action == "item_looted":
            self.statistics.exploration.items_looted += 1

        elif action == "container_opened":
            self.statistics.exploration.containers_opened += 1

        self._increment_session_actions()

    def track_progress_action(self, action: str, **kwargs) -> None:
        if action == "level_up":
            self.statistics.progress.level = kwargs.get(
                "new_level", self.statistics.progress.level + 1
            )

        elif action == "experience_gained":
            self.statistics.progress.experience_gained += kwargs.get("amount", 0)

        elif action == "skill_points_earned":
            self.statistics.progress.skill_points_earned += kwargs.get("amount", 0)

        elif action == "skill_points_spent":
            self.statistics.progress.skill_points_spent += kwargs.get("amount", 0)

        elif action == "attribute_increased":
            self.statistics.progress.attributes_increased += 1

        elif action == "quest_completed":
            self.statistics.progress.quests_completed += 1

        elif action == "quest_failed":
            self.statistics.progress.quests_failed += 1

        elif action == "story_progress":
            self.statistics.progress.main_story_progress = kwargs.get("percentage", 0)

        self._increment_session_actions()

    def track_economic_action(self, action: str, **kwargs) -> None:
        if action == "money_earned":
            amount = kwargs.get("amount", 0)
            self.statistics.economy.total_eurodollars_earned += amount
            self.statistics.economy.net_worth += amount

        elif action == "money_spent":
            amount = kwargs.get("amount", 0)
            self.statistics.economy.total_eurodollars_spent += amount
            self.statistics.economy.net_worth -= amount
            if amount > self.statistics.economy.most_expensive_purchase:
                self.statistics.economy.most_expensive_purchase = amount

        elif action == "item_sold":
            self.statistics.economy.items_sold += 1
            self.statistics.economy.transactions += 1

        elif action == "item_bought":
            self.statistics.economy.items_bought += 1
            self.statistics.economy.transactions += 1

        self._increment_session_actions()

    def track_hacking_action(self, action: str, **kwargs) -> None:
        if action == "hack_success":
            self.statistics.hacking.successful_hacks += 1

        elif action == "hack_failed":
            self.statistics.hacking.failed_hacks += 1

        elif action == "ice_broken":
            self.statistics.hacking.ice_broken += 1

        elif action == "data_stolen":
            self.statistics.hacking.data_stolen += kwargs.get("amount", 1)

        elif action == "system_compromised":
            self.statistics.hacking.systems_compromised += 1

        elif action == "quickhack_used":
            self.statistics.hacking.quickhacks_used += 1
            self.statistics.hacking.ram_consumed += kwargs.get("ram_cost", 0)

        self._increment_session_actions()

    def add_achievement(self, achievement_id: str) -> bool:
        if achievement_id not in self.statistics.achievements:
            self.statistics.achievements.append(achievement_id)
            return True
        return False

    def add_milestone(self, milestone: str) -> None:
        self.statistics.milestones[milestone] = datetime.now()

    def set_custom_stat(self, key: str, value: Any) -> None:
        self.statistics.custom_stats[key] = value

    def increment_custom_stat(self, key: str, amount: int = 1) -> None:
        current = self.statistics.custom_stats.get(key, 0)
        self.statistics.custom_stats[key] = current + amount

    def _increment_session_actions(self) -> None:
        if self._current_session:
            self._current_session.actions_taken += 1

    def get_playtime_formatted(self) -> str:
        hours = int(self.statistics.total_playtime // 60)
        minutes = int(self.statistics.total_playtime % 60)
        return f"{hours:02d}:{minutes:02d}"

    def get_session_count(self) -> int:
        return len(self.statistics.session_history)

    def get_average_session_length(self) -> float:
        if not self.statistics.session_history:
            return 0.0

        total_time = sum(
            session.playtime_minutes for session in self.statistics.session_history
        )
        return total_time / len(self.statistics.session_history)

    def export_statistics(self, export_path: Path) -> bool:
        try:
            with export_path.open("w", encoding="utf-8") as f:
                json.dump(
                    self.statistics.model_dump(),
                    f,
                    indent=2,
                    ensure_ascii=False,
                    default=str,
                )
            return True
        except Exception:
            return False

    def reset_statistics(self) -> bool:
        self._statistics = GameStatistics(character_name=self.character_name)
        return self.save_statistics()
