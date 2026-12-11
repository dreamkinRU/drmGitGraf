"""Conservative model gate; no release or publication authority."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Readiness:
    blockers: tuple
    publishable: bool = False

def review(target, typed_mismatches, runtime_verified=False, mutation_verified=False, benchmark_verified=False):
    blockers=set(target.blockers)
    if not target.ready_for_host_review:
        blockers.add("target review incomplete")
    if typed_mismatches or runtime_verified is not True:
        blockers.add("typed IPC/runtime evidence incomplete")
    if mutation_verified is not True:
        blockers.add("mutation evidence incomplete")
    if benchmark_verified is not True:
        blockers.add("repeatable benchmark evidence incomplete")
    return Readiness(tuple(sorted(blockers)))
