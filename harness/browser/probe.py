"""Run unchanged pinned Studio Chromium fixtures; never claim native Tauri IPC."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
STUDIO = ROOT / "studio"
SOURCE = "9f31b7dfeb7f3226071e128a2d66d6c07613eaef"
TREE = "cb7b2e1839fe4da70583a75af17514a66ef3f738"
FIXTURES = ("desktop-browser.py", "render-monitor-browser.py")


def output(argv, cwd):
    return subprocess.check_output(argv, cwd=cwd, text=True).strip()


def check_source():
    if output(("git", "rev-parse", "HEAD"), STUDIO) != SOURCE:
        raise ValueError("pinned Studio commit mismatch")
    if output(("git", "rev-parse", "HEAD^{tree}"), STUDIO) != TREE:
        raise ValueError("pinned Studio tree mismatch")
    for fixture in FIXTURES:
        if not (STUDIO / "packages" / "visual" / "tests" / fixture).is_file():
            raise ValueError("browser fixture absent: " + fixture)
    print("BROWSER_SOURCE_VERIFIED", SOURCE, TREE, flush=True)


def run():
    check_source()
    for fixture in FIXTURES:
        script = STUDIO / "packages" / "visual" / "tests" / fixture
        result = subprocess.run((sys.executable, str(script)), cwd=STUDIO, check=False)
        if result.returncode:
            raise RuntimeError(f"browser fixture failed: {fixture} (exit {result.returncode})")
        print("BROWSER_FIXTURE_PASS", fixture, flush=True)
    print("BROWSER_CHROMIUM_PASS 2 fixtures; mocked desktop Tauri IPC; native runtime unverified", flush=True)


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ("run", "check-source"):
        raise SystemExit("usage: probe.py [run|check-source]")
    if sys.argv[1] == "run":
        run()
    else:
        check_source()
