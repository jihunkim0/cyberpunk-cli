import json
from pathlib import Path
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field, field_validator


class GraphicsConfig(BaseModel):
    text_effects: bool = True
    color_scheme: str = "cyberpunk"
    ascii_art: bool = True
    animation_speed: float = Field(default=1.0, ge=0.1, le=3.0)


class AudioConfig(BaseModel):
    sound_effects: bool = True
    music: bool = True
    master_volume: float = Field(default=1.0, ge=0.0, le=1.0)
    sfx_volume: float = Field(default=0.8, ge=0.0, le=1.0)
    music_volume: float = Field(default=0.6, ge=0.0, le=1.0)


class GameplayConfig(BaseModel):
    difficulty: str = Field(default="normal")
    auto_save: bool = True
    auto_save_interval: int = Field(default=300, ge=60, le=3600)
    combat_speed: float = Field(default=1.0, ge=0.5, le=2.0)
    confirmation_dialogs: bool = True

    @field_validator("difficulty")
    @classmethod
    def validate_difficulty(cls, v: str) -> str:
        valid_difficulties = ["easy", "normal", "hard", "extreme"]
        if v.lower() not in valid_difficulties:
            raise ValueError(f"Difficulty must be one of: {valid_difficulties}")
        return v.lower()


class InterfaceConfig(BaseModel):
    ui_scale: float = Field(default=1.0, ge=0.8, le=2.0)
    text_speed: float = Field(default=1.0, ge=0.5, le=3.0)
    show_tooltips: bool = True
    compact_menus: bool = False
    quick_actions: bool = True


class DebugConfig(BaseModel):
    debug_mode: bool = False
    console_logging: bool = False
    performance_metrics: bool = False
    cheat_mode: bool = False


class GameConfig(BaseModel):
    version: str = "1.0.0"
    graphics: GraphicsConfig = Field(default_factory=GraphicsConfig)
    audio: AudioConfig = Field(default_factory=AudioConfig)
    gameplay: GameplayConfig = Field(default_factory=GameplayConfig)
    interface: InterfaceConfig = Field(default_factory=InterfaceConfig)
    debug: DebugConfig = Field(default_factory=DebugConfig)
    custom: Dict[str, Any] = Field(default_factory=dict)


class ConfigManager:
    def __init__(self, config_path: Optional[Path] = None):
        self.config_path = config_path or Path.home() / ".cyberpunk_cli" / "config.json"
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        self._config: Optional[GameConfig] = None

    @property
    def config(self) -> GameConfig:
        if self._config is None:
            self.load_config()
        return self._config  # type: ignore

    def load_config(self) -> GameConfig:
        try:
            if self.config_path.exists():
                with self.config_path.open("r", encoding="utf-8") as f:
                    data = json.load(f)
                self._config = GameConfig(**data)
            else:
                self._config = GameConfig()
                self.save_config()
        except Exception:
            self._config = GameConfig()
            self.save_config()

        return self._config

    def save_config(self) -> bool:
        try:
            if self._config is None:
                self._config = GameConfig()

            with self.config_path.open("w", encoding="utf-8") as f:
                json.dump(self._config.model_dump(), f, indent=2, ensure_ascii=False)
            return True
        except Exception:
            return False

    def reset_to_defaults(self) -> bool:
        self._config = GameConfig()
        return self.save_config()

    def update_graphics(self, **kwargs) -> bool:
        try:
            current_graphics = self.config.graphics.model_dump()
            current_graphics.update(kwargs)
            self.config.graphics = GraphicsConfig(**current_graphics)
            return self.save_config()
        except Exception:
            return False

    def update_audio(self, **kwargs) -> bool:
        try:
            current_audio = self.config.audio.model_dump()
            current_audio.update(kwargs)
            self.config.audio = AudioConfig(**current_audio)
            return self.save_config()
        except Exception:
            return False

    def update_gameplay(self, **kwargs) -> bool:
        try:
            current_gameplay = self.config.gameplay.model_dump()
            current_gameplay.update(kwargs)
            self.config.gameplay = GameplayConfig(**current_gameplay)
            return self.save_config()
        except Exception:
            return False

    def update_interface(self, **kwargs) -> bool:
        try:
            current_interface = self.config.interface.model_dump()
            current_interface.update(kwargs)
            self.config.interface = InterfaceConfig(**current_interface)
            return self.save_config()
        except Exception:
            return False

    def set_custom(self, key: str, value: Any) -> bool:
        try:
            self.config.custom[key] = value
            return self.save_config()
        except Exception:
            return False

    def get_custom(self, key: str, default: Any = None) -> Any:
        return self.config.custom.get(key, default)

    def export_config(self, export_path: Path) -> bool:
        try:
            with export_path.open("w", encoding="utf-8") as f:
                json.dump(self.config.model_dump(), f, indent=2, ensure_ascii=False)
            return True
        except Exception:
            return False

    def import_config(self, import_path: Path) -> bool:
        try:
            with import_path.open("r", encoding="utf-8") as f:
                data = json.load(f)

            self._config = GameConfig(**data)
            return self.save_config()
        except Exception:
            return False
