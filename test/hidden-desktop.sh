#!/bin/bash
# Runs a command on a private, invisible desktop: nothing shows up on, or is typed into, the real one.
set -u; R=$(mktemp -d "${XDG_RUNTIME_DIR}/studio-test.XXXX"); 
# A runtime folder of its own: helpers started here (the document portal) once took over the real one, and no Flatpak app opened any more.
# And never the real phone that happens to be plugged in: it would ask its owner to pair.
export O2DEV_PC_TTY=${O2DEV_PC_TTY:-none} O2DEV_AT=${O2DEV_AT:-127.0.0.1}
export XDG_RUNTIME_DIR=$R; trap 'for m in "$R/doc" "$R/gvfs"; do fusermount3 -uz "$m" 2>/dev/null; done; rm -rf --one-file-system "${R:?}"' EXIT
dbus-run-session -- bash -c '
 mutter --headless --wayland --no-x11 --virtual-monitor 1600x1000 --wayland-display studio-test-$$ >"$0/mutter.log" 2>&1 & M=$!
 for i in $(seq 50); do [ -S "$XDG_RUNTIME_DIR/studio-test-$$" ] && break; sleep .1; done
 env -u DISPLAY GTK_A11Y=none WAYLAND_DISPLAY=studio-test-$$ GDK_BACKEND=wayland GSK_RENDERER=${GSK_RENDERER:-cairo} "$@"; r=$?; kill $M; wait $M 2>/dev/null; exit $r' "$R" "$@"
