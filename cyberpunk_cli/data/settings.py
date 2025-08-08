import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


class KeyBinding(BaseModel):
    action: str
    key: str
    modifier: Optional[str] = None

    @field_validator("key")
    @classmethod
    def validate_key(cls, v: str) -> str:
        if not v or len(v) == 0:
            raise ValueError("Key cannot be empty")
        return v.lower()


class AccessibilitySettings(BaseModel):
    high_contrast: bool = False
    large_text: bool = False
    screen_reader: bool = False
    reduced_motion: bool = False
    color_blind_friendly: bool = False


class DisplaySettings(BaseModel):
    theme: str = "cyberpunk"
    font_size: int = Field(default=12, ge=8, le=24)
    line_spacing: float = Field(default=1.2, ge=1.0, le=2.0)
    terminal_width: int = Field(default=120, ge=80, le=200)
    terminal_height: int = Field(default=40, ge=24, le=60)
    fullscreen: bool = False

    @field_validator("theme")
    @classmethod
    def validate_theme(cls, v: str) -> str:
        valid_themes = ["cyberpunk", "classic", "neon", "dark", "light", "matrix"]
        if v not in valid_themes:
            raise ValueError(f"Theme must be one of: {valid_themes}")
        return v


class InputSettings(BaseModel):
    key_bindings: List[KeyBinding] = Field(default_factory=list)
    mouse_enabled: bool = True
    double_click_speed: float = Field(default=0.5, ge=0.1, le=2.0)
    scroll_speed: float = Field(default=1.0, ge=0.1, le=5.0)
    auto_complete: bool = True

    def __init__(self, **data):
        super().__init__(**data)
        if not self.key_bindings:
            self._set_default_keybindings()

    def _set_default_keybindings(self):
        default_bindings = [
            KeyBinding(action="quit", key="q"),
            KeyBinding(action="menu", key="escape"),
            KeyBinding(action="inventory", key="i"),
            KeyBinding(action="character", key="c"),
            KeyBinding(action="save", key="s", modifier="ctrl"),
            KeyBinding(action="load", key="l", modifier="ctrl"),
            KeyBinding(action="help", key="h"),
            KeyBinding(action="map", key="m"),
        ]
        self.key_bindings = default_bindings


class GameplaySettings(BaseModel):
    auto_pause_combat: bool = False
    combat_text_speed: float = Field(default=1.0, ge=0.1, le=3.0)
    show_damage_numbers: bool = True
    auto_loot: bool = False
    confirmation_for_destructive_actions: bool = True
    tutorial_mode: bool = True


class PrivacySettings(BaseModel):
    telemetry: bool = False
    crash_reporting: bool = True
    usage_statistics: bool = False
    save_to_cloud: bool = False


class UserPreferences(BaseModel):
    display: DisplaySettings = Field(default_factory=DisplaySettings)
    input: InputSettings = Field(default_factory=InputSettings)
    gameplay: GameplaySettings = Field(default_factory=GameplaySettings)
    accessibility: AccessibilitySettings = Field(default_factory=AccessibilitySettings)
    privacy: PrivacySettings = Field(default_factory=PrivacySettings)
    custom: Dict[str, Any] = Field(default_factory=dict)


