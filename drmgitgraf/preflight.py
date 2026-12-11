"""Pure preflight recipe; no subprocess or GitHub network access."""
from dataclasses import dataclass
from .dependency_graph import clean_path

WORKFLOWS = ('Core', 'Desktop', 'Native', 'Vulkan', 'Browser', 'Telemetry', 'Smoke')


def required_workflows(paths: tuple[str, ...]) -> tuple[str, ...]:
    """Conservative impact mapping, NOT GitHub trigger emulation."""
    required: set[str] = set()
    for raw in paths:
        path = clean_path(raw)
        if path == 'README.md' or path.startswith('docs/'):
            continue
        if path == 'Cargo.toml' or path == 'Cargo.lock' or path.startswith('.github/ci/'):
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
            required.update(WORKFLOWS)  # unknown means fail open coverage, not skip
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


def plan_preflight(paths: tuple[str, ...], tools: frozenset[str]) -> Preflight:
    """Return argv, not shell; caller must explicitly approve/execute.

    Offline preflight does not certify Windows native, Vulkan, or full CI.
    """
    paths = tuple(clean_path(p) for p in paths)
    required = required_workflows(paths)
    commands = []
    blocked = []
    notes = ['A passing preflight never replaces mandatory platform CI.']
    has_rust = any(p.endswith('.rs') or p.endswith('Cargo.toml') or p.endswith('Cargo.lock') for p in paths)
    has_py = any(p.endswith('.py') for p in paths)
    has_desktop = any(p.startswith('apps/desktop/') for p in paths)
    if has_rust:
        if 'cargo' in tools:
            commands.extend([
                Command('.', ('cargo', 'fmt', '--all', '--', '--check'), 'format-first'),
                Command('.', ('cargo', 'metadata', '--locked', '--format-version', '1', '--no-deps'), 'lock-metadata'),
            ])
            if any(p.startswith('crates/') or p in ('Cargo.toml', 'Cargo.lock') for p in paths):
                commands.append(Command('.', ('cargo', 'check', '--workspace', '--all-targets', '--locked'), 'workspace-typecheck'))
        else:
            blocked.append('cargo missing: Rust checks not executed')
    if has_py:
        if 'python' in tools:
            commands.append(Command('.', ('python', '-m', 'unittest', 'discover', '-s', 'tools/engineering', '-p', 'test_*.py'), 'engineering-tests'))
        else:
            blocked.append('python missing: engineering tests not executed')
    if has_desktop:
        if 'npm' in tools:
            commands.append(Command('apps/desktop', ('npm', 'run', 'build'), 'frontend-build'))
            notes.append('Frontend dependencies must be installed with npm ci before build; no implicit install.')
        else:
            blocked.append('npm missing: frontend build not executed')
    if not commands and not blocked:
        notes.append('No source-specific local recipe; use mandatory CI mapping where applicable.')
    return Preflight(tuple(commands), required, tuple(blocked), tuple(notes))
