#!/bin/bash
# Every control, drawn by the shell, in the shell's colours: pictures to look at. Run controls-test.py and host.sh first.
set -eu; cd "$(dirname "$0")"; D=$PWD/tmp-host; R=$D/run; S=$HOME/o2rca-night/agents/shell
python3 - "$D" <<'P'
import shutil, sys; from pathlib import Path
sys.path.insert(0, '..'); import project as P
D = Path(sys.argv[1]); p = P.Project(Path('tmp-controls/all').resolve())
for n in p.forms: p.start = n; prog, e, said = p.build(); shutil.copy(prog, D / ('g-' + n))
shutil.copytree(Path.home() / 'o2rca-apps/counter', D / 'counter', dirs_exist_ok=True); prog, e, said = P.Project(D / 'counter').build(); shutil.copy(prog, D / 'g-own')
P
cat > $R/start <<X
#!/bin/sh
cd $R/apps/tester && O2APP_SOCK=$R/run/app.sock O2APP_ID=tester O2APP_NAME=tester O2RCA_FONTDIR=$S/fonts setsid $D/g-\$(cat $R/which) >> $R/log 2>&1 &
X
mkdir -p $R/apps/tester; printf 'name My tester\nicon 46\nslot 3\n' > $R/apps/tester/tile; cd "$D/out"
O2RCA_FONTDIR=$S/fonts timeout 60 "$D/host-test" . gallery $R/which
