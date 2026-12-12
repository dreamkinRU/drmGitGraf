"""Evidence-bound technical status; never grants release or Git write authority."""
from dataclasses import dataclass

@dataclass(frozen=True)
class TechnicalStatus:
    blockers: tuple
    verified_evidence: tuple = ()
    studio_ci_state: str = "unknown"
    collector_head: str = ""
    studio_head: str = ""

    @property
    def technically_ready(self):
        return not self.blockers

    @property
    def release_authorized(self):
        return False

def assess(readiness):
    return TechnicalStatus(tuple(sorted(set(readiness.blockers))))

def assess_observed(target, captures, collector_commit, studio_commit, studio_checks=(), cancellation_inventory=None, platform_evidence=None):
    """Independently observed run/job/commit/log claims and seven Studio CI gates.

    All captures must bind to the exact same collector commit. Historical
    runtime probes are not upgraded to evidence for newer collector HEADs.
    """
    from .readiness_evidence import review_observed
    from .provenance import verify_kind
    from .flow import Signal

    collector_head = collector_commit.get("sha", "") if type(collector_commit) is dict else ""
    studio_head = studio_commit.get("sha", "") if type(studio_commit) is dict else ""
    readiness = review_observed(target, captures, collector_head, studio_commit or {}, collector_commit)
    verified = set()
    for claim, run, job, log in captures:
        try:
            verified.add(verify_kind(claim, run, job, log, collector_commit, studio_commit).kind)
        except (ValueError, KeyError, TypeError, AttributeError):
            pass

    from .platform_ci_evidence import verify_platform
    # Legacy CheckEvidence is only an advisory model; it cannot attest a
    # GitHub run, its jobs, the pinned source or the independent Browser run.
    platform = verify_platform(studio_commit, platform_evidence)
    gate = Signal.PASSED if platform.passed else Signal.UNKNOWN
    blockers = set(readiness.blockers)
    if not platform.passed:
        blockers.add("seven Studio platform CI gates not independently verified")
        blockers.update(platform.blockers)
    elif platform.browser_collector_head != collector_head:
        # A browser run on the pinned Studio SHA is historical evidence only.
        # It is not a same-revision collector acceptance.
        blockers.add("Browser evidence not bound to current collector HEAD")
    # Existing read-only diagnostics cannot prove a successful history read or
    # a cancellation command absent from the pinned Studio revision.
    if "runtime" in verified:
        from .provenance import runtime_status
        history_verified = False
        for claim, run, job, log in captures:
            if claim.kind == "runtime":
                try:
                    history_verified |= runtime_status(claim, run, job, log, collector_commit, studio_commit).history_success_verified
                except (ValueError, KeyError, TypeError):
                    pass
        if not history_verified:
            blockers.add("IPC successful-history evidence incomplete")
        blockers.add("IPC cancellation command absent in pinned Studio")
    # Unverified or missing inventory never authorizes cancellation acceptance.
    if cancellation_inventory is not None:
        if not cancellation_inventory.end_to_end:
            blockers.add("IPC cancellation command absent in pinned Studio")
        else:
            # Even a complete source inventory cannot prove actual cancellation.
            blockers.add("IPC cancellation runtime evidence incomplete")
        blockers.update(cancellation_inventory.blockers)
    else:
        blockers.add("IPC cancellation command absent in pinned Studio")
    return TechnicalStatus(
        tuple(sorted(blockers)), tuple(sorted(verified)), gate.value,
        collector_head, studio_head,
    )
