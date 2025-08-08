from enum import Enum
from typing import List, Dict, Optional, Tuple
from pydantic import BaseModel, Field
import random


class BreachDifficulty(Enum):
    NOVICE = "novice"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    EXPERT = "expert"
    MASTER = "master"


class DaemonType(Enum):
    DATAMINE_V1 = "datamine_v1"
    DATAMINE_V2 = "datamine_v2"
    DATAMINE_V3 = "datamine_v3"
    ICEPICK = "icepick"
    MASS_VULNERABILITY = "mass_vulnerability"
    BIG_SLEEP = "big_sleep"
    TURRET_SHUTDOWN = "turret_shutdown"
    CAMERA_SHUTDOWN = "camera_shutdown"
    FRIENDLY_TURRETS = "friendly_turrets"


class DaemonProgram(BaseModel):
    daemon_type: DaemonType
    name: str
    description: str
    sequence: List[str]
    reward_description: str
    eddies_reward: int = Field(default=0, ge=0)
    xp_reward: int = Field(default=0, ge=0)
    duration: Optional[int] = None


class BreachGrid(BaseModel):
    size: Tuple[int, int] = Field(default=(6, 6))
    grid: List[List[str]] = Field(default_factory=list)
    available_codes: List[str] = Field(default_factory=list)

    def __init__(self, **data):
        super().__init__(**data)
        if not self.grid:
            self._generate_grid()

    def _generate_grid(self):
        rows, cols = self.size

        hex_chars = [
            "1C",
            "7A",
            "BD",
            "E9",
            "55",
            "FF",
            "A1",
            "C5",
            "2E",
            "9F",
            "64",
            "B8",
            "D3",
            "4B",
            "8C",
            "77",
        ]

        self.available_codes = random.sample(hex_chars, min(12, len(hex_chars)))

        self.grid = []
        for _ in range(rows):
            row = []
            for _ in range(cols):
                row.append(random.choice(self.available_codes))
            self.grid.append(row)

    def get_grid_display(
        self, highlight_path: Optional[List[Tuple[int, int]]] = None
    ) -> str:
        if not self.grid:
            return ""

        rows, cols = len(self.grid), len(self.grid[0])

        col_header = "    " + " ".join(f"{i:2}" for i in range(cols)) + "\n"
        separator = "   +" + "--+" * cols + "\n"

        result = col_header + separator

        for r in range(rows):
            row_str = f"{r:2} |"
            for c in range(cols):
                if highlight_path and (r, c) in highlight_path:
                    row_str += f"[{self.grid[r][c]}]"
                else:
                    row_str += f" {self.grid[r][c]} "
            row_str += "|\n"
            result += row_str

        result += separator
        return result

    def get_cell_value(self, row: int, col: int) -> Optional[str]:
        if 0 <= row < len(self.grid) and 0 <= col < len(self.grid[0]):
            return self.grid[row][col]
        return None

    def is_valid_move(
        self,
        from_pos: Tuple[int, int],
        to_pos: Tuple[int, int],
        path: List[Tuple[int, int]],
    ) -> bool:
        from_row, from_col = from_pos
        to_row, to_col = to_pos

        if to_pos in path:
            return False

        if len(path) % 2 == 1:
            return to_row == from_row and to_col != from_col
        else:
            return to_col == from_col and to_row != from_row


