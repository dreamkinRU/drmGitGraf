"""Conditional forecasts, recovery and observed timing; no execution."""
from dataclasses import dataclass
from datetime import datetime
import math
from .flow import next_step, Signal, forecast_requests
from .dependency_graph import plan_rollup

@dataclass(frozen=True)
class Forecast:
    depth: int
    conditions: tuple
    waves: tuple
    route: str
    publication_allowed: bool = False

def forecast(evidence, changes, depth):
    requests = forecast_requests(depth)
    route = next_step(evidence)
    rollup = plan_rollup(changes)
    conditions = ('refresh exact HEAD and sources', 'explicit host authorization',
                  'all mandatory CI checks on exact HEAD', 'atomic expected_sha, force=false')
    if rollup.requires_review:
        conditions += ('reconcile shared paths and uncertainties',)
    if route.signal != Signal.PASSED:
        conditions += (route.description,)
    return tuple(Forecast(i, conditions, rollup.waves[:i], route.action.value)
                 for i in range(1, len(requests)+1))

@dataclass(frozen=True)
class Timing:
    queue_seconds: float
    runner_seconds: float
    test_seconds: float

def observed_timing(created, started, completed, test_seconds):
    def parse(value):
        dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
        if dt.tzinfo is None:
            raise ValueError('timezone required')
        return dt
    a,b,c = map(parse,(created,started,completed))
    queue, runner = (b-a).total_seconds(), (c-b).total_seconds()
    if (type(test_seconds) not in (int,float) or not math.isfinite(test_seconds)
            or not 0 <= test_seconds <= runner or queue < 0 or runner < 0):
        raise ValueError('inconsistent observed timing')
    return Timing(queue,runner,float(test_seconds))
