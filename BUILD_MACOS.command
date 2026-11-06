#!/bin/bash
set -o pipefail
cd -- "$(dirname -- "$0")" || exit 1
export PATH="$PATH:/opt/homebrew/bin:/usr/local/bin"
# Keep setup-python's interpreter first on GitHub; Homebrew may be newer and
# incompatible with the selected toolchain's pinned Python dependencies.
aurexa_candidates=(python3 /opt/homebrew/bin/python3 /usr/local/bin/python3)
if [[ -n "${AUREXA_PYTHON:-}" ]]; then aurexa_candidates=("$AUREXA_PYTHON"); fi
aurexa_python=''
for candidate in "${aurexa_candidates[@]}"; do
    if command -v "$candidate" >/dev/null 2>&1 && "$candidate" -c 'import sys; sys.exit(sys.version_info < (3, 11))' >/dev/null 2>&1; then
        aurexa_python="$candidate"
        break
    fi
done
if [[ -z "$aurexa_python" ]]; then
    echo 'Python 3.11+ is missing. Install Python 3.12 or set AUREXA_PYTHON to its full path.'
    exit 1
fi
"$aurexa_python" -u ./build_macos.py "$@" 2>&1 | tee ./aurexa-macos-build.log
result=${PIPESTATUS[0]}
if [[ -t 0 ]]; then read -r -p 'Press Return to close. '; fi
exit "$result"
