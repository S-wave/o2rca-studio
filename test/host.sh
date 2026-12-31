#!/bin/bash
# The shell's page for own apps, with a real app, in a sandbox: its /run, /persist and the rest are folders here.
set -eu; cd "$(dirname "$0")"; SH=${SHELL_SRC:-$HOME/o2rca-night/own-apps/shell}; S=$HOME/o2rca-night/agents/shell; D=$PWD/tmp-host; R=$D/run; X=$D/src
rm -rf "$D"; mkdir -p "$X" "$D/out" $R/{persist/o2rca,run,tmp,sys,home/.config,bl,apps/tester,apps/backer,apps/player,apps/caller}; cp "$SH"/*.[ch] "$X/"
python3 make-tester.py "$D"
cat > $R/start <<E
#!/bin/sh
cd $R/apps/\$1 && O2APP_NMEA=10987 O2APP_PLAYER='exec python3 $PWD/pretend-speaker.py' O2APP_SOCK=$R/run/app.sock O2APP_ID=\$1 O2APP_TRY=\${2:-0} O2APP_NAME=\${3:-} O2RCA_FONTDIR=$S/fonts setsid ./app >> $R/log 2>&1 &
E
cat > $R/gnss.sh <<E
#!/bin/sh
# the pretend receiver's switch
[ "\$1" = start ] && echo on > $R/gnss
[ "\$1" = stop ] && mv $R/gnss $R/gnss-was
E
printf 'name Backer\nicon 46\nslot 7\nback 1\n' > $R/apps/backer/tile
printf 'name Player\nslot 8\nback 1\n' > $R/apps/player/tile
[ "${1:-}" != calls ] || printf 'name Caller\nslot 9\nback 1\n' > $R/apps/caller/tile
printf 'name My tester\nicon 46\nslot 3\n' > $R/apps/tester/tile; mkdir -p $R/apps/bad $R/apps/BAD; printf 'name x\nslot 24\n' > $R/apps/bad/tile; printf 'name x\nslot 5\n' > $R/apps/BAD/tile
cd "$X"; sed -i -e "s#\"/home/soundwave\"#\"$R/home\"#g; s#\"/home/soundwave/#\"$R/home/#g; s#\"/persist/#\"$R/persist/#g; s#\"/run/#\"$R/run/#g; s#/tmp/o2rca-shot#$R/tmp/o2rca-shot#g; s#\"/sys/class/power_supply/#\"$R/sys/#g; s#\"/sys/class/backlight/#\"$R/bl/#g" *.h *.c
sed -i -e 's#"systemctl #"true systemctl #g; s#; systemctl #; true systemctl #g; s#sudo #true sudo #g' *.h *.c
set -o pipefail; gcc -fdiagnostics-plain-output -w -g -O1 ${SAFE:-} -DO2RCA_DRM -DUA_DIR="\"$R/apps\"" -DUA_SOCK="\"$R/run/app.sock\"" -DUA_USER="$(id -u)" -DUA_START="\"sh $R/start %s%.0s\"" -DUA_CALM=2 -DUA_GNSS="\"$R/gnss\"" -DUA_GNSS_DO="\"sh $R/gnss.sh %s\"" -DBACK="\"$R/apps/backer/say\"" -DUA_STOP='"true %s%.0s"' -DLOG="\"$R/log\"" -DTRY="\"sh $R/start tester 1 trying\"" \
 -I$S/inc -I$S/inc/libdrm -I$S/inc/freetype2 -I$HOME/o2rca-night/agents/battery/inc -o "$D/host-test" own-app-test.c -l:libEGL.so.1 -l:libGLESv2.so.2 -l:libgbm.so.1 -l:libdrm.so.2 -l:libfreetype.so.6 -l:libwayland-client.so.0 -l:libcrypt.so.2 -lm -lpthread
[ "${1:-}" != calls ] || { cd "$D/out"; mkdir -p calls; O2RCA_FONTDIR=$S/fonts timeout 90 "$D/host-test" calls calls 2>&1 | tail -30; exit; }
python3 ../../pretend-gps.py & cd "$D/out"; mv $R/apps/player $R/player; [ "${1:-}" = media ] || O2RCA_FONTDIR=$S/fonts timeout 90 "$D/host-test" . 2>&1 | tail -30; [ "${1:-}" = pages ] || { mv $R/player $R/apps/player; mkdir -p media; O2RCA_FONTDIR=$S/fonts timeout 90 "$D/host-test" media media 2>&1 | tail -30; }