class BreachProtocolGame(BaseModel):
    grid: BreachGrid = Field(default_factory=BreachGrid)
    daemons: List[DaemonProgram] = Field(default_factory=list)
    buffer_size: int = Field(default=4, ge=3, le=8)
    time_limit: float = Field(default=30.0, ge=10.0, le=60.0)
    current_path: List[Tuple[int, int]] = Field(default_factory=list)
    current_sequence: List[str] = Field(default_factory=list)
    completed_daemons: List[DaemonType] = Field(default_factory=list)
    game_active: bool = Field(default=False)
    time_remaining: float = Field(default=30.0)

    def start_breach(self, difficulty: BreachDifficulty, breach_protocol_skill: int):
        self.game_active = True
        self.current_path = []
        self.current_sequence = []
        self.completed_daemons = []

        difficulty_settings = self._get_difficulty_settings(difficulty)
        self.buffer_size = min(
            8, difficulty_settings["buffer_size"] + (breach_protocol_skill // 3)
        )
        self.time_limit = max(
            15.0, difficulty_settings["time_limit"] + (breach_protocol_skill * 2)
        )
        self.time_remaining = self.time_limit

        self.grid = BreachGrid(size=difficulty_settings["grid_size"])
        self.daemons = self._generate_daemons(difficulty, breach_protocol_skill)

    def _get_difficulty_settings(self, difficulty: BreachDifficulty) -> Dict:
        settings = {
            BreachDifficulty.NOVICE: {
                "grid_size": (4, 4),
                "buffer_size": 4,
                "time_limit": 30.0,
                "daemon_count": 2,
                "max_sequence_length": 3,
            },
            BreachDifficulty.INTERMEDIATE: {
                "grid_size": (5, 5),
                "buffer_size": 5,
                "time_limit": 25.0,
                "daemon_count": 3,
                "max_sequence_length": 4,
            },
            BreachDifficulty.ADVANCED: {
                "grid_size": (6, 6),
                "buffer_size": 6,
                "time_limit": 20.0,
                "daemon_count": 3,
                "max_sequence_length": 5,
            },
            BreachDifficulty.EXPERT: {
                "grid_size": (7, 7),
                "buffer_size": 7,
                "time_limit": 18.0,
                "daemon_count": 4,
                "max_sequence_length": 6,
            },
            BreachDifficulty.MASTER: {
                "grid_size": (8, 8),
                "buffer_size": 8,
                "time_limit": 15.0,
                "daemon_count": 4,
                "max_sequence_length": 7,
            },
        }
        return settings.get(difficulty, settings[BreachDifficulty.NOVICE])

    def _generate_daemons(
        self, difficulty: BreachDifficulty, skill_level: int
    ) -> List[DaemonProgram]:
        difficulty_settings = self._get_difficulty_settings(difficulty)
        daemon_count = difficulty_settings["daemon_count"]
        max_sequence_length = difficulty_settings["max_sequence_length"]

        daemon_templates = self._get_daemon_templates()
        selected_daemons = []

        available_templates = [
            template
            for template in daemon_templates
            if len(template.sequence) <= max_sequence_length
        ]

        for _ in range(daemon_count):
            if available_templates:
                template = random.choice(available_templates)
                sequence = self._generate_sequence_in_grid(
                    min(len(template.sequence), max_sequence_length)
                )

                daemon = DaemonProgram(
                    daemon_type=template.daemon_type,
                    name=template.name,
                    description=template.description,
                    sequence=sequence,
                    reward_description=template.reward_description,
                    eddies_reward=template.eddies_reward * (skill_level // 5 + 1),
                    xp_reward=template.xp_reward,
                    duration=template.duration,
                )
                selected_daemons.append(daemon)

                if template in available_templates:
                    available_templates.remove(template)

        return selected_daemons

    def _generate_sequence_in_grid(self, length: int) -> List[str]:
        sequence = []
        for _ in range(length):
            sequence.append(random.choice(self.grid.available_codes))
        return sequence

    def _get_daemon_templates(self) -> List[DaemonProgram]:
        return [
            DaemonProgram(
                daemon_type=DaemonType.DATAMINE_V1,
                name="Datamine v1.0",
                description="Extract valuable data",
                sequence=["1C", "7A"],
                reward_description="Gain 500 eddies",
                eddies_reward=500,
                xp_reward=100,
            ),
            DaemonProgram(
                daemon_type=DaemonType.DATAMINE_V2,
                name="Datamine v2.0",
                description="Extract more valuable data",
                sequence=["BD", "E9", "55"],
                reward_description="Gain 1000 eddies",
                eddies_reward=1000,
                xp_reward=200,
            ),
            DaemonProgram(
                daemon_type=DaemonType.ICEPICK,
                name="Icepick",
                description="Reduces ICE capabilities permanently",
                sequence=["FF", "A1"],
                reward_description="All ICE in area takes 20 damage",
                eddies_reward=200,
                xp_reward=150,
            ),
            DaemonProgram(
                daemon_type=DaemonType.MASS_VULNERABILITY,
                name="Mass Vulnerability",
                description="Makes all enemies in area vulnerable",
                sequence=["C5", "2E", "9F"],
                reward_description="All enemies take +30% damage for 60 seconds",
                eddies_reward=0,
                xp_reward=250,
                duration=60,
            ),
            DaemonProgram(
                daemon_type=DaemonType.TURRET_SHUTDOWN,
                name="Turret Shutdown",
                description="Disable all turrets in the area",
                sequence=["64", "B8", "D3", "4B"],
                reward_description="All turrets disabled for 120 seconds",
                eddies_reward=300,
                xp_reward=200,
                duration=120,
            ),
            DaemonProgram(
                daemon_type=DaemonType.CAMERA_SHUTDOWN,
                name="Camera Shutdown",
                description="Disable all cameras in the area",
                sequence=["8C", "77"],
                reward_description="All cameras disabled for 90 seconds",
                eddies_reward=200,
                xp_reward=150,
                duration=90,
            ),
        ]

    def make_move(self, row: int, col: int) -> Tuple[bool, str]:
        if not self.game_active:
            return False, "Breach protocol not active"

        if len(self.current_path) >= self.buffer_size:
            return False, "Buffer full"

        target_pos = (row, col)

        if self.current_path:
            if not self.grid.is_valid_move(
                self.current_path[-1], target_pos, self.current_path
            ):
                return False, "Invalid move"

        self.current_path.append(target_pos)
        cell_value = self.grid.get_cell_value(row, col)
        if cell_value:
            self.current_sequence.append(cell_value)

        completed = self._check_daemon_completion()
        if completed:
            return True, f"Daemon '{completed.name}' completed!"

        return True, f"Selected {cell_value} at ({row}, {col})"

    def _check_daemon_completion(self) -> Optional[DaemonProgram]:
        for daemon in self.daemons:
            if daemon.daemon_type in self.completed_daemons:
                continue

            if self._sequence_contains_daemon(daemon.sequence):
                self.completed_daemons.append(daemon.daemon_type)
                return daemon
        return None

    def _sequence_contains_daemon(self, daemon_sequence: List[str]) -> bool:
        if len(daemon_sequence) > len(self.current_sequence):
            return False

        for i in range(len(self.current_sequence) - len(daemon_sequence) + 1):
            if self.current_sequence[i : i + len(daemon_sequence)] == daemon_sequence:
                return True
        return False

    def get_game_state(self) -> Dict:
        return {
            "active": self.game_active,
            "time_remaining": self.time_remaining,
            "buffer_used": f"{len(self.current_path)}/{self.buffer_size}",
            "current_sequence": " -> ".join(self.current_sequence),
            "completed_daemons": len(self.completed_daemons),
            "total_daemons": len(self.daemons),
            "grid": self.grid.get_grid_display(self.current_path),
            "daemons": [
                {
                    "name": daemon.name,
                    "sequence": " -> ".join(daemon.sequence),
                    "reward": daemon.reward_description,
                    "completed": daemon.daemon_type in self.completed_daemons,
                }
                for daemon in self.daemons
            ],
        }

    def update_timer(self, time_delta: float) -> bool:
        if not self.game_active:
            return True

        self.time_remaining -= time_delta
        if self.time_remaining <= 0:
            self.game_active = False
            return False
        return True

    def end_breach(self) -> Dict:
        self.game_active = False

        total_eddies = sum(
            daemon.eddies_reward
            for daemon in self.daemons
            if daemon.daemon_type in self.completed_daemons
        )
        total_xp = sum(
            daemon.xp_reward
            for daemon in self.daemons
            if daemon.daemon_type in self.completed_daemons
        )

        return {
            "completed_daemons": len(self.completed_daemons),
            "total_daemons": len(self.daemons),
            "eddies_earned": total_eddies,
            "xp_earned": total_xp,
            "success_rate": (
                len(self.completed_daemons) / len(self.daemons) if self.daemons else 0
            ),
            "completed_programs": [
                daemon
                for daemon in self.daemons
                if daemon.daemon_type in self.completed_daemons
            ],
        }
