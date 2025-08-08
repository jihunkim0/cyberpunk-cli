from enum import Enum, auto
from typing import Set, Dict, Optional
import logging
from .event_bus import EventBus, StateChangeEvent

logger = logging.getLogger(__name__)


class GameState(Enum):
    STARTUP = auto()
    MAIN_MENU = auto()
    CHARACTER_CREATION = auto()
    GAMEPLAY = auto()
    COMBAT = auto()
    INVENTORY = auto()
    HACKING = auto()
    DIALOGUE = auto()
    SAVE_GAME = auto()
    LOAD_GAME = auto()
    SETTINGS = auto()
    EXIT = auto()


class StateManager:
    def __init__(self, event_bus: EventBus):
        self._current_state = GameState.STARTUP
        self._previous_state: Optional[GameState] = None
        self._event_bus = event_bus
        self._valid_transitions: Dict[GameState, Set[GameState]] = (
            self._build_transition_map()
        )

    def _build_transition_map(self) -> Dict[GameState, Set[GameState]]:
        return {
            GameState.STARTUP: {
                GameState.MAIN_MENU,
                GameState.LOAD_GAME,
                GameState.EXIT,
            },
            GameState.MAIN_MENU: {
                GameState.CHARACTER_CREATION,
                GameState.LOAD_GAME,
                GameState.SETTINGS,
                GameState.EXIT,
                GameState.GAMEPLAY,
            },
            GameState.CHARACTER_CREATION: {GameState.MAIN_MENU, GameState.GAMEPLAY},
            GameState.GAMEPLAY: {
                GameState.COMBAT,
                GameState.INVENTORY,
                GameState.HACKING,
                GameState.DIALOGUE,
                GameState.SAVE_GAME,
                GameState.MAIN_MENU,
                GameState.SETTINGS,
                GameState.EXIT,
            },
            GameState.COMBAT: {GameState.GAMEPLAY, GameState.INVENTORY, GameState.EXIT},
            GameState.INVENTORY: {
                GameState.GAMEPLAY,
                GameState.COMBAT,
                GameState.MAIN_MENU,
            },
            GameState.HACKING: {GameState.GAMEPLAY, GameState.INVENTORY},
            GameState.DIALOGUE: {
                GameState.GAMEPLAY,
                GameState.COMBAT,
                GameState.INVENTORY,
            },
            GameState.SAVE_GAME: {GameState.GAMEPLAY, GameState.MAIN_MENU},
            GameState.LOAD_GAME: {
                GameState.MAIN_MENU,
                GameState.GAMEPLAY,
                GameState.STARTUP,
            },
            GameState.SETTINGS: {GameState.MAIN_MENU, GameState.GAMEPLAY},
            GameState.EXIT: set(),
        }

    @property
    def current_state(self) -> GameState:
        return self._current_state

    @property
    def previous_state(self) -> Optional[GameState]:
        return self._previous_state

    def can_transition_to(self, new_state: GameState) -> bool:
        return new_state in self._valid_transitions.get(self._current_state, set())

    def transition_to(self, new_state: GameState, source: Optional[str] = None) -> bool:
        if not self.can_transition_to(new_state):
            logger.warning(
                f"Invalid state transition: {self._current_state.name} -> {new_state.name}"
            )
            return False

        if self._current_state == new_state:
            logger.debug(f"Already in state {new_state.name}")
            return True

        logger.info(f"State transition: {self._current_state.name} -> {new_state.name}")

        old_state = self._current_state
        self._previous_state = self._current_state
        self._current_state = new_state

        self._event_bus.publish(
            StateChangeEvent(
                from_state=old_state.name,
                to_state=new_state.name,
                source=source or "StateManager",
            )
        )

        return True

    def get_valid_transitions(self) -> Set[GameState]:
        return self._valid_transitions.get(self._current_state, set()).copy()

    def reset(self) -> None:
        logger.info("Resetting StateManager to STARTUP")
        self._previous_state = self._current_state
        self._current_state = GameState.STARTUP
