"""Alert manager: grouping, duration rule, cooldown, severity, maintenance, deploy correlation."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

from alerts.slack import SlackClient
from detector.types import AnomalyCandidate

logger = logging.getLogger(__name__)


@dataclass
class IncidentKey:
    """Key identifying an incident: service + metric + direction."""

    service: str
    metric: str
    direction: str


@dataclass
class Incident:
    """Aggregated incident of anomalies grouped by service/metric/direction."""

    key: IncidentKey
    first_seen: datetime
    last_seen: datetime
    anomalies: list[AnomalyCandidate] = field(default_factory=list)
    severity: str = "info"
    cooldown_until: datetime | None = None
    maintenance: bool = False

    @property
    def duration_seconds(self) -> float:
        return (self.last_seen - self.first_seen).total_seconds()


class AlertManager:
    """Applies duration rule, groups anomalies, enforces cooldown/severity/deploy correlation."""

    def __init__(
        self,
        duration_m: int = 3,
        duration_n: int = 5,
        min_effect_size: float = 0.5,
        cooldown_seconds: int = 300,
        deploy_correlation_window_minutes: int = 10,
        slack: SlackClient | None = None,
        maintenance_windows: list[tuple[datetime, datetime]] | None = None,
    ) -> None:
        self.duration_m = duration_m
        self.duration_n = duration_n
        self.min_effect_size = min_effect_size
        self.cooldown_seconds = cooldown_seconds
        self.deploy_correlation_window_minutes = deploy_correlation_window_minutes
        self.slack = slack
        self.maintenance_windows = maintenance_windows or []
        self._incidents: dict[tuple, Incident] = {}
        self._recent_deployments: list[datetime] = []

    def _maintenance_active(self, now: datetime) -> bool:
        """Check if current time is inside a maintenance window."""
        for start, end in self.maintenance_windows:
            if start <= now <= end:
                return True
        return False

    def _deploy_correlation(self, incident: Incident) -> bool:
        """Check if a deployment marker is within the correlation window."""
        for dep in self._recent_deployments:
            if (
                incident.first_seen - timedelta(minutes=self.deploy_correlation_window_minutes)
                <= dep
                <= incident.last_seen + timedelta(minutes=self.deploy_correlation_window_minutes)
            ):
                return True
        return False

    def process(self, candidates: list[AnomalyCandidate]) -> list[Incident]:
        """Process anomaly candidates; return incidents that should be alerted.

        Applies:
        - minimum effect size filter
        - duration rule (M of last N points must be anomalous)
        - grouping by (service, metric, direction)
        - cooldown
        - maintenance windows
        - deployment correlation
        """
        now = datetime.now(UTC)
        # Normalize timestamps to timezone-aware UTC
        for cand in candidates:
            ts = cand.timestamp
            if ts.tzinfo is None:
                cand.timestamp = ts.replace(tzinfo=UTC)
            else:
                cand.timestamp = ts.astimezone(UTC)

        # Filter by minimum effect size (score threshold)
        filtered = [c for c in candidates if c.score >= self.min_effect_size]
        if not filtered:
            return []

        alerts: list[Incident] = []

        # Group by (service, metric, direction)
        groups: dict[tuple, list[AnomalyCandidate]] = {}
        for cand in filtered:
            direction = cand.detector_name  # fallback; detectors set direction if available
            key = (cand.service, cand.metric, direction)
            groups.setdefault(key, []).append(cand)

        for key, group in groups.items():
            incident = self._incidents.get(key)
            now_ts = datetime.now(UTC)
            if incident is None:
                # new incident
                incident = Incident(
                    key=IncidentKey(key[0], key[1], key[2]),
                    first_seen=now_ts,
                    last_seen=now_ts,
                )
                self._incidents[key] = incident
            else:
                # update last_seen; check duration rule
                if len(incident.anomalies) + len(group) > 0:
                    incident.last_seen = max(incident.last_seen, now_ts)

            # Add new anomalies not already recorded
            existing_keys = {a.timestamp for a in incident.anomalies}
            new_cands = [c for c in group if c.timestamp not in existing_keys]
            incident.anomalies.extend(new_cands)

            # Duration rule: must have M of last N points anomalous
            window = incident.anomalies[-self.duration_n:]
            if len(window) >= self.duration_m and len(new_cands) > 0:
                # cooldown
                if (
                    incident.cooldown_until is None
                    or now_ts > incident.cooldown_until
                ):
                    if self._maintenance_active(now_ts):
                        incident.maintenance = True
                        logger.debug(
                            "Maintenance window active, suppressing alert for %s",
                            key,
                        )
                        continue
                    if self._deploy_correlation(incident):
                        logger.debug(
                            "Deployment correlation for %s, still alerting (context included)",
                            key,
                        )
                    # escalate severity based on score
                    max_score = max(c.score for c in incident.anomalies)
                    severity = self._severity_for_score(max_score)
                    incident.severity = severity
                    alerts.append(incident)
                    incident.cooldown_until = now_ts + timedelta(seconds=self.cooldown_seconds)

        return alerts

    def _severity_for_score(self, score: float) -> str:
        """Map anomaly score to severity level."""
        if score >= 10:
            return "critical"
        if score >= 5:
            return "high"
        if score >= 3:
            return "medium"
        return "low"

    def record_deployment(self, deployed_at: datetime) -> None:
        """Record a deployment marker for correlation."""
        self._recent_deployments.append(deployed_at)

    def send_alerts(self, incidents: list[Incident]) -> None:
        """Send alerts for incidents (Slack or console fallback)."""
        if not incidents:
            return
        if self.slack is not None:
            self.slack.send_incidents(incidents)
        else:
            logger.info(
                "[CONSOLE] %d incident(s): %s",
                len(incidents),
                [(i.key.service, i.key.metric, i.severity) for i in incidents],
            )