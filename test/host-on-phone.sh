#!/bin/bash
# The same as host.sh, with the phone's own graphics chip: off the screen, in a folder of its own. Run host.sh first.
set -eu; cd "$(dirname "$0")"; D=$PWD/tmp-host; W=${W:-soundwave@172.16.42.1}; N=host-$(date +%H%M%S); H=/home/soundwave/.cache/o2rca-studio/$N/host; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
mkdir -p "$T/host/out"; cp pretend-gps.py "$T/host/"; cp -r "$D/src" "$D/run" "$T/host/"; rm -f "$T"/host/run/log "$T"/host/run/run/app.sock "$T"/host/run/apps/tester/app; rm -rf "$T/host/run/apps/other"; [ -e "$T/host/run/apps/tester/tile" ] || mv "$T/host/run/apps/tester/no" "$T/host/run/apps/tester/tile"
rm -rf "$T"/host/run/persist/o2rca/*
mkdir -p "$T/host/run/apps/backer" "$T/host/run/apps/tester"; printf 'name Backer\nicon 46\nslot 7\nback 1\n' > "$T/host/run/apps/backer/tile"; printf 'name My tester\nicon 46\nslot 3\n' > "$T/host/run/apps/tester/tile"
grep -rlI "$D" "$T/host" | xargs sed -i "s#$D#$H#g"; sed -i "s#$HOME/o2rca-night/agents/shell/fonts#/home/soundwave/o2rca/share#g" "$T/host/run/start"
python3 - "$D" "$W" <<'P'
import sys; sys.path.insert(0, '..'); import phone as F, project as P
s = F.way()
for n in ('tester', 'backer'): p = P.Project(f'{sys.argv[1]}/{n}'); p.id = n + '-host'; F.push(s, p); r = F.agent(s, p, 'build'); print(r.communicate()[0].decode(), n, 'built:', r.returncode)
P
tar -C "$T" -cz host | ssh -o BatchMode=yes "$W" "mkdir -p $H && tar xzf - -C $H/.. && cd $H/src && cp ~/.cache/o2rca-studio/tester-host/app $H/run/apps/tester/app && cp ~/.cache/o2rca-studio/backer-host/app $H/run/apps/backer/app &&
 nice -n 10 gcc -w -g -O0 -DO2RCA_DRM -DUA_DIR='\"$H/run/apps\"' -DUA_SOCK='\"$H/run/run/app.sock\"' -DUA_USER=1000 -DUA_START='\"sh $H/run/start %s%.0s\"' -DUA_CALM=2 -DUA_GNSS='\"$H/run/gnss\"' -DUA_GNSS_DO='\"sh $H/run/gnss.sh %s\"' -DBACK='\"$H/run/apps/backer/say\"' -DUA_STOP='\"true %s%.0s\"' -DLOG='\"$H/run/log\"' -DTRY='\"sh $H/run/start tester 1 trying\"' -o ../host-test own-app-test.c \$(pkg-config --cflags --libs libdrm egl glesv2 gbm freetype2 wayland-client) -lm -lpthread &&
 cd ../out && { python3 ../pretend-gps.py & } && O2RCA_FONTDIR=/home/soundwave/o2rca/share nice -n 5 timeout 120 ../host-test . 2>&1 | tail -25"
ssh -o BatchMode=yes "$W" "cat $H/out/1-app.ppm" > "$D/out/phone-1-app.ppm"
