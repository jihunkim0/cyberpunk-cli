from enum import Enum
from typing import Dict, List
from pydantic import BaseModel, Field
import random


class ICEType(Enum):
    BASIC_ICE = "basic_ice"
    AGGRESSIVE_ICE = "aggressive_ice"
    TRACKER_ICE = "tracker_ice"
    KILLER_ICE = "killer_ice"
    BARRIER_ICE = "barrier_ice"
    ADAPTIVE_ICE = "adaptive_ice"


class ICEResponse(Enum):
    NONE = "none"
    TRACE_STARTED = "trace_started"
    DAMAGE_DEALT = "damage_dealt"
    ACCESS_BLOCKED = "access_blocked"
    SYSTEM_LOCKOUT = "system_lockout"
    COUNTER_HACK = "counter_hack"


class ICEState(Enum):
    INACTIVE = "inactive"
    SCANNING = "scanning"
    ALERTED = "alerted"
    ATTACKING = "attacking"
    DISABLED = "disabled"


class ICENode(BaseModel):
    ice_type: ICEType
    name: str
    description: str
    level: int = Field(ge=1, le=20)
    health: int = Field(ge=10, le=200)
    max_health: int = Field(ge=10, le=200)
    detection_rating: int = Field(ge=1, le=15)
    attack_rating: int = Field(ge=0, le=20)
    trace_speed: float = Field(default=1.0, ge=0.5, le=3.0)
    state: ICEState = Field(default=ICEState.INACTIVE)
    trace_progress: float = Field(default=0.0, ge=0.0, le=100.0)

    def __init__(self, **data):
        if "max_health" not in data:
            data["max_health"] = data.get("health", 50)
        super().__init__(**data)

    def take_damage(self, damage: int) -> bool:
        self.health = max(0, self.health - damage)
        if self.health == 0:
            self.state = ICEState.DISABLED
            return True
        return False

    def detect_intrusion(self, stealth_rating: int) -> bool:
        detection_chance = min(
            0.95, max(0.05, (self.detection_rating - stealth_rating) * 0.1 + 0.3)
        )
        detected = random.random() < detection_chance

        if detected and self.state == ICEState.INACTIVE:
            self.state = ICEState.SCANNING
        elif detected and self.state == ICEState.SCANNING:
            self.state = ICEState.ALERTED
        elif detected and self.state == ICEState.ALERTED:
            self.state = ICEState.ATTACKING

        return detected

    def update_trace(self, time_delta: float) -> float:
        if self.state in [ICEState.ALERTED, ICEState.ATTACKING]:
            self.trace_progress = min(
                100.0, self.trace_progress + (self.trace_speed * time_delta)
            )
        return self.trace_progress

    def get_response(self) -> ICEResponse:
        if self.state == ICEState.DISABLED:
            return ICEResponse.NONE
        elif self.state == ICEState.SCANNING:
            return ICEResponse.TRACE_STARTED
        elif self.state == ICEState.ALERTED:
            return ICEResponse.ACCESS_BLOCKED
        elif self.state == ICEState.ATTACKING:
            if self.trace_progress >= 100.0:
                return ICEResponse.SYSTEM_LOCKOUT
            else:
                return ICEResponse.DAMAGE_DEALT
        return ICEResponse.NONE

    def calculate_damage(self) -> int:
        if self.state != ICEState.ATTACKING:
            return 0

        base_damage = self.attack_rating * 2
        variance = random.randint(-5, 5)
        return max(1, base_damage + variance)

    def reset(self):
        self.state = ICEState.INACTIVE
        self.trace_progress = 0.0
        self.health = self.max_health


class NetworkNode(BaseModel):
    node_id: str
    name: str
    description: str
    ice_nodes: List[ICENode] = Field(default_factory=list)
    data_value: int = Field(default=0, ge=0)
    access_difficulty: int = Field(default=5, ge=1, le=20)
    is_compromised: bool = Field(default=False)
    daemon_programs: List[str] = Field(default_factory=list)

    def add_ice(self, ice_node: ICENode):
        self.ice_nodes.append(ice_node)

    def get_active_ice(self) -> List[ICENode]:
        return [ice for ice in self.ice_nodes if ice.state != ICEState.DISABLED]

    def get_total_detection_rating(self) -> int:
        active_ice = self.get_active_ice()
        if not active_ice:
            return 1
        return sum(ice.detection_rating for ice in active_ice)

    def is_fully_compromised(self) -> bool:
        return self.is_compromised and len(self.get_active_ice()) == 0


