"""Pure preflight planner. Commands are only proposed, never executed here."""
from dataclasses import dataclass
from .dependency_graph import clean_path

WORKFLOWS = ('Core', 'Desktop', 'Native', 'Vulkan', 'Browser', 'Telemetry', 'Smoke')
# These are separate Rust workspace roots in drmLLMstudio, confirmed from Cargo.toml.
RUST_WORKSPACES = ('.', 'apps/desktop/src-tauri', 'tools/llama-native', 'tools/sandbox-compat')


def required_workflows(paths: tuple[str, ...]) -> tuple[str, ...]:
    """Conservative impact mapping, not a workflow-trigger emulator."""
    required: set[str] = set()
    for raw in paths:
        path = clean_path(raw)
        if path == 'README.md' or path.startswith('docs/'):
            continue
        if path in ('Cargo.toml', 'Cargo.lock') or path.startswith('.github/ci/'):
            required.update(WORKFLOWS)
        elif path.startswith('crates/'):
            required.update(('Core', 'Desktop', 'Telemetry', 'Smoke'))
            if path.startswith(('crates/drm-llm/', 'crates/drm-composition/')):
                required.add('Native')
        elif path.startswith('apps/desktop/'):
            required.update(('Desktop', 'Browser', 'Telemetry', 'Smoke'))
        elif path.startswith('packages/visual/'):
            required.update(('Desktop', 'Browser'))
        elif path.startswith('packages/contracts/'):
            required.add('Core')
        elif path.startswith(('tools/llama-native/', 'tools/sandbox-compat/')):
            required.add('Native')
            if path == 'tools/llama-native/Cargo.lock' or path in (
                'tools/llama-native/prepare_vulkan_sdk.ps1',
                'tools/llama-native/examples/vulkan_probe.rs',
            ):
                required.add('Vulkan')
        elif path.startswith('tools/engineering/'):
            required.update(('Telemetry', 'Smoke'))
        elif path.startswith('.github/workflows/'):
            required.update(WORKFLOWS)
        else:
            required.update(WORKFLOWS)  # unknown means fail-closed
    return tuple(x for x in WORKFLOWS if x in required)


@dataclass(frozen=True)
class Command:
    cwd: str
    argv: tuple[str, ...]
    label: str


@dataclass(frozen=True)
class Preflight:
    commands: tuple[Command, ...]
    required_ci: tuple[str, ...]
    blocked: tuple[str, ...]
    notes: tuple[str, ...]


def rust_workspaces(paths: tuple[str, ...]) -> tuple[str, ...]:
    result: set[str] = set()
    for path in paths:
        clean_path(path)
        if path.startswith('tools/llama-native/'):
            if path.endswith(('.rs', 'Cargo.toml', 'Cargo.lock')):
                result.add('tools/llama-native')
        elif path.startswith('tools/sandbox-compat/'):
            if path.endswith(('.rs', 'Cargo.toml', 'Cargo.lock')):
                result.add('tools/sandbox-compat')
        elif path.startswith('apps/desktop/src-tauri/'):
            if path.endswith(('.rs', 'Cargo.toml', 'Cargo.lock')):
                result.add('apps/desktop/src-tauri')
        elif path.startswith('crates/') or path in ('Cargo.toml', 'Cargo.lock'):
            if path.endswith(('.rs', 'Cargo.toml', 'Cargo.lock')):
                result.add('.')
        elif path.endswith('.rs') or path.endswith(('Cargo.toml', 'Cargo.lock')):
            # Unrecognized crate mapping: no guessed cwd.
            raise ValueError(f'unknown Rust workspace for {path}')
    return tuple(w for w in RUST_WORKSPACES if w in result)


def plan_preflight(paths: tuple[str, ...], tools: frozenset[str]) -> Preflight:
    paths = tuple(clean_path(p) for p in paths)
    required = required_workflows(paths)
    commands: list[Command] = []
    blocked: list[str] = []
    notes = ['A passing preflight never replaces mandatory platform CI.']
    try:
        workspaces = rust_workspaces(paths)
    except ValueError as exc:
        workspaces = ()
        blocked.append(str(exc))
    if workspaces:
        if 'cargo' not in tools:
            blocked.append('cargo missing: Rust checks not executed')
        else:
            for workspace in workspaces:
                commands.extend((
                    Command(workspace, ('cargo', 'fmt', '--all', '--', '--check'), 'format-first'),
                    Command(workspace, ('cargo', 'metadata', '--locked', '--format-version', '1', '--no-deps'), 'lock-metadata'),
                    Command(workspace, ('cargo', 'check', '--workspace', '--all-targets', '--locked'), 'workspace-typecheck'),
                ))
            notes.append('Cargo toolchain versions and platform targets must be verified by the authorized host.')
    if any(p.endswith('.py') for p in paths):
        if 'python' in tools:
            commands.append(Command('.', ('python', '-m', 'unittest', 'discover', '-s', 'tools/engineering', '-p', 'test_*.py'), 'engineering-tests'))
        else:
            blocked.append('python missing: engineering tests not executed')
    if any(p.startswith('apps/desktop/') for p in paths):
        if 'npm' in tools:
            commands.append(Command('apps/desktop', ('npm', 'run', 'build'), 'frontend-build'))
            notes.append('npm ci is required when dependencies are absent; no implicit install.')
        else:
            blocked.append('npm missing: frontend build not executed')
    if not commands and not blocked:
        notes.append('No source-specific local recipe; use mandatory CI mapping where applicable.')
    return Preflight(tuple(commands), required, tuple(blocked), tuple(notes))
