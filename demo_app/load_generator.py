"""Load generator producing realistic traffic with daily/weekly seasonality.

Time acceleration:
- TIME_ACCELERATION controls how fast simulated time moves relative to real time.
- acceleration=1.0: 1 real second = 1 simulated second (real-time).
- acceleration=24.0: 1 real hour = 1 simulated day (a full daily cycle in 1 hour).
- acceleration=168.0: 1 real hour = 1 simulated week.
The generator computes "simulated hour of day" and "simulated day of week" from
wall-clock time multiplied by the acceleration factor. This means the same
seasonal pattern repeats faster, allowing detectors to learn seasonality quickly
in a demo. Detectors must be configured with the same acceleration assumption
(or trained on data at the accelerated rate) for expected bands to align.
"""

from __future__ import annotations

import asyncio
import math
import os
import random
import time
from dataclasses import dataclass

import httpx


@dataclass
class LoadConfig:
    base_url: str = "http://localhost:8000"
    base_rps: float = 5.0
    acceleration: float = 1.0  # 1.0 = real time; 24 = 1 real hour = 1 sim day
    jitter: float = 0.1


class LoadGenerator:
    """Generates HTTP traffic with daily/weekly patterns and random noise."""

    def __init__(self, config: LoadConfig) -> None:
        self.config = config
        self._running = False
        self._client: httpx.AsyncClient | None = None

    def _simulated_time(self) -> float:
        """Return simulated timestamp (seconds since epoch) scaled by acceleration."""
        return time.time() * self.config.acceleration

    def _hour_of_day(self) -> float:
        """Simulated hour of day in [0, 24)."""
        sim_seconds = self._simulated_time()
        return (sim_seconds / 3600.0) % 24.0

    def _day_of_week(self) -> int:
        """Simulated day of week: 0=Monday ... 6=Sunday."""
        sim_seconds = self._simulated_time()
        return int(sim_seconds / 86400.0) % 7

    def traffic_multiplier(self) -> float:
        """Compute multiplier from daily cycle, weekly cycle, and noise.

        - Daily: sinusoid peaking around 14:00, trough around 02:00.
        - Weekly: weekends ~30% lower.
        - Noise: uniform +/- jitter.
        """
        hour = self._hour_of_day()
        day = self._day_of_week()

        # Daily cycle: peak at 14:00, low at 02:00
        daily = 0.25 + 0.75 * (0.5 + 0.5 * math.sin((hour - 8) * math.pi / 12))
        daily = max(0.05, daily)

        # Weekly cycle: lower on Sat/Sun
        weekly = 0.7 if day >= 5 else 1.0

        noise = 1.0 + random.uniform(-self.config.jitter, self.config.jitter)
        return max(0.05, daily * weekly * noise)

    async def _pick_endpoint(self) -> tuple[str, str]:
        """Pick an endpoint and method weighted by typical traffic mix."""
        r = random.random()
        if r < 0.35:
            return "GET", "/products"
        if r < 0.60:
            return "GET", "/cart"
        if r < 0.80:
            return "POST", "/checkout"
        if r < 0.95:
            return "GET", "/login"
        return "GET", "/health"

    async def _do_request(self) -> None:
        if self._client is None:
            return
        method, path = await self._pick_endpoint()
        url = f"{self.config.base_url}{path}"
        try:
            if method == "GET":
                await self._client.get(url, timeout=5.0)
            else:
                await self._client.post(url, timeout=5.0)
        except Exception:
            # Load generator should not crash on transient errors
            pass

    async def run(self) -> None:
        """Run continuously, emitting requests at rate modulated by seasonality."""
        self._running = True
        async with httpx.AsyncClient() as client:
            self._client = client
            while self._running:
                mult = self.traffic_multiplier()
                rps = max(0.1, self.config.base_rps * mult)
                interval = 1.0 / rps
                await self._do_request()
                # small sleep with jitter to avoid thundering herd
                await asyncio.sleep(interval * random.uniform(0.8, 1.2))

    def stop(self) -> None:
        self._running = False


async def main() -> None:
    config = LoadConfig(
        base_url=os.getenv("TARGET_URL", "http://localhost:8000"),
        base_rps=float(os.getenv("BASE_RPS", "5")),
        acceleration=float(os.getenv("TIME_ACCELERATION", "1")),
    )
    gen = LoadGenerator(config)
    print(
        f"Load generator starting: base_url={config.base_url} "
        f"base_rps={config.base_rps} acceleration={config.acceleration}x"
    )
    await gen.run()


if __name__ == "__main__":
    asyncio.run(main())