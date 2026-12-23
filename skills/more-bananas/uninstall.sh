#!/bin/bash
# Stops the monitor and removes its launcher. Keeps ~/memlog (your readings) unless you pass --purge.
# Exits non-zero, saying why, if the background job could not be stopped or a file could not be removed.
LABEL="com.memlog.monitor"
command -v launchctl >/dev/null 2>&1 || { echo "launchctl not found. Nothing was removed." >&2; exit 2; }
DOMAIN="gui/$(id -u)"
launchctl print "$DOMAIN" >/dev/null 2>&1 || { echo "Could not ask macOS about your login session, so the job cannot be checked. Nothing was removed." >&2; exit 2; }
launchctl bootout "$DOMAIN/$LABEL" 2>/dev/null
# bootout can return before the job has gone, so give it a few seconds.
for _ in 1 2 3 4 5; do launchctl print "$DOMAIN/$LABEL" >/dev/null 2>&1 || break; sleep 1; done
launchctl print "$DOMAIN/$LABEL" >/dev/null 2>&1 && { echo "The background job $LABEL is still running. Nothing was removed." >&2; exit 1; }
rm -f "$HOME/Library/LaunchAgents/$LABEL.plist" "$HOME/Desktop/memory-report.html" || FAILED=1
rm -rf "$HOME/Applications/Memory Monitor.app" || FAILED=1
[ -z "${FAILED:-}" ] || { echo "The job is stopped, but a file could not be removed (see above)." >&2; exit 1; }
echo "If a Memory Monitor icon is still in your Dock, drag it off."
if [ "${1:-}" = "--purge" ]; then
  rm -rf "$HOME/memlog" || { echo "Could not delete the readings in $HOME/memlog." >&2; exit 1; }
  echo "Readings deleted."
fi
echo "Memory Monitor stopped."
