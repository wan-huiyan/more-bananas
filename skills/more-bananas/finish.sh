#!/bin/bash
# "I have my answer": save the final page, then remove the background job, the Dock app and the Desktop link.
#   ./finish.sh [folder to save the page in; default ~/Desktop]
# Nothing is removed unless the saved page has been checked first. Your readings stay in ~/memlog.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
DATA="$HOME/memlog"
DEST="${1:-$HOME/Desktop}"
stop() { echo "$1" >&2; echo "Nothing was removed." >&2; exit 1; }

PY="$(command -v python3 || true)"
[ -n "$PY" ] || stop "python3 not found."
command -v launchctl >/dev/null 2>&1 || stop "launchctl not found (this is a macOS tool)."
[ -f "$DATA/memlog.py" ] && [ -f "$DATA/mem.csv" ] || stop "No monitor readings found in $DATA."
# The page is only built from an hour of readings or more (one a minute).
READINGS="$("$PY" -I -c 'import sys; print(sum(l.count(",") == 5 for l in open(sys.argv[1])))' "$DATA/mem.csv")"
[ "$READINGS" -ge 60 ] || stop "Only $READINGS readings so far, and the page needs at least 60 (about an hour)."
[ -d "$DEST" ] || stop "There is no folder $DEST."

STARTED="$(date +%s)"
"$PY" "$DATA/memlog.py" || stop "Could not rebuild the page. See the error above."
"$PY" "$HERE/app/export.py" "$DATA" "$DEST" "$STARTED" || stop "Could not save a complete copy of the page."
/bin/bash "$HERE/uninstall.sh" || { echo "Your page is saved, but the monitor was not fully removed (see above)." >&2; exit 1; }
echo "Your readings are still in $DATA. To delete them too: $HERE/uninstall.sh --purge"
