"""Technical status is independent of release authority."""
from dataclasses import dataclass

@dataclass(frozen=True)
class TechnicalStatus:
    blockers: tuple
    @property
    def technically_ready(self):
        return not self.blockers

    @property
    def release_authorized(self):
        return False

def assess(readiness):
    return TechnicalStatus(tuple(sorted(set(readiness.blockers))))
