#!/bin/bash
# Runs a command on a private, invisible desktop: nothing shows up on, or is typed into, the real one.
set -u; R=$(mktemp -d "${XDG_RUNTIME_DIR}/studio-test.XXXX"); 
exec dbus-run-session -- bash -c '
 mutter --headless --wayland --no-x11 --virtual-monitor 1600x1000 --wayland-display studio-test-$$ >"$0/mutter.log" 2>&1 & M=$!
 for i in $(seq 50); do [ -S "$XDG_RUNTIME_DIR/studio-test-$$" ] && break; sleep .1; done
 env -u DISPLAY GTK_A11Y=none WAYLAND_DISPLAY=studio-test-$$ GDK_BACKEND=wayland GSK_RENDERER=${GSK_RENDERER:-cairo} "$@"; r=$?; kill $M; wait $M 2>/dev/null; exit $r' "$R" "$@"