class ICESystem(BaseModel):
    network_nodes: Dict[str, NetworkNode] = Field(default_factory=dict)
    global_alert_level: int = Field(default=0, ge=0, le=10)
    trace_countdown: float = Field(default=0.0, ge=0.0)
    netrunner_detected: bool = Field(default=False)

    def add_network_node(self, node: NetworkNode):
        self.network_nodes[node.node_id] = node

    def attempt_access(
        self, node_id: str, stealth_rating: int
    ) -> tuple[bool, List[str]]:
        if node_id not in self.network_nodes:
            return False, ["Node not found"]

        node = self.network_nodes[node_id]
        messages = []

        detected = False
        for ice in node.ice_nodes:
            if ice.detect_intrusion(stealth_rating):
                detected = True
                response = ice.get_response()

                if response == ICEResponse.TRACE_STARTED:
                    messages.append(f"{ice.name} begins scanning for intrusion")
                    self.netrunner_detected = True
                elif response == ICEResponse.ACCESS_BLOCKED:
                    messages.append(f"{ice.name} blocks access attempt")
                elif response == ICEResponse.DAMAGE_DEALT:
                    damage = ice.calculate_damage()
                    messages.append(f"{ice.name} deals {damage} ICE damage")
                elif response == ICEResponse.SYSTEM_LOCKOUT:
                    messages.append(f"{ice.name} initiates system lockout!")
                    self.global_alert_level = 10

        if detected:
            self.global_alert_level = min(10, self.global_alert_level + 1)

        access_granted = not detected or node.is_compromised
        if access_granted and not node.is_compromised:
            node.is_compromised = True
            messages.append(f"Access granted to {node.name}")

        return access_granted, messages

    def attack_ice(
        self, node_id: str, ice_index: int, damage: int
    ) -> tuple[bool, List[str]]:
        if node_id not in self.network_nodes:
            return False, ["Node not found"]

        node = self.network_nodes[node_id]
        if ice_index >= len(node.ice_nodes):
            return False, ["ICE not found"]

        ice = node.ice_nodes[ice_index]
        messages = []

        if ice.state == ICEState.DISABLED:
            return False, ["ICE already disabled"]

        destroyed = ice.take_damage(damage)
        messages.append(f"Attack deals {damage} damage to {ice.name}")

        if destroyed:
            messages.append(f"{ice.name} disabled!")
        else:
            messages.append(f"{ice.name} health: {ice.health}/{ice.max_health}")

        return True, messages

    def update_system(self, time_delta: float) -> List[str]:
        messages = []

        for node in self.network_nodes.values():
            for ice in node.ice_nodes:
                old_trace = ice.trace_progress
                new_trace = ice.update_trace(time_delta)

                if old_trace < 50.0 <= new_trace:
                    messages.append(f"{ice.name} trace at 50%")
                elif old_trace < 100.0 <= new_trace:
                    messages.append(f"{ice.name} trace completed!")
                    self.global_alert_level = 10

        if self.global_alert_level > 0:
            self.global_alert_level = max(
                0, int(self.global_alert_level - (time_delta * 0.1))
            )

        return messages

    def get_system_status(self) -> Dict:
        total_ice = sum(len(node.ice_nodes) for node in self.network_nodes.values())
        disabled_ice = sum(
            len([ice for ice in node.ice_nodes if ice.state == ICEState.DISABLED])
            for node in self.network_nodes.values()
        )
        compromised_nodes = sum(
            1 for node in self.network_nodes.values() if node.is_compromised
        )

        return {
            "global_alert_level": self.global_alert_level,
            "netrunner_detected": self.netrunner_detected,
            "total_nodes": len(self.network_nodes),
            "compromised_nodes": compromised_nodes,
            "total_ice": total_ice,
            "disabled_ice": disabled_ice,
            "active_traces": sum(
                1
                for node in self.network_nodes.values()
                for ice in node.ice_nodes
                if ice.trace_progress > 0 and ice.state != ICEState.DISABLED
            ),
        }


ICE_TEMPLATES: Dict[ICEType, Dict] = {
    ICEType.BASIC_ICE: {
        "name": "Basic ICE",
        "description": "Standard network protection",
        "health": 30,
        "detection_rating": 3,
        "attack_rating": 2,
        "trace_speed": 1.0,
    },
    ICEType.AGGRESSIVE_ICE: {
        "name": "Aggressive ICE",
        "description": "Attacks intruders on detection",
        "health": 50,
        "detection_rating": 5,
        "attack_rating": 6,
        "trace_speed": 1.5,
    },
    ICEType.TRACKER_ICE: {
        "name": "Tracker ICE",
        "description": "Specializes in tracing netrunners",
        "health": 25,
        "detection_rating": 8,
        "attack_rating": 1,
        "trace_speed": 3.0,
    },
    ICEType.KILLER_ICE: {
        "name": "Killer ICE",
        "description": "Lethal protection for high-value systems",
        "health": 80,
        "detection_rating": 7,
        "attack_rating": 12,
        "trace_speed": 2.0,
    },
    ICEType.BARRIER_ICE: {
        "name": "Barrier ICE",
        "description": "Blocks access but doesn't attack",
        "health": 100,
        "detection_rating": 4,
        "attack_rating": 0,
        "trace_speed": 0.5,
    },
    ICEType.ADAPTIVE_ICE: {
        "name": "Adaptive ICE",
        "description": "Learns and adapts to intrusion attempts",
        "health": 60,
        "detection_rating": 6,
        "attack_rating": 8,
        "trace_speed": 2.5,
    },
}


def create_ice_node(ice_type: ICEType, level: int) -> ICENode:
    template = ICE_TEMPLATES[ice_type]

    level_multiplier = 1.0 + (level - 1) * 0.2

    return ICENode(
        ice_type=ice_type,
        name=template["name"],
        description=template["description"],
        level=level,
        health=int(template["health"] * level_multiplier),
        detection_rating=min(15, int(template["detection_rating"] * level_multiplier)),
        attack_rating=min(20, int(template["attack_rating"] * level_multiplier)),
        trace_speed=template["trace_speed"],
    )
