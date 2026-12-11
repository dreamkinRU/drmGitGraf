"""Deterministic CI duration accounting from verified GitHub metadata/logs."""
from dataclasses import dataclass
from datetime import datetime
import re

_RUN = re.compile(r'^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z) ##\[group\]Run (.+?)\r?$')


def parse_time(value: str) -> datetime:
    if type(value) is not str or not value.endswith('Z'):
        raise ValueError('UTC timestamp required')
    return datetime.fromisoformat(value.replace('Z', '+00:00'))


@dataclass(frozen=True)
class RunTiming:
    queued_seconds: float
    elapsed_seconds: float
    total_seconds: float


def run_timing(created_at: str, started_at: str, updated_at: str) -> RunTiming:
    created = parse_time(created_at)
    started = parse_time(started_at)
    updated = parse_time(updated_at)
    if created > started or started > updated:
        raise ValueError('out-of-order GitHub timestamps')
    return RunTiming((started-created).total_seconds(), (updated-started).total_seconds(), (updated-created).total_seconds())


@dataclass(frozen=True)
class LogSpan:
    command: str
    estimated_seconds: float


def estimate_log_spans(log: str) -> tuple[LogSpan, ...]:
    """Approximate spans between step starts (include inter-step overhead).

    This is NOT a precise step timer; the last command is unmeasured.
    """
    points = []
    for line in log.splitlines():
        match = _RUN.match(line)
        if match:
            points.append((parse_time(match.group(1)), match.group(2)))
    if any(b[0] < a[0] for a, b in zip(points, points[1:])):
        raise ValueError('out-of-order log starts')
    return tuple(LogSpan(a[1], (b[0]-a[0]).total_seconds()) for a, b in zip(points, points[1:]))
