# Unofficial AgenticOS Pillow backport candidates

CPython 3.15 (regular GIL), Linux glibc x86_64 and aarch64. These are not upstream releases or manylinux certifications. Distribution version `13.0.0+agenticos.1`; runtime core version 13.0.0. Do not treat this local identifier as evidence of a clean advisory scan. Test before deployment.

Base: https://pypi.org/project/pillow/13.0.0/ . Source archive SHA256 `cdcd1ba258178f7356d74170c9a81ba4eab6a5d55748bc402a5a2a6fe6be3510`. Upstream cp315 manylinux_2_27/2_28 wheels SHA256: amd64 `8f36aa77f74b14a2103622b196402c71330e4e7cf4122ee45c854e9a01e0eecf`, arm64 `4f8db54177035a2b5f717f94475b74907e12a96dc74f6d487f3966b0a4694071`.

Only source patch: https://github.com/python-pillow/Pillow/commit/f1d7ae17507a9131ee5f7599dd045a6ef4d40e08 (CVE-2026-137940). Apply upstream.patch to the 13.0.0 sdist. Compile src/_imagingmath.c using Zig 0.14.1 cc, target <arch>-linux-gnu.2.27, -mcpu=baseline -fPIC -O2 -g0 -fstack-protector-strong -fvisibility=hidden -Wl,-z,relro,-z,now -shared, matching CPython 3.15 headers, -Isrc/libImaging -Isrc and -lm. Replace only the matching PIL/_imagingmath extension, rename dist-info, update version and wheel tags and regenerate RECORD. Retain all original license notices inside each wheel. ARM testing used QEMU rather than physical hardware. Verify SHA256SUMS before use.
