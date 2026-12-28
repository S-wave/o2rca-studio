#!/bin/bash
# The apps draw with the shell's own letters, emoji and icons: copied from its source, never written by hand.
set -eu; cd "$(dirname "$0")/runtime/shell"; S=${1:-$HOME/o2rca-night/merge/shell}
cp "$S"/{typeface.h,typeface-backup.h,utf8.h,emoji.h,emoji-table.h} .
{ echo "/* cut out of the shell's vector.h by sync-shell.sh */"; sed -n '/^enum{VI_WIFI/,/VI_SHUFFLE};/p' "$S/vector.h"; sed -n '/^static void vg_icon(/,/^}/p' "$S/vector.h"; } > icons.h
sed -n '/^enum{VI_WIFI/,/VI_SHUFFLE};/p' "$S/vector.h" | tr -d '\n ' | sed 's/enum{//;s/};//' | tr ',' '\n' | sed 's/^VI_//' | tr 'A-Z' 'a-z' > icons.txt
cp "${ORCINUS:-$HOME/o2rca-night/setup-wizard/shell}/orcinus-shape.h" orcinus.h
cp ~/o2rca-night/agents/shell/fonts/* ../../fonts/ 2>/dev/null || true; cp ~/o2rca-night/agents/battery/bk/o2rca/share/emoji-*.ttf ../../fonts/; wc -l icons.h icons.txt | tail -1
cp ~/o2rca-night/bridge/pc/bridge.py ../../bridge.py   # the way to the phone is written there, and tested
