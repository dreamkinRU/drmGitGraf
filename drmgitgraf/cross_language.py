"""Conservative Rust/Tauri/TypeScript IPC inventory; regex is not type evidence."""
from dataclasses import dataclass
import re
from .dependency_graph import clean_path
from .manifest_graph import blob_sha

_SHA = re.compile(r"[0-9a-f]{40}\Z")
_INVOKE = re.compile(r"\binvoke\s*(?:<[^;\n()]*>)?\s*\(\s*(['\"])([a-zA-Z_]\w*)\1")
_HANDLER = re.compile(r"\bgenerate_handler!\s*\[([^\]]*)\]", re.S)
_COMMAND = re.compile(r"#\s*\[\s*tauri::command(?:\([^\]]*\))?\s*\]\s*(?:pub(?:\([^)]*\))?\s+)?(?:async\s+)?fn\s+([A-Za-z_]\w*)", re.S)
_IDENT = re.compile(r"(?:[a-zA-Z_]\w*::)*([a-zA-Z_]\w*)\Z")


@dataclass(frozen=True)
class IpcInventory:
    calls: tuple
    handlers: tuple
    commands: tuple
    matched: tuple
    blockers: tuple
    source_sha: str
    modeled_only: bool = True


def inspect_ipc(snapshot, expected_head):
    """Require blob-hash checks; contents must still be fetched by a trusted host."""
    if type(snapshot) is not dict or snapshot.get("source_sha") != expected_head:
        raise ValueError("IPC snapshot HEAD mismatch")
    if type(expected_head) is not str or not _SHA.fullmatch(expected_head):
        raise ValueError("invalid IPC HEAD")
    files = snapshot.get("files")
    if type(files) is not dict or not files:
        raise ValueError("IPC source files required")
    calls, handlers, commands, blockers = set(), set(), set(), set()
    seen_ts = seen_rust = False
    for path, entry in sorted(files.items()):
        clean_path(path)
        if type(entry) is not dict or type(entry.get("content")) is not str:
            raise ValueError("invalid IPC entry")
        if entry.get("blob_sha") != blob_sha(entry["content"]):
            raise ValueError("IPC source blob mismatch")
        content = entry["content"]
        if path.endswith((".ts", ".tsx")):
            seen_ts = True
            calls.update((path, match.group(2)) for match in _INVOKE.finditer(content))
            # A literal call must not hide another dynamic call in the same file.
            possible = len(re.findall(r"\binvoke\s*(?:<[^;\n()]*>)?\s*\(", content))
            if possible > len(list(_INVOKE.finditer(content))):
                blockers.add(f"dynamic or unparsed IPC invoke: {path}")
        elif path.endswith(".rs"):
            seen_rust = True
            commands.update((path, name) for name in _COMMAND.findall(content))
            for match in _HANDLER.finditer(content):
                for raw in match.group(1).split(","):
                    raw = raw.strip()
                    if not raw:
                        continue
                    ident = _IDENT.fullmatch(raw)
                    if ident:
                        handlers.add((path, ident.group(1)))
                    else:
                        blockers.add(f"unparsed Tauri registration: {path}")
    if not seen_ts or not seen_rust:
        blockers.add("Rust and TypeScript IPC sources not both observed")
    registered = {name for _, name in handlers}
    defined = {name for _, name in commands}
    matched = set()
    for path, name in calls:
        if name not in registered:
            blockers.add(f"unregistered Tauri command: {path}: {name}")
        elif name not in defined:
            blockers.add(f"registered command definition not observed: {name}")
        else:
            matched.add((path, name))
    for _, name in handlers:
        if name not in defined:
            blockers.add(f"unresolved Rust command: {name}")
    blockers.add("IPC regex inventory is advisory; Rust/Tauri/TypeScript type and runtime checks absent")
    return IpcInventory(tuple(sorted(calls)), tuple(sorted(handlers)), tuple(sorted(commands)),
                        tuple(sorted(matched)), tuple(sorted(blockers)), expected_head)
