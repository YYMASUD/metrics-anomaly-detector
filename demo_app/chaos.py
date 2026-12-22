"""Chaos / failure injection endpoints with ground truth recording."""

import time
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import Enum

from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/chaos")

ACTIVE: dict[str, dict] = {}
GROUND_TRUTH: list[dict] = []


class Scenario(str, Enum):
    latency_spike = "latency_spike"
    error_burst = "error_burst"
    memory_leak = "memory_leak"
    cpu_saturation = "cpu_saturation"
    traffic_drop = "traffic_drop"
    pool_exhaustion = "pool_exhaustion"
    metric_silence = "metric_silence"
    bad_deploy = "bad_deploy"


@dataclass
class ScenarioState:
    scenario: str
    started_at: float
    ended_at: float | None = None
    active: bool = False


scenarios: dict[str, ScenarioState] = {
    name: ScenarioState(scenario=name, started_at=0, active=False)
    for name in Scenario.__members__.values()
}


def _now() -> datetime:
    return datetime.now(UTC)


def _record_ground_truth(scenario: str, started_at: datetime, ended_at: datetime | None = None) -> None:
    entry = {
        "scenario": scenario,
        "started_at": started_at.isoformat(),
        "ended_at": ended_at.isoformat() if ended_at else None,
        "active": ended_at is None,
    }
    # replace existing entry for same scenario if still active
    GROUND_TRUTH[:] = [e for e in GROUND_TRUTH if e["scenario"] != scenario]
    GROUND_TRUTH.append(entry)


@router.get("/status")
def chaos_status():
    return {
        name: {
            "active": s.active,
            "started_at": s.started_at,
            "ended_at": s.ended_at,
        }
        for name, s in scenarios.items()
    }


@router.post("/{scenario}/on")
async def chaos_on(scenario: str):
    if scenario not in scenarios:
        raise HTTPException(status_code=404, detail=f"Unknown scenario: {scenario}")
    if scenarios[scenario].active:
        return {"scenario": scenario, "active": True, "message": "already running"}

    scenarios[scenario] = ScenarioState(
        scenario=scenario, started_at=time.time(), active=True
    )
    _record_ground_truth(scenario, _now())
    return {"scenario": scenario, "active": True, "started_at": scenarios[scenario].started_at}


@router.post("/{scenario}/off")
def chaos_off(scenario: str):
    if scenario not in scenarios:
        raise HTTPException(status_code=404, detail=f"Unknown scenario: {scenario}")
    s = scenarios[scenario]
    if not s.active:
        return {"scenario": scenario, "active": False, "message": "not running"}

    s.active = False
    s.ended_at = time.time()
    _record_ground_truth(scenario, _now(), _now())
    return {"scenario": scenario, "active": False, "ended_at": s.ended_at}


@router.get("/ground-truth")
def chaos_ground_truth():
    return GROUND_TRUTH


def active_scenarios() -> list[str]:
    return [name for name, s in scenarios.items() if s.active]


__all__ = ["GROUND_TRUTH", "active_scenarios", "router", "scenarios"]