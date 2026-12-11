"""Reproducible *offline* experiment. Never dispatches GitHub CI.

Usage: python -m benchmarks.run_experiment
"""
import json
import platform
import statistics
from time import perf_counter
from drmgitgraf.dependency_graph import Change, plan_rollup
from drmgitgraf.experiment import SimulatedChange, compare_modes


def graph_case(n: int) -> tuple[Change, ...]:
    changes = []
    for i in range(n):
        path = f'src/modules/p{i:04d}.py'
        if i and i % 17 == 0:
            path = f'src/modules/p{i-1:04d}.py'
        requires = (f'c{i - 1}',) if i and i % 7 == 0 else ()
        changes.append(Change(f'c{i}', (path,), requires))
    return tuple(changes)


def timed_plan(changes, repetitions=3):
    values = []
    for _ in range(repetitions):
        start = perf_counter()
        plan = plan_rollup(changes)
        values.append((perf_counter() - start) * 1000)
    assert len(plan.order) == len(changes)
    return {'size': len(changes), 'median_ms': round(statistics.median(values), 3),
            'min_ms': round(min(values), 3), 'max_ms': round(max(values), 3),
            'waves': len(plan.waves), 'conflicts': len(plan.shared_paths)}


def compare_planning_wall_time(n: int):
    """Real CPU wall time for the SAME final graph, not real CI runtime.

    Sequential: re-plan after every observed change prefix.
    Rollup: make one final plan. Both produce the identical final Rollup.
    """
    changes = graph_case(n)
    start = perf_counter()
    for i in range(1, n + 1):
        sequential_last = plan_rollup(changes[:i])
    sequential_ms = (perf_counter() - start) * 1000
    start = perf_counter()
    batched_final = plan_rollup(changes)
    batch_ms = (perf_counter() - start) * 1000
    assert sequential_last == batched_final
    return {'size': n, 'sequential_incremental_ms': round(sequential_ms, 3),
            'one_final_rollup_ms': round(batch_ms, 3),
            'speedup': round(sequential_ms / batch_ms, 2) if batch_ms else None,
            'same_final_graph': True,
            'scope': 'python DAG re-planning only, no source changes or CI'}


def baseline_case(name, defects, ci_seconds=176, misprediction_seconds=3, rounds=1):
    changes = tuple(SimulatedChange(f'c{i}', d, 'none') for i, d in enumerate(defects))
    seq, roll = compare_modes(changes, ci_seconds, misprediction_seconds, rounds)
    return {'scenario': name, 'changes': len(changes), 'late_detection_rounds': rounds,
            'sequential': seq.__dict__, 'rollup': roll.__dict__,
            'modeled_saved_seconds': round(seq.modeled_seconds - roll.modeled_seconds, 3)}


def run():
    return {'kind': 'OFFLINE_SYNTHETIC_NOT_REAL_CI', 'python': platform.python_version(),
            'platform': platform.platform(), 'graph_benchmarks': [timed_plan(graph_case(n)) for n in (10, 100, 1000)],
            'planning_strategy_benchmarks': [compare_planning_wall_time(n) for n in (10, 100, 1000)],
            'assumptions': {'full_ci_seconds': 176, 'source': 'drmLLMstudio Desktop run 48822976933: total GitHub elapsed, single historical run',
                            'preflight_seconds_per_change': 2, 'fix_seconds_per_defect': 10,
                            'prediction_miss_cost_seconds': 3,
                            'full_ci': 'NOT RUN; only virtual scenario accounting',
                            'late_failure_detection': 'all discovered in one CI by default (optimistic); pessimistic rounds separately modeled'},
            'comparisons': [
                baseline_case('four clean changes', ('none',)*4),
                baseline_case('two early errors', ('early', 'early', 'none', 'none')),
                baseline_case('one late error', ('none', 'late', 'none', 'none')),
                baseline_case('two late errors, optimistic', ('none', 'late', 'none', 'late')),
                baseline_case('two late errors, pessimistic', ('none', 'late', 'none', 'late'), rounds=2),
                baseline_case('four late errors, pessimistic', ('late',)*4, rounds=4),
            ]}


if __name__ == '__main__':
    print(json.dumps(run(), ensure_ascii=False, indent=2))
