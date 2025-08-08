import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


class SaveSlot(BaseModel):
    slot_id: int
    character_name: str
    level: int
    location: str
    playtime: float
    created_at: datetime
    last_modified: datetime
    save_version: str = "1.0.0"

    @field_validator("slot_id")
    @classmethod
    def validate_slot_id(cls, v: int) -> int:
        if v < 0 or v > 9:
            raise ValueError("Slot ID must be between 0 and 9")
        return v


class GameSave(BaseModel):
    metadata: SaveSlot
    character_data: Dict[str, Any] = Field(default_factory=dict)
    world_state: Dict[str, Any] = Field(default_factory=dict)
    inventory: Dict[str, Any] = Field(default_factory=dict)
    statistics: Dict[str, Any] = Field(default_factory=dict)
    settings: Dict[str, Any] = Field(default_factory=dict)


class SaveManager:
    def __init__(self, save_directory: Optional[Path] = None):
        self.save_directory = save_directory or Path.home() / ".cyberpunk_cli" / "saves"
        self.save_directory.mkdir(parents=True, exist_ok=True)
        self.backup_directory = self.save_directory / "backups"
        self.backup_directory.mkdir(exist_ok=True)

    def get_save_path(self, slot_id: int) -> Path:
        return self.save_directory / f"save_{slot_id:02d}.json"

    def get_backup_path(self, slot_id: int, timestamp: str) -> Path:
        return self.backup_directory / f"save_{slot_id:02d}_{timestamp}.json"

    def save_game(self, save_data: GameSave) -> bool:
        try:
            save_path = self.get_save_path(save_data.metadata.slot_id)

            if save_path.exists():
                self._create_backup(save_data.metadata.slot_id)

            save_data.metadata.last_modified = datetime.now()

            with save_path.open("w", encoding="utf-8") as f:
                json.dump(
                    save_data.model_dump(), f, indent=2, ensure_ascii=False, default=str
                )

            return True
        except Exception:
            return False

    def load_game(self, slot_id: int) -> Optional[GameSave]:
        try:
            save_path = self.get_save_path(slot_id)
            if not save_path.exists():
                return None

            with save_path.open("r", encoding="utf-8") as f:
                data = json.load(f)

            return GameSave(**data)
        except Exception:
            return None

    def delete_save(self, slot_id: int) -> bool:
        try:
            save_path = self.get_save_path(slot_id)
            if save_path.exists():
                save_path.unlink()
            return True
        except Exception:
            return False

    def list_saves(self) -> List[SaveSlot]:
        saves = []
        for slot_id in range(10):
            save_data = self.load_game(slot_id)
            if save_data:
                saves.append(save_data.metadata)
        return sorted(saves, key=lambda x: x.last_modified, reverse=True)

    def _create_backup(self, slot_id: int) -> None:
        save_path = self.get_save_path(slot_id)
        if save_path.exists():
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_path = self.get_backup_path(slot_id, timestamp)
            shutil.copy2(save_path, backup_path)
            self._cleanup_old_backups(slot_id)

    def _cleanup_old_backups(self, slot_id: int, max_backups: int = 5) -> None:
        pattern = f"save_{slot_id:02d}_*.json"
        backups = sorted(
            self.backup_directory.glob(pattern),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )

        for backup in backups[max_backups:]:
            backup.unlink()

    def import_save(self, save_path: Path, slot_id: int) -> bool:
        try:
            with save_path.open("r", encoding="utf-8") as f:
                data = json.load(f)

            save_data = GameSave(**data)
            save_data.metadata.slot_id = slot_id
            return self.save_game(save_data)
        except Exception:
            return False

    def export_save(self, slot_id: int, export_path: Path) -> bool:
        try:
            save_data = self.load_game(slot_id)
            if not save_data:
                return False

            with export_path.open("w", encoding="utf-8") as f:
                json.dump(
                    save_data.model_dump(), f, indent=2, ensure_ascii=False, default=str
                )

            return True
        except Exception:
            return False
