from enum import Enum
from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class QuickhackType(Enum):
    BREACH_PROTOCOL = "breach_protocol"
    PING = "ping"
    OVERHEAT = "overheat"
    CONTAGION = "contagion"
    SHORT_CIRCUIT = "short_circuit"
    SYNAPSE_BURNOUT = "synapse_burnout"
    REBOOT_OPTICS = "reboot_optics"
    WEAPON_GLITCH = "weapon_glitch"


class DamageType(Enum):
    THERMAL = "thermal"
    ELECTRICAL = "electrical"
    PSYCHOLOGICAL = "psychological"
    SYSTEM = "system"


class TargetType(Enum):
    SINGLE_ENEMY = "single_enemy"
    MULTIPLE_ENEMIES = "multiple_enemies"
    DEVICE = "device"
    NETWORK = "network"


class QuickhackEffect(BaseModel):
    damage: int = Field(default=0, ge=0)
    damage_type: Optional[DamageType] = None
    duration: int = Field(default=0, ge=0)
    spread_chance: float = Field(default=0.0, ge=0.0, le=1.0)
    disable_duration: int = Field(default=0, ge=0)


class Quickhack(BaseModel):
    type: QuickhackType
    name: str
    description: str
    ram_cost: int = Field(ge=1, le=20)
    cooldown: float = Field(ge=0.0)
    target_type: TargetType
    required_skill_level: int = Field(default=1, ge=1, le=20)
    effects: QuickhackEffect
    upload_time: float = Field(default=1.0, ge=0.5)

    def calculate_effectiveness(
        self, intelligence: int, quickhacking_skill: int
    ) -> float:
        base_effectiveness = (intelligence * 0.1) + (quickhacking_skill * 0.05)
        return min(base_effectiveness, 2.0)

    def get_scaled_damage(self, intelligence: int, quickhacking_skill: int) -> int:
        effectiveness = self.calculate_effectiveness(intelligence, quickhacking_skill)
        return int(self.effects.damage * effectiveness)

    def get_scaled_duration(self, intelligence: int, quickhacking_skill: int) -> int:
        effectiveness = self.calculate_effectiveness(intelligence, quickhacking_skill)
        return int(self.effects.duration * effectiveness)


class QuickhackResult(BaseModel):
    success: bool
    damage_dealt: int = Field(default=0)
    effect_duration: int = Field(default=0)
    target_disabled: bool = Field(default=False)
    spread_to_targets: List[str] = Field(default_factory=list)
    ram_consumed: int
    message: str


class RAMSystem(BaseModel):
    max_ram: int = Field(ge=4, le=20)
    current_ram: int
    recovery_rate: float = Field(default=1.0, ge=0.5, le=3.0)

    def __init__(self, intelligence: int, **data):
        max_ram = min(4 + intelligence, 20)
        data["max_ram"] = max_ram
        data["current_ram"] = data.get("current_ram", max_ram)
        super().__init__(**data)

    def can_execute_quickhack(self, quickhack: Quickhack) -> bool:
        return self.current_ram >= quickhack.ram_cost

    def consume_ram(self, amount: int) -> bool:
        if self.current_ram >= amount:
            self.current_ram -= amount
            return True
        return False

    def recover_ram(self, amount: Optional[int] = None) -> int:
        if amount is None:
            amount = int(self.recovery_rate)

        old_ram = self.current_ram
        self.current_ram = min(self.current_ram + amount, self.max_ram)
        return self.current_ram - old_ram

    def get_ram_percentage(self) -> float:
        return (self.current_ram / self.max_ram) * 100


