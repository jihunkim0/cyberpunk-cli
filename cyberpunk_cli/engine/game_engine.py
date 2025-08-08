import logging
import signal
import sys
from typing import Optional, Dict, Any
from pathlib import Path
import json

from .event_bus import EventBus, Event, SaveGameEvent, LoadGameEvent
from .state_manager import StateManager, GameState

logger = logging.getLogger(__name__)


class GameEngine:
    def __init__(self):
        self._event_bus = EventBus()
        self._state_manager = StateManager(self._event_bus)
        self._running = False
        self._save_directory = Path.home() / ".cyberpunk_cli" / "saves"
        self._modules: Dict[str, Any] = {}

        self._ensure_save_directory()
        self._setup_logging()
        self._setup_signal_handlers()
        self._setup_event_handlers()

    def _setup_logging(self) -> None:
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            handlers=[
                logging.StreamHandler(sys.stdout),
                logging.FileHandler(Path.home() / ".cyberpunk_cli" / "game.log"),
            ],
        )

    def _setup_signal_handlers(self) -> None:
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

    def _signal_handler(self, signum: int, frame) -> None:
        logger.info(f"Received signal {signum}, initiating shutdown...")
        self.shutdown()

    def _setup_event_handlers(self) -> None:
        self._event_bus.subscribe("save_game", self._handle_save_game)
        self._event_bus.subscribe("load_game", self._handle_load_game)
        self._event_bus.subscribe("state_change", self._handle_state_change)

    def _ensure_save_directory(self) -> None:
        self._save_directory.mkdir(parents=True, exist_ok=True)
        log_dir = Path.home() / ".cyberpunk_cli"
        log_dir.mkdir(parents=True, exist_ok=True)

    @property
    def event_bus(self) -> EventBus:
        return self._event_bus

    @property
    def state_manager(self) -> StateManager:
        return self._state_manager

    @property
    def current_state(self) -> GameState:
        return self._state_manager.current_state

    @property
    def is_running(self) -> bool:
        return self._running

    def register_module(self, name: str, module: Any) -> None:
        self._modules[name] = module
        logger.info(f"Registered module: {name}")

    def unregister_module(self, name: str) -> None:
        if name in self._modules:
            del self._modules[name]
            logger.info(f"Unregistered module: {name}")

    def get_module(self, name: str) -> Optional[Any]:
        return self._modules.get(name)

    def run(self) -> None:
        logger.info("Starting Cyberpunk CLI RPG Game Engine")
        self._running = True

        try:
            self._state_manager.transition_to(GameState.MAIN_MENU, source="GameEngine")

            while self._running:
                self._update()
                self._handle_input()

                if self.current_state == GameState.EXIT:
                    break

        except KeyboardInterrupt:
            logger.info("Game interrupted by user")
        except Exception as e:
            logger.error(f"Unexpected error in game loop: {e}")
            raise
        finally:
            self.shutdown()

    def _update(self) -> None:
        current_state = self.current_state

        if current_state == GameState.MAIN_MENU:
            self._update_main_menu()
        elif current_state == GameState.CHARACTER_CREATION:
            self._update_character_creation()
        elif current_state == GameState.GAMEPLAY:
            self._update_gameplay()
        elif current_state == GameState.COMBAT:
            self._update_combat()
        elif current_state == GameState.INVENTORY:
            self._update_inventory()
        elif current_state == GameState.HACKING:
            self._update_hacking()
        elif current_state == GameState.DIALOGUE:
            self._update_dialogue()
        elif current_state == GameState.SETTINGS:
            self._update_settings()

    def _handle_input(self) -> None:
        pass

    def _update_main_menu(self) -> None:
        print("\n=== CYBERPUNK 2077 CLI RPG ===")
        print("1. New Game")
        print("2. Load Game")
        print("3. Settings")
        print("4. Exit")

        try:
            choice = input("\nSelect option: ").strip()
            if choice == "1":
                self._state_manager.transition_to(
                    GameState.CHARACTER_CREATION, source="MainMenu"
                )
            elif choice == "2":
                self._state_manager.transition_to(
                    GameState.LOAD_GAME, source="MainMenu"
                )
            elif choice == "3":
                self._state_manager.transition_to(GameState.SETTINGS, source="MainMenu")
            elif choice == "4":
                self._state_manager.transition_to(GameState.EXIT, source="MainMenu")
        except (EOFError, KeyboardInterrupt):
            self._state_manager.transition_to(GameState.EXIT, source="MainMenu")

    def _update_character_creation(self) -> None:
        print("\n=== CHARACTER CREATION ===")
        print("Create your character here...")
        input("Press Enter to start the game...")
        self._state_manager.transition_to(
            GameState.GAMEPLAY, source="CharacterCreation"
        )

    def _update_gameplay(self) -> None:
        print("\n=== GAMEPLAY ===")
        print("You're in Night City...")
        print("1. Inventory")
        print("2. Combat Training")
        print("3. Hacking Terminal")
        print("4. Save Game")
        print("5. Main Menu")
        print("6. Exit")

        try:
            choice = input("\nWhat do you want to do? ").strip()
            if choice == "1":
                self._state_manager.transition_to(
                    GameState.INVENTORY, source="Gameplay"
                )
            elif choice == "2":
                self._state_manager.transition_to(GameState.COMBAT, source="Gameplay")
            elif choice == "3":
                self._state_manager.transition_to(GameState.HACKING, source="Gameplay")
            elif choice == "4":
                self._save_game_prompt()
            elif choice == "5":
                self._state_manager.transition_to(
                    GameState.MAIN_MENU, source="Gameplay"
                )
            elif choice == "6":
                self._state_manager.transition_to(GameState.EXIT, source="Gameplay")
        except (EOFError, KeyboardInterrupt):
            self._state_manager.transition_to(GameState.EXIT, source="Gameplay")

    def _update_combat(self) -> None:
        print("\n=== COMBAT ===")
        print("Combat system placeholder...")
        input("Press Enter to return to gameplay...")
        self._state_manager.transition_to(GameState.GAMEPLAY, source="Combat")

    def _update_inventory(self) -> None:
        print("\n=== INVENTORY ===")
        print("Inventory system placeholder...")
        input("Press Enter to return to gameplay...")
        self._state_manager.transition_to(GameState.GAMEPLAY, source="Inventory")

    def _update_hacking(self) -> None:
        print("\n=== HACKING ===")
        print("Hacking system placeholder...")
        input("Press Enter to return to gameplay...")
        self._state_manager.transition_to(GameState.GAMEPLAY, source="Hacking")

    def _update_dialogue(self) -> None:
        print("\n=== DIALOGUE ===")
        print("Dialogue system placeholder...")
        input("Press Enter to return...")
        self._state_manager.transition_to(GameState.GAMEPLAY, source="Dialogue")

    def _update_settings(self) -> None:
        print("\n=== SETTINGS ===")
        print("Settings placeholder...")
        input("Press Enter to return to main menu...")
        self._state_manager.transition_to(GameState.MAIN_MENU, source="Settings")

    def _save_game_prompt(self) -> None:
        save_name = input("Enter save name: ").strip()
        if save_name:
            self._event_bus.publish(SaveGameEvent(save_name, source="GameEngine"))
        self._state_manager.transition_to(GameState.GAMEPLAY, source="SaveGame")

    def _handle_save_game(self, event: Event) -> None:
        if not isinstance(event, SaveGameEvent):
            return

        save_data: Dict[str, Any] = {
            "timestamp": str(Path().resolve()),
            "current_state": self.current_state.name,
            "modules": {},
        }

        for name, module in self._modules.items():
            if hasattr(module, "get_save_data"):
                save_data["modules"][name] = module.get_save_data()

        save_file = self._save_directory / f"{event.save_name}.json"
        try:
            with open(save_file, "w") as f:
                json.dump(save_data, f, indent=2)
            logger.info(f"Game saved to {save_file}")
            print(f"Game saved successfully as '{event.save_name}'")
        except Exception as e:
            logger.error(f"Failed to save game: {e}")
            print(f"Failed to save game: {e}")

    def _handle_load_game(self, event: Event) -> None:
        if not isinstance(event, LoadGameEvent):
            return

        save_file = self._save_directory / f"{event.save_name}.json"
        try:
            with open(save_file, "r") as f:
                save_data = json.load(f)

            if "modules" in save_data:
                for name, module_data in save_data["modules"].items():
                    module = self._modules.get(name)
                    if module and hasattr(module, "load_save_data"):
                        module.load_save_data(module_data)

            logger.info(f"Game loaded from {save_file}")
            print(f"Game '{event.save_name}' loaded successfully")

        except FileNotFoundError:
            logger.warning(f"Save file not found: {save_file}")
            print(f"Save file '{event.save_name}' not found")
        except Exception as e:
            logger.error(f"Failed to load game: {e}")
            print(f"Failed to load game: {e}")

    def _handle_state_change(self, event: Event) -> None:
        logger.debug(f"State changed: {event.data}")

    def shutdown(self) -> None:
        if not self._running:
            return

        logger.info("Shutting down Game Engine...")
        self._running = False

        for name, module in self._modules.items():
            if hasattr(module, "shutdown"):
                try:
                    module.shutdown()
                    logger.debug(f"Module {name} shut down successfully")
                except Exception as e:
                    logger.error(f"Error shutting down module {name}: {e}")

        self._event_bus.clear_subscribers()
        logger.info("Game Engine shutdown complete")
