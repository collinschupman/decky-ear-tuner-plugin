#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUTPUT_DIR="${1:-${SCRIPT_DIR}/release}"

command -v node > /dev/null 2>&1 || {
    echo "ERROR: Node.js is required to package Ear Tuner." >&2
    exit 1
}
command -v pnpm > /dev/null 2>&1 || {
    echo "ERROR: pnpm is required to package Ear Tuner." >&2
    exit 1
}
command -v cmake > /dev/null 2>&1 || {
    echo "ERROR: CMake is required to package Ear Tuner." >&2
    exit 1
}
command -v tar > /dev/null 2>&1 || {
    echo "ERROR: tar is required to package Ear Tuner." >&2
    exit 1
}

cd "${SCRIPT_DIR}"
VERSION="$(node -p "require('./package.json').version")"
VALIDATION_BUILD_DIR="${SCRIPT_DIR}/native/build-current/package"
BACKEND_BIN="${VALIDATION_BUILD_DIR}/decky_ear_tuner_backend"
DECKY_API_DIR="$(dirname "$(node -p "require.resolve('@decky/api/package.json')")")"
DECKY_UI_DIR="$(dirname "$(node -p "require.resolve('@decky/ui/package.json')")")"
STAGE_DIR="$(mktemp -d)"
trap 'rm -rf "${STAGE_DIR}"' EXIT

cmp -s "${DECKY_API_DIR}/LICENSE" "${DECKY_UI_DIR}/LICENSE" || {
    echo "ERROR: Decky API and UI licenses differ; package each license separately." >&2
    exit 1
}

pnpm run typecheck
cmake -S native -B "${VALIDATION_BUILD_DIR}" -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_SKIP_RPATH=ON
cmake --build "${VALIDATION_BUILD_DIR}" --target decky_ear_tuner_backend --parallel
cmake --build "${VALIDATION_BUILD_DIR}" --parallel
ctest --test-dir "${VALIDATION_BUILD_DIR}" --output-on-failure
EAR_TUNER_BACKEND_BIN="${BACKEND_BIN}" pnpm run build:decky

[[ -f dist/index.js ]] || {
    echo "ERROR: Decky bundle was not created at dist/index.js." >&2
    exit 1
}
[[ -d dist/assets ]] || {
    echo "ERROR: Decky assets were not created at dist/assets." >&2
    exit 1
}
[[ -x "${BACKEND_BIN}" ]] || {
    echo "ERROR: Built native backend was not found at ${BACKEND_BIN}." >&2
    exit 1
}

mkdir -p "${STAGE_DIR}/dist/assets" "${STAGE_DIR}/licenses" "${STAGE_DIR}/bin"
cp LICENSE package.json plugin.json main.py "${STAGE_DIR}/"
cp docs/THIRD_PARTY_NOTICES.md "${STAGE_DIR}/"
cp "${DECKY_API_DIR}/LICENSE" "${STAGE_DIR}/licenses/LGPL-2.1.txt"
cp -R py_modules "${STAGE_DIR}/"
find "${STAGE_DIR}/py_modules" -type d -name "__pycache__" -prune -exec rm -rf {} +
cp -R dist/. "${STAGE_DIR}/dist/"
cp service.sh "${STAGE_DIR}/bin/"
cp backend_process.py "${STAGE_DIR}/bin/"
cp "${BACKEND_BIN}" "${STAGE_DIR}/bin/"
chmod +x "${STAGE_DIR}/bin/service.sh" "${STAGE_DIR}/bin/decky_ear_tuner_backend"

mkdir -p "${OUTPUT_DIR}"
PACKAGE_PATH="${OUTPUT_DIR}/ear-tuner-${VERSION}.tar.gz"
tar --owner=0 --group=0 --numeric-owner -C "${STAGE_DIR}" -czf "${PACKAGE_PATH}" .
tar -tzf "${PACKAGE_PATH}" | grep -Fx './package.json' > /dev/null || {
    echo "ERROR: Archive is missing the ES module package metadata." >&2
    exit 1
}
tar -tzf "${PACKAGE_PATH}" | grep -Fx './py_modules/ear_tuner/application_service.py' > /dev/null || {
    echo "ERROR: Archive is missing the Ear Tuner application package." >&2
    exit 1
}
tar -tzf "${PACKAGE_PATH}" | grep -Fx './LICENSE' > /dev/null || {
    echo "ERROR: Archive is missing the BSD-3-Clause license." >&2
    exit 1
}
tar -tzf "${PACKAGE_PATH}" | grep -Fx './THIRD_PARTY_NOTICES.md' > /dev/null || {
    echo "ERROR: Archive is missing third-party notices." >&2
    exit 1
}
tar -tzf "${PACKAGE_PATH}" | grep -Fx './licenses/LGPL-2.1.txt' > /dev/null || {
    echo "ERROR: Archive is missing the bundled Decky libraries' license." >&2
    exit 1
}
[[ "$(tar -tzf "${PACKAGE_PATH}" | grep -Ec '^\./dist/assets/.*\.wav$')" -eq 1 ]] || {
    echo "ERROR: Archive must contain exactly one bundled listening sample." >&2
    exit 1
}
cp scripts/install_beta.sh "${OUTPUT_DIR}/install-beta.sh"
chmod +x "${OUTPUT_DIR}/install-beta.sh"
if command -v sha256sum > /dev/null 2>&1; then
    (cd "${OUTPUT_DIR}" && sha256sum "$(basename "${PACKAGE_PATH}")") \
        > "${PACKAGE_PATH}.sha256"
else
    (cd "${OUTPUT_DIR}" && shasum -a 256 "$(basename "${PACKAGE_PATH}")") \
        > "${PACKAGE_PATH}.sha256"
fi
printf 'Created %s\n' "${PACKAGE_PATH}"
printf 'Created %s\n' "${OUTPUT_DIR}/install-beta.sh"
printf 'Created %s.sha256\n' "${PACKAGE_PATH}"
