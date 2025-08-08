from typing import Any, Callable, Dict, List, TypeVar, Optional
from collections import defaultdict
from pydantic import BaseModel
import logging

logger = logging.getLogger(__name__)

EventCallback = Callable[["Event"], None]
T = TypeVar("T", bound="Event")


class Event(BaseModel):
    event_type: str
    data: Dict[str, Any] = {}
    source: Optional[str] = None

    class Config:
        frozen = True


class StateChangeEvent(Event):
    from_state: str = ""
    to_state: str = ""

    def __init__(self, from_state: str, to_state: str, source: Optional[str] = None):
        super().__init__(
            event_type="state_change",
            data={"from_state": from_state, "to_state": to_state},
            source=source,
            from_state=from_state,
            to_state=to_state,
        )


class SaveGameEvent(Event):
    save_name: str = ""

    def __init__(self, save_name: str, source: Optional[str] = None):
        super().__init__(
            event_type="save_game",
            data={"save_name": save_name},
            source=source,
            save_name=save_name,
        )


class LoadGameEvent(Event):
    save_name: str = ""

    def __init__(self, save_name: str, source: Optional[str] = None):
        super().__init__(
            event_type="load_game",
            data={"save_name": save_name},
            source=source,
            save_name=save_name,
        )


class EventBus:
    def __init__(self):
        self._subscribers: Dict[str, List[EventCallback]] = defaultdict(list)
        self._all_subscribers: List[EventCallback] = []

    def subscribe(self, event_type: str, callback: EventCallback) -> None:
        if callback not in self._subscribers[event_type]:
            self._subscribers[event_type].append(callback)
            logger.debug(f"Subscribed to {event_type}: {callback.__name__}")

    def subscribe_all(self, callback: EventCallback) -> None:
        if callback not in self._all_subscribers:
            self._all_subscribers.append(callback)
            logger.debug(f"Subscribed to all events: {callback.__name__}")

    def unsubscribe(self, event_type: str, callback: EventCallback) -> None:
        if callback in self._subscribers[event_type]:
            self._subscribers[event_type].remove(callback)
            logger.debug(f"Unsubscribed from {event_type}: {callback.__name__}")

    def unsubscribe_all(self, callback: EventCallback) -> None:
        if callback in self._all_subscribers:
            self._all_subscribers.remove(callback)
            logger.debug(f"Unsubscribed from all events: {callback.__name__}")

    def publish(self, event: Event) -> None:
        logger.debug(f"Publishing event: {event.event_type} from {event.source}")

        for callback in self._subscribers[event.event_type]:
            try:
                callback(event)
            except Exception as e:
                logger.error(f"Error in event handler {callback.__name__}: {e}")

        for callback in self._all_subscribers:
            try:
                callback(event)
            except Exception as e:
                logger.error(f"Error in global event handler {callback.__name__}: {e}")

    def clear_subscribers(self) -> None:
        self._subscribers.clear()
        self._all_subscribers.clear()
        logger.debug("All event subscribers cleared")
