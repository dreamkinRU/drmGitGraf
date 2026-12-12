"""Cancellation readiness requires an end-to-end typed, authorized and observable path.

This module only inventories exact source files from the independently pinned
Studio checkout. It never writes to Studio, and worker stop is not cancellation.
"""
from dataclasses import dataclass
import re

@dataclass(frozen=True)
class CancellationInventory:
    dto: bool
    policy: bool
    composition: bool
    tauri: bool
    capability: bool
    worker_stop_present: bool
    source_verified: bool

    @property
    def end_to_end(self):
        return (self.source_verified and self.dto and self.policy
                and self.composition and self.tauri and self.capability)

    @property
    def blockers(self):
        issues=[]
        for key in ("source_verified","dto","policy","composition","tauri","capability"):
            if not getattr(self,key):
                issues.append("cancellation " + key + " incomplete")
        return tuple(issues)

# Recognize only concrete interfaces; comments and marker strings cannot
# establish a capability. This is conservative, not a Rust typechecker.
def _has(pattern, code):
    return re.search(pattern, code, re.MULTILINE) is not None

def analyze(sources, *, source_verified=False):
    """sources: independently fetched exact Studio paths -> source code strings."""
    required={
        "dto": "crates/drm-contracts/src/dto.rs",
        "policy": "crates/drm-policy/src/lib.rs",
        "composition": "crates/drm-composition/src/lib.rs",
        "tauri": "apps/desktop/src-tauri/src/main.rs",
        "capability": "apps/desktop/src-tauri/capabilities/diagnostics.json",
        "worker": "crates/drm-runtime/src/worker.rs",
    }
    # Never infer a missing file as an empty but valid implementation.
    if not isinstance(sources,dict) or any(
        not isinstance(sources.get(p),str) for p in required.values()
    ):
        raise ValueError("complete pinned source inventory required")
    dto=sources[required["dto"]]
    policy=sources[required["policy"]]
    composition=sources[required["composition"]]
    tauri=sources[required["tauri"]]
    capability=sources[required["capability"]]
    worker=sources[required["worker"]]
    return CancellationInventory(
        dto=_has(r"^\\s*CancelGeneration\\s*\\(",dto),
        policy=_has(r"^\\s*CancelGeneration\\s*[,}]",policy)
               and _has(r"Command::CancelGeneration",policy),
        composition=_has(r"Command::CancelGeneration\\s*\\(",composition)
                    and _has(r"WorkerEvent::SendCancel|request_stop\\(",composition),
        tauri=_has(r"#\\[tauri::command\\]\\s*async fn cancel_generation\\s*\\(",tauri)
              and _has(r"\\bcancel_generation\\s*[,\\]]",tauri),
        capability=_has(r'["\\x27]allow-cancel-generation["\\x27]',capability),
        worker_stop_present=_has(r"pub fn request_stop\\s*\\(",worker)
                            and _has(r"WorkerEvent::SendCancel",worker),
        source_verified=source_verified is True,
    )
