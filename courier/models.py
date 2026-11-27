"""Domain objects."""
from __future__ import annotations
from dataclasses import dataclass
from .graph import RoadNetwork

PRIORITY_NAME = {1: "standard", 2: "priority", 3: "express"}
PRIORITY_VALUE = {1: 10, 2: 25, 3: 60}  # knapsack profit per priority class


@dataclass(frozen=True)
class Parcel:
    id: str
    dest: int           # node id in the road network
    weight: float       # kg
    volume: float       # litres
    priority: int = 1   # 1 standard, 2 priority, 3 express
    deadline: float = 480.0  # minutes after dispatch

    @property
    def value(self) -> float:
        return float(PRIORITY_VALUE[self.priority])


@dataclass(frozen=True)
class Vehicle:
    id: str
    max_weight: float   # kg
    max_volume: float   # litres


@dataclass
class Problem:
    network: RoadNetwork
    depot: int
    parcels: list[Parcel]
    vehicles: list[Vehicle]
    speed_kmh: float = 30.0
    service_min: float = 4.0
