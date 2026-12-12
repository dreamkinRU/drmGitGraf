"""Host-facing pure target state integration: never publishes or bypasses CI."""
from dataclasses import dataclass
from .dependency_graph import Change
from .dependency_inventory import inspect_declarations, Inventory
from .manifest_graph import build_graph, CargoGraph
from .snapshot_refresh import refresh_graph, refresh_with_prepared_sandbox
from .metadata_compare import MetadataComparison, compare_metadata
from .patch_plan import Edit, PatchCandidate, plan_patch
from .preflight import Preflight, WORKFLOWS, plan_preflight


@dataclass(frozen=True)
class TargetReview:
    graph: CargoGraph
    metadata: tuple[MetadataComparison, ...]
    patch: PatchCandidate
    preflight: Preflight
    required_ci: tuple[str, ...]
    blockers: tuple[str, ...]
    ready_for_host_review: bool
    publishable: bool = False
    modeled_edges: tuple = ()
    inventory: Inventory | None = None
    resolution: object = None
    contract_candidates: tuple = ()
    ipc: object = None
    forecasts: tuple = ()
    readiness: object = None
    technical_status: object = None
    recovery_action: str = ''
    reusable_checks: tuple = ()
    runtime_diagnostics: object = None
    cancellation_inventory: object = None


def plan_final_target(changes: tuple[Change, ...], edits: tuple[Edit, ...],
                      observed_blobs: dict[str, str], expected_head: str,
                      observed_head: str, baseline_paths: tuple[str, ...],
                      snapshot: dict, available_tools: frozenset[str],
                      metadata_summaries: tuple[dict, ...] = (),
                      sandbox_evidence=None, preparation_script=None,
                      full_metadata=None, contract_rows=(), observed_job=None,
                      ipc_snapshot=None, full_matrix=None, observed_commit=None, observed_jobs=None,
                      ci_checks=(), forecast_depth=5, readiness_captures=(), collector_head=None, readiness_source_commit=None, collector_commit=None, reuse_candidates=(), intended_commit=None, observed_studio_checks=(), cancellation_inventory=None, platform_evidence=None) -> TargetReview:
    """Prepare one patch and conservative checks with explicit missing evidence.

    The host must still obtain provenance, authorizations, actual test results,
    current Git branch HEAD and use Git Data expected_sha/force=false.
    """
    # Preserve diagnostic review for stale snapshots, never authorize them.
    graph = (refresh_graph(snapshot, observed_head)
             if snapshot.get('source_sha') == observed_head else build_graph(snapshot))
    inventory = inspect_declarations(snapshot)
    modeled_edges = ()
    if sandbox_evidence is not None:
        graph, modeled_edges = refresh_with_prepared_sandbox(snapshot, observed_head, sandbox_evidence, preparation_script)
    patch = plan_patch(changes, edits, observed_blobs, expected_head,
                       observed_head, baseline_paths)
    paths = tuple(sorted({p for change in changes for p in change.paths}))
    preflight = plan_preflight(paths, available_tools)
    checks = tuple(compare_metadata(graph, summary) for summary in metadata_summaries)
    from .resolution_evidence import verify_full_metadata, verify_matrix
    from .cross_language import inspect_ipc
    from .contract_registry import affected_contracts
    blockers = list(inventory.blockers) + list(patch.blockers) + list(preflight.blocked) + list(graph.unresolved)
    resolution = None
    if full_metadata is not None:
        try:
            # This does not trust a self-asserted host_verified flag. The
            # separate observed_job must be independently fetched and checked.
            resolution = verify_full_metadata(full_metadata, observed_head,
                        snapshot.get('tree_sha'), observed_job)
        except (ValueError, KeyError, TypeError) as exc:
            blockers.append(f'Cargo resolver provenance invalid: {exc}')
    if full_matrix is not None:
        try:
            resolution = verify_matrix(full_matrix, observed_head, observed_commit, observed_jobs)
            if snapshot.get('tree_sha') != observed_commit['tree']['sha']:
                raise ValueError('snapshot tree mismatch')
        except (ValueError, KeyError, TypeError) as exc:
            resolution = None
            blockers.append(f'Cargo matrix invalid: {exc}')
    else:
        blockers.append('complete independently attested Cargo matrix absent')
    ipc = None
    if ipc_snapshot is not None:
        try:
            ipc = inspect_ipc(ipc_snapshot, observed_head)
            blockers.extend(ipc.blockers)
        except (ValueError, KeyError, TypeError) as exc:
            blockers.append(f'Rust/Tauri/TypeScript source provenance invalid: {exc}')
    else:
        blockers.append('IPC snapshot absent; typed IPC evidence required')
    candidates = affected_contracts(contract_rows, paths)
    blockers.extend(f'metadata mismatch in {m.workspace}: {problem}' for m in checks for problem in m.discrepancies)
    observed = {m.workspace for m in checks if m.partial_verified}
    roots = {n.workspace for n in graph.nodes}
    missing = roots - observed
    if missing:
        blockers.append('missing real Cargo metadata: ' + ', '.join(sorted(missing)))
    # No narrowing when metadata, trust roots, or source mapping are incomplete.
    if graph.source_sha != observed_head:
        blockers.append('dependency snapshot HEAD mismatch')
    # Impact estimates are advisory; partial metadata cannot waive mandatory CI.
    from .flow import Evidence
    from .forecast import forecast
    previews = forecast(Evidence(expected_head, observed_head, tuple(ci_checks)), changes, forecast_depth)
    from dataclasses import replace
    previews = tuple(replace(item, conditions=item.conditions + tuple(sorted(set(blockers))))
                     for item in previews)
    ci = WORKFLOWS
    result = TargetReview(graph, checks, patch, preflight, ci,
                        tuple(sorted(set(blockers))), not blockers and patch.ready_for_host_review,
                        modeled_edges=modeled_edges, inventory=inventory, resolution=resolution,
                        contract_candidates=candidates, ipc=ipc, forecasts=previews)

    from .readiness_evidence import review_observed
    if readiness_source_commit is None or readiness_source_commit.get('sha') != observed_head or readiness_source_commit.get('tree', {}).get('sha') != snapshot.get('tree_sha'):
        readiness_captures = ()
        readiness_source_commit = {}
    readiness = review_observed(result, readiness_captures, collector_head, readiness_source_commit, collector_commit)
    from .provenance import runtime_status
    runtime_diagnostics = None
    if collector_commit and readiness_source_commit:
        for claim, run, job, log in readiness_captures:
            if claim.kind == 'runtime':
                try:
                    runtime_diagnostics = runtime_status(claim, run, job, log, collector_commit, readiness_source_commit)
                except (ValueError, KeyError, TypeError):
                    pass
    from .technical_readiness import assess_observed
    from .recovery import recover
    from .ci_reuse import reusable
    reusable_checks = tuple(sorted({name for name, previous, current in reuse_candidates
                                    if name in ci and reusable(previous, current, name)}))
    return replace(result, readiness=readiness, technical_status=assess_observed(result, readiness_captures, collector_commit, readiness_source_commit, observed_studio_checks, cancellation_inventory=cancellation_inventory, platform_evidence=platform_evidence),
                   recovery_action=recover(Evidence(expected_head, observed_head, tuple(ci_checks)), intended_commit),
                   reusable_checks=reusable_checks, runtime_diagnostics=runtime_diagnostics,
                   cancellation_inventory=cancellation_inventory)
