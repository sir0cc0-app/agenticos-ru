"""The image overlay must not replace the audited, portable dependency lock."""

import subprocess
import tomllib
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[1]
INSTALL = BACKEND / "server-pillow.sh"
pytestmark = pytest.mark.skipif(not Path("/bin/sh").exists(), reason="Linux image build shell")


def test_image_overlays_only_after_final_sync():
    docker = (BACKEND / "Dockerfile").read_text()
    assert "RUN sh server-pillow.sh" in docker
    assert (
        docker.rindex("uv sync --frozen")
        < docker.index("RUN sh server-pillow.sh")
        < docker.index("RUN .venv/bin/python -m app.api.public_document")
    )
    packages = tomllib.loads((BACKEND / "uv.lock").read_text())["package"]
    assert [p["version"] for p in packages if p["name"] == "pillow"] == ["13.0.0"]


@pytest.mark.parametrize(
    ("arch", "digest"),
    [
        ("x86_64", "9601efff087c2ac269ac8a50682714bf99ea66b572c6c67c9cafb8be73ab39bb"),
        ("aarch64", "e560bb715c3dd9491b0942b903b11147910c48670ff05161104442b67e84b840"),
    ],
)
def test_exact_image_requirement(arch: str, digest: str):
    result = subprocess.run(
        ["/bin/sh", str(INSTALL), "requirement", arch], capture_output=True, check=True, text=True
    )
    assert result.stdout == (
        "pillow @ https://raw.githubusercontent.com/sir0cc0-app/agenticos-ru/"
        "bd8fe03cb31d75e4bd167906736d1fd567ed788e/"
        f"pillow-13.0.0+agenticos.1-cp315-cp315-linux_{arch}.whl --hash=sha256:{digest}\n"
    )


def test_unknown_target_cannot_select_a_wheel():
    result = subprocess.run(
        ["/bin/sh", str(INSTALL), "requirement", "unknown"], capture_output=True
    )
    assert result.returncode == 64 and not result.stdout