QUICKHACK_CATALOG: Dict[QuickhackType, Quickhack] = {
    QuickhackType.PING: Quickhack(
        type=QuickhackType.PING,
        name="Ping",
        description="Reveals enemy locations and weaknesses",
        ram_cost=1,
        cooldown=2.0,
        target_type=TargetType.SINGLE_ENEMY,
        required_skill_level=1,
        effects=QuickhackEffect(duration=30),
        upload_time=0.5,
    ),
    QuickhackType.OVERHEAT: Quickhack(
        type=QuickhackType.OVERHEAT,
        name="Overheat",
        description="Causes thermal damage over time",
        ram_cost=3,
        cooldown=8.0,
        target_type=TargetType.SINGLE_ENEMY,
        required_skill_level=3,
        effects=QuickhackEffect(damage=25, damage_type=DamageType.THERMAL, duration=10),
        upload_time=1.5,
    ),
    QuickhackType.CONTAGION: Quickhack(
        type=QuickhackType.CONTAGION,
        name="Contagion",
        description="Poison damage that spreads to nearby enemies",
        ram_cost=6,
        cooldown=15.0,
        target_type=TargetType.MULTIPLE_ENEMIES,
        required_skill_level=8,
        effects=QuickhackEffect(
            damage=20,
            damage_type=DamageType.PSYCHOLOGICAL,
            duration=15,
            spread_chance=0.7,
        ),
        upload_time=2.5,
    ),
    QuickhackType.SHORT_CIRCUIT: Quickhack(
        type=QuickhackType.SHORT_CIRCUIT,
        name="Short Circuit",
        description="High electrical damage, can instantly defeat weakened enemies",
        ram_cost=8,
        cooldown=20.0,
        target_type=TargetType.SINGLE_ENEMY,
        required_skill_level=12,
        effects=QuickhackEffect(damage=80, damage_type=DamageType.ELECTRICAL),
        upload_time=3.0,
    ),
    QuickhackType.BREACH_PROTOCOL: Quickhack(
        type=QuickhackType.BREACH_PROTOCOL,
        name="Breach Protocol",
        description="Access network systems and daemons",
        ram_cost=2,
        cooldown=5.0,
        target_type=TargetType.DEVICE,
        required_skill_level=1,
        effects=QuickhackEffect(),
        upload_time=4.0,
    ),
    QuickhackType.REBOOT_OPTICS: Quickhack(
        type=QuickhackType.REBOOT_OPTICS,
        name="Reboot Optics",
        description="Temporarily blinds the target",
        ram_cost=4,
        cooldown=12.0,
        target_type=TargetType.SINGLE_ENEMY,
        required_skill_level=5,
        effects=QuickhackEffect(disable_duration=8, damage_type=DamageType.SYSTEM),
        upload_time=2.0,
    ),
    QuickhackType.WEAPON_GLITCH: Quickhack(
        type=QuickhackType.WEAPON_GLITCH,
        name="Weapon Glitch",
        description="Causes enemy weapons to malfunction",
        ram_cost=5,
        cooldown=18.0,
        target_type=TargetType.SINGLE_ENEMY,
        required_skill_level=7,
        effects=QuickhackEffect(disable_duration=12, damage_type=DamageType.SYSTEM),
        upload_time=2.0,
    ),
    QuickhackType.SYNAPSE_BURNOUT: Quickhack(
        type=QuickhackType.SYNAPSE_BURNOUT,
        name="Synapse Burnout",
        description="Ultimate quickhack causing massive psychological damage",
        ram_cost=15,
        cooldown=45.0,
        target_type=TargetType.SINGLE_ENEMY,
        required_skill_level=18,
        effects=QuickhackEffect(
            damage=150, damage_type=DamageType.PSYCHOLOGICAL, duration=5
        ),
        upload_time=4.0,
    ),
}


class QuickhackCatalog:
    @staticmethod
    def get_quickhack(quickhack_type: QuickhackType) -> Optional[Quickhack]:
        return QUICKHACK_CATALOG.get(quickhack_type)

    @staticmethod
    def get_available_quickhacks(skill_level: int) -> List[Quickhack]:
        return [
            quickhack
            for quickhack in QUICKHACK_CATALOG.values()
            if quickhack.required_skill_level <= skill_level
        ]

    @staticmethod
    def get_all_quickhacks() -> Dict[QuickhackType, Quickhack]:
        return QUICKHACK_CATALOG.copy()
