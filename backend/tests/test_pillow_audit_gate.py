"""Exercise the actual Makefile and the server backport evidence gate."""

import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CVE = "CVE-2026-137940"


def test_both_audits_require_verified_pillow_before_exception():
    result = subprocess.run(
        ["/usr/bin/make", "-n", "audit"], cwd=ROOT, text=True, capture_output=True, check=True
    )
    lines = result.stdout.replace("\\\n", " ").splitlines()
    commands = [s for s in lines if "audit_dependencies.py requirements-audit.txt" in s]
    assert len(commands) == 2
    assert all(s.split("--ignore-vuln")[1:] == [" " + CVE] for s in commands)
    assert lines.index("sh scripts/verify-pillow.sh") < lines.index(commands[0])
    strict = subprocess.run(
        ["/usr/bin/make", "-n", "audit", "AUDIT_PY_IGNORE="],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    assert "--ignore-vuln" not in strict.stdout


@pytest.mark.parametrize("changed", ["Dockerfile", "server-pillow.sh"])
def test_unreviewed_server_inputs_block_exception(tmp_path: Path, changed: str):
    backend = tmp_path / "backend"
    backend.mkdir()
    for name in ("Dockerfile", "server-pillow.sh"):
        shutil.copyfile(ROOT / "backend" / name, backend / name)
    (backend / changed).write_text("# no backport\n")
    result = subprocess.run(
        ["/bin/sh", str(ROOT / "scripts/verify-pillow.sh")],
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert changed + ": FAILED" in result.stdout