class Settings:
    def __init__(self, settings_path: Optional[Path] = None):
        self.settings_path = (
            settings_path or Path.home() / ".cyberpunk_cli" / "settings.json"
        )
        self.settings_path.parent.mkdir(parents=True, exist_ok=True)
        self._preferences: Optional[UserPreferences] = None
        self._last_modified: Optional[datetime] = None

    @property
    def preferences(self) -> UserPreferences:
        if self._preferences is None or self._needs_reload():
            self.load_settings()
        return self._preferences  # type: ignore

    def _needs_reload(self) -> bool:
        if not self.settings_path.exists():
            return False

        current_mtime = datetime.fromtimestamp(self.settings_path.stat().st_mtime)
        return self._last_modified is None or current_mtime > self._last_modified

    def load_settings(self) -> UserPreferences:
        try:
            if self.settings_path.exists():
                with self.settings_path.open("r", encoding="utf-8") as f:
                    data = json.load(f)
                self._preferences = UserPreferences(**data)
                self._last_modified = datetime.fromtimestamp(
                    self.settings_path.stat().st_mtime
                )
            else:
                self._preferences = UserPreferences()
                self.save_settings()
        except Exception:
            self._preferences = UserPreferences()
            self.save_settings()

        return self._preferences

    def save_settings(self) -> bool:
        try:
            if self._preferences is None:
                self._preferences = UserPreferences()

            with self.settings_path.open("w", encoding="utf-8") as f:
                json.dump(
                    self._preferences.model_dump(), f, indent=2, ensure_ascii=False
                )

            self._last_modified = datetime.now()
            return True
        except Exception:
            return False

    def reset_to_defaults(self) -> bool:
        self._preferences = UserPreferences()
        return self.save_settings()

    def update_display(self, **kwargs) -> bool:
        try:
            current_display = self.preferences.display.model_dump()
            current_display.update(kwargs)
            self.preferences.display = DisplaySettings(**current_display)
            return self.save_settings()
        except Exception:
            return False

    def update_input(self, **kwargs) -> bool:
        try:
            current_input = self.preferences.input.model_dump()
            current_input.update(kwargs)
            self.preferences.input = InputSettings(**current_input)
            return self.save_settings()
        except Exception:
            return False

    def update_gameplay(self, **kwargs) -> bool:
        try:
            current_gameplay = self.preferences.gameplay.model_dump()
            current_gameplay.update(kwargs)
            self.preferences.gameplay = GameplaySettings(**current_gameplay)
            return self.save_settings()
        except Exception:
            return False

    def update_accessibility(self, **kwargs) -> bool:
        try:
            current_accessibility = self.preferences.accessibility.model_dump()
            current_accessibility.update(kwargs)
            self.preferences.accessibility = AccessibilitySettings(
                **current_accessibility
            )
            return self.save_settings()
        except Exception:
            return False

    def update_privacy(self, **kwargs) -> bool:
        try:
            current_privacy = self.preferences.privacy.model_dump()
            current_privacy.update(kwargs)
            self.preferences.privacy = PrivacySettings(**current_privacy)
            return self.save_settings()
        except Exception:
            return False

    def add_keybinding(
        self, action: str, key: str, modifier: Optional[str] = None
    ) -> bool:
        try:
            new_binding = KeyBinding(action=action, key=key, modifier=modifier)

            existing_bindings = [
                kb for kb in self.preferences.input.key_bindings if kb.action != action
            ]
            existing_bindings.append(new_binding)

            self.preferences.input.key_bindings = existing_bindings
            return self.save_settings()
        except Exception:
            return False

    def remove_keybinding(self, action: str) -> bool:
        try:
            self.preferences.input.key_bindings = [
                kb for kb in self.preferences.input.key_bindings if kb.action != action
            ]
            return self.save_settings()
        except Exception:
            return False

    def get_keybinding(self, action: str) -> Optional[KeyBinding]:
        for binding in self.preferences.input.key_bindings:
            if binding.action == action:
                return binding
        return None

    def set_custom(self, key: str, value: Any) -> bool:
        try:
            self.preferences.custom[key] = value
            return self.save_settings()
        except Exception:
            return False

    def get_custom(self, key: str, default: Any = None) -> Any:
        return self.preferences.custom.get(key, default)

    def export_settings(self, export_path: Path) -> bool:
        try:
            with export_path.open("w", encoding="utf-8") as f:
                json.dump(
                    self.preferences.model_dump(), f, indent=2, ensure_ascii=False
                )
            return True
        except Exception:
            return False

    def import_settings(self, import_path: Path) -> bool:
        try:
            with import_path.open("r", encoding="utf-8") as f:
                data = json.load(f)

            self._preferences = UserPreferences(**data)
            return self.save_settings()
        except Exception:
            return False
