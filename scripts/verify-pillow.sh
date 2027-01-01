#!/bin/sh
# Fail closed on changes to the reviewed Linux build or its installer. Re-review
# both pins when either file changes; remove this gate with the upstream fix.
set -eu
sha256sum --check <<'PINS'
d3b292b2abdafc508c5cd8fa69807dcf99c720db240e79fa2426942ef8e3e476  backend/Dockerfile
011c3ea4a8ea76c6aa01ab72f5ea83137cd8c07962d56481c9c8ed8bc60ac614  backend/server-pillow.sh
PINS
python3 scripts/audit_dependencies.py --reviewed-exceptions backend/uv.lock | grep -Fx 'CVE-2026-137940'
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cp backend/server-pillow.sh "$work/"
(
    cd "$work"
    uv --no-config venv --python 3.15 .venv
    uv --no-config pip install --python .venv/bin/python --only-binary :all: --no-deps --require-hashes -r - <<'BASE'
pillow==13.0.0 --hash=sha256:4f8db54177035a2b5f717f94475b74907e12a96dc74f6d487f3966b0a4694071 --hash=sha256:8f36aa77f74b14a2103622b196402c71330e4e7cf4122ee45c854e9a01e0eecf
BASE
    # The real installer verifies the native extension and both ImageMath operations.
    sh server-pillow.sh
    for arch in x86_64 aarch64; do
        sh server-pillow.sh requirement "$arch" > wheel.txt
        uv --no-config pip install --python .venv/bin/python --target "$arch" \
            --python-platform "$arch-unknown-linux-gnu" --no-deps --no-cache --require-hashes -r wheel.txt
    done
    sha256sum --check <<'EXTENSIONS'
68b759364ba3728d9fd74853d29ead933b3b774becc4cf2af7980731df6f5570  x86_64/PIL/_imagingmath.cpython-315-x86_64-linux-gnu.so
8790856a88af85d43cc00db50a2f3ef46800d695bfea4c446e70c3f8c5752868  aarch64/PIL/_imagingmath.cpython-315-aarch64-linux-gnu.so
EXTENSIONS
)
printf '%s\n' 'Temporary CVE-2026-137940 exception: Pillow 13.0.0, verified Linux server overlay only. Portable installs remain unpatched.'
