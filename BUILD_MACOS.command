#!/bin/bash
set -o pipefail
cd -- "$(dirname -- "$0")" || exit 1
if [[ "$OSTYPE" != darwin* ]]; then
    echo 'This script builds Aelo on macOS with Xcode.'
    echo 'On Windows, use BUILD_AUREXA.cmd for a Windows build or see MACOS_START_HERE.txt to build for macOS on GitHub Actions.'
    exit 1
fi
export PATH="$PATH:/opt/homebrew/bin:/usr/local/bin"
# Prefer Python 3.12. GitHub puts setup-python on PATH, and Homebrew's
# python@3.12 formula provides a versioned executable.
aurexa_candidates=(
    python3.12
    /Library/Frameworks/Python.framework/Versions/3.12/bin/python3.12
    python3
    /opt/homebrew/bin/python3
    /usr/local/bin/python3
)
if [[ -n "${AUREXA_PYTHON:-}" ]]; then aurexa_candidates=("$AUREXA_PYTHON"); fi
aurexa_python=''
for candidate in "${aurexa_candidates[@]}"; do
    if command -v "$candidate" >/dev/null 2>&1 && "$candidate" -c 'import sys; sys.exit(sys.version_info < (3, 11))' >/dev/null 2>&1; then
        aurexa_python="$candidate"
        break
    fi
done
if [[ -z "$aurexa_python" ]]; then
    if [[ -n "${AUREXA_PYTHON:-}" ]]; then
        printf 'AUREXA_PYTHON cannot run Python 3.11 or newer: %s\n' "$AUREXA_PYTHON"
        echo 'Correct the path or unset AUREXA_PYTHON to use automatic detection.'
    else
        echo 'Could not find Python 3.11 or newer. Install Python 3.12 or set AUREXA_PYTHON to the full path of an existing installation.'
    fi
    exit 1
fi
"$aurexa_python" -u ./build_macos.py "$@" 2>&1 | tee ./aurexa-macos-build.log
result=${PIPESTATUS[0]}
if [[ -t 0 ]]; then read -r -p 'Press Return to close. '; fi
exit "$result"
