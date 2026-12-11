"""Explicitly synthetic CI comparison; real execution time is measured elsewhere.

Assumptions: each change is individually preflighted in both modes; cheap
failures are fixed before CI; one full run discovers all late defects in a
rollup by default (optimistic). Increase late_detection_rounds to model
    repeated debugging CI. No GitHub workflow is dispatched.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class SimulatedChange:
    key: str
    defect: str = 'none'  # none / early / late
    prediction: str = 'none'
    preflight_seconds: float = 2.0
    fix_seconds: float = 10.0

    def __post_init__(self):
        if not self.key or self.defect not in ('none', 'early', 'late') or self.prediction not in ('none', 'early', 'late'):
            raise ValueError('invalid change or scenario')
        if self.preflight_seconds < 0 or self.fix_seconds < 0:
            raise ValueError('negative cost')


@dataclass(frozen=True)
class ModeResult:
    mode: str
    preflights: int
    full_ci_runs: int
    repairs: int
    prediction_misses: int
    modeled_seconds: float


def compare_modes(changes: tuple[SimulatedChange, ...], ci_seconds: float,
                  misprediction_seconds: float = 3.0,
                  late_detection_rounds: int = 1) -> tuple[ModeResult, ModeResult]:
    if ci_seconds <= 0 or misprediction_seconds < 0 or type(late_detection_rounds) is not int or late_detection_rounds < 1:
        raise ValueError('invalid cost')
    if len({c.key for c in changes}) != len(changes):
        raise ValueError('duplicate synthetic key')
    repairs = sum(c.defect != 'none' for c in changes)
    late = sum(c.defect == 'late' for c in changes)
    misses = sum(c.defect != c.prediction for c in changes)
    common = sum(c.preflight_seconds + (c.fix_seconds if c.defect != 'none' else 0) for c in changes)
    seq_runs = len(changes) + late
    roll_runs = (1 + min(late, late_detection_rounds)) if changes else 0
    sequential = ModeResult('sequential', len(changes), seq_runs, repairs, 0, common + seq_runs * ci_seconds)
    rollup = ModeResult('rollup', len(changes), roll_runs, repairs, misses,
                        common + roll_runs * ci_seconds + misses * misprediction_seconds)
    return sequential, rollup
