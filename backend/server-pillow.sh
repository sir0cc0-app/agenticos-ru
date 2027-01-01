#!/bin/sh
# Image only. Keep the upstream lock visible to pip-audit on every platform.
# Retire with the first locked upstream fix for CVE-2026-137940.
set -eu

select_wheel() {
    case "$1" in
        x86_64)
            digest=9601efff087c2ac269ac8a50682714bf99ea66b572c6c67c9cafb8be73ab39bb
            extension=68b759364ba3728d9fd74853d29ead933b3b774becc4cf2af7980731df6f5570 ;;
        aarch64)
            digest=e560bb715c3dd9491b0942b903b11147910c48670ff05161104442b67e84b840
            extension=8790856a88af85d43cc00db50a2f3ef46800d695bfea4c446e70c3f8c5752868 ;;
        *) echo 'Unsupported server wheel target' >&2; exit 64 ;;
    esac
    base=https://raw.githubusercontent.com/sir0cc0-app/agenticos-ru/bd8fe03cb31d75e4bd167906736d1fd567ed788e
    url="$base/pillow-13.0.0+agenticos.1-cp315-cp315-linux_$1.whl"
    printf 'pillow @ %s --hash=sha256:%s\n' "$url" "$digest"
}

if [ "${1:-}" = requirement ]; then
    select_wheel "$2"
    exit 0
fi
[ "$#" = 0 ] || exit 64
python=.venv/bin/python
arch=$("$python" -I - <<'PY'
import sysconfig
from importlib.metadata import version
if version('pillow') != '13.0.0':
    raise SystemExit('Pillow lock changed: review or retire the image backport')
abi = sysconfig.get_config_var('SOABI')
print({'cpython-315-x86_64-linux-gnu': 'x86_64', 'cpython-315-aarch64-linux-gnu': 'aarch64'}[abi])
PY
)
req=$(mktemp)
trap 'rm -f "$req"' EXIT
select_wheel "$arch" > "$req"
# Do not mix unrelated project constraints into this one hash-locked, no-deps install.
uv --no-config pip install --python "$python" --no-deps --require-hashes --no-cache -r "$req"
"$python" -I - "$extension" "$url" <<'PY'
import hashlib, json, sys
from importlib.metadata import distribution
from importlib.util import find_spec
from pathlib import Path
pillow = distribution('pillow')
if pillow.version != '13.0.0+agenticos.1' or json.loads(pillow.read_text('direct_url.json'))['url'] != sys.argv[2]:
    raise SystemExit('Unexpected Pillow provenance')
if hashlib.sha256(Path(find_spec('PIL._imagingmath').origin).read_bytes()).hexdigest() != sys.argv[1]:
    raise SystemExit('Unexpected Pillow extension')
from PIL import Image, ImageMath
m = Image.new('I', (1, 1), -(2**31))
n = Image.new('I', (1, 1), -1)
for op, expected in [(lambda a: a['m'] / a['n'], -(2**31)), (lambda a: a['m'] % a['n'], 0)]:
    if ImageMath.lambda_eval(op, m=m, n=n).getpixel((0, 0)) != expected:
        raise SystemExit('Pillow ImageMath regression')
print('Verified Pillow server backport:', pillow.version, sys.argv[2])
PY
