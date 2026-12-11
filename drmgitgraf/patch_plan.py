"""Pure deterministic target patch candidate with observed SHA and path fences.

No network, mutation, deployment or write authorization is implemented.
"""
from dataclasses import dataclass
import re
from .dependency_graph import Change, clean_path, paths_overlap, plan_rollup
from .manifest_graph import blob_sha

_SHA = re.compile(r'[0-9a-f]{40}\Z')


@dataclass(frozen=True)
class Edit:
    change_key: str
    path: str
    expected_blob_sha: str | None
    content: str

    def __post_init__(self):
        clean_path(self.path)
        if type(self.change_key) is not str or not self.change_key:
            raise ValueError('change key required')
        if self.expected_blob_sha is not None and (type(self.expected_blob_sha) is not str or not _SHA.fullmatch(self.expected_blob_sha)):
            raise ValueError('invalid prior blob SHA')
        if type(self.content) is not str:
            raise ValueError('UTF-8 text content required')


@dataclass(frozen=True)
class PatchEntry:
    path: str
    expected_blob_sha: str | None
    proposed_blob_sha: str


@dataclass(frozen=True)
class PatchCandidate:
    expected_head: str
    entries: tuple[PatchEntry, ...]
    execution_order: tuple[str, ...]
    blockers: tuple[str, ...]
    ready_for_host_review: bool
    publishable: bool = False


def plan_patch(changes: tuple[Change, ...], edits: tuple[Edit, ...],
               observed_blobs: dict[str, str], expected_head: str, observed_head: str,
               baseline_paths: tuple[str, ...]) -> PatchCandidate:
    """Reject unknown edits, stale blobs/head and directory collisions.

    `observed_blobs` and `baseline_paths` MUST come from a verified Git tree.
    The host may only publish after test gates, permission and HEAD CAS checks.
    """
    if type(expected_head) is not str or not _SHA.fullmatch(expected_head):
        raise ValueError('invalid expected HEAD')
    roll = plan_rollup(changes)
    by_key = {c.key: c for c in changes}
    problems = []
    if observed_head != expected_head:
        problems.append('HEAD mismatch; re-fetch sources and restart')
    if roll.requires_review:
        problems.append('rollup has overlapping edits or unknown prerequisites')
    edit_paths = [edit.path for edit in edits]
    if any(paths_overlap(a, b) for i,a in enumerate(edit_paths) for b in edit_paths[i+1:]):
        problems.append('edits overlap by path, ancestor or Windows case')
    for path, sha in observed_blobs.items():
        clean_path(path)
        if type(sha) is not str or not _SHA.fullmatch(sha):
            raise ValueError('invalid observed tree blob SHA')
    for path in baseline_paths:
        clean_path(path)
    if set(observed_blobs) != set(baseline_paths):
        problems.append('incomplete or inconsistent observed tree index')
    covered = set()
    result = []
    for edit in edits:
        change = by_key.get(edit.change_key)
        if change is None or not any(edit.path == scope or edit.path.startswith(scope + '/') for scope in change.paths):
            problems.append(f'edit outside declared change scope: {edit.path}')
            continue
        covered.add(edit.change_key)
        current_sha = observed_blobs.get(edit.path)
        if current_sha != edit.expected_blob_sha:
            problems.append(f'blob mismatch at {edit.path}')
        if any(other != edit.path and paths_overlap(other, edit.path) for other in baseline_paths):
            # Directory entries are absent from tree blob listings; this detects
            # creation of a file where a directory or case-alias already exists.
            if any(other.casefold() == edit.path.casefold() or other.startswith(edit.path + '/') or edit.path.startswith(other + '/') for other in baseline_paths if other != edit.path):
                problems.append(f'file/tree collision at {edit.path}')
        result.append(PatchEntry(edit.path, edit.expected_blob_sha, blob_sha(edit.content)))
    if covered != set(by_key):
        problems.append('one or more changes have no concrete edits')
    if not edits:
        problems.append('no concrete edits')
    blockers = tuple(sorted(set(problems)))
    return PatchCandidate(expected_head, tuple(sorted(result, key=lambda e:e.path)), roll.order,
                          blockers, not blockers)
