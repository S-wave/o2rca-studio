import shutil, sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent)); import project as P
D = Path(sys.argv[1]); p = P.Project.new(D / 'tester', 'tester'); f = p.forms['form1']
f.add('button', 55, 380)['events']['click'] = 'hit'; s = f.add('switch', 555, 380, 470, 110); s['text'] = 'light'; s['events']['changed'] = 'lit'
b = f.add('button', 55, 580); b['text'] = 'second'; b['events']['click'] = 'second'; b = f.add('button', 55, 780, 300); b['text'] = 'fall'; b['events']['click'] = 'fall'
l = f.add('list', 455, 580, 570, 1200); l['rows'] = [f'row {i}' for i in range(40)]; l['events']['changed'] = 'chosen'; t = f.add('textbox', 55, 1900); t['anchor'] = 'left,right,bottom'; t['events']['changed'] = 'typed'
t['w'] = 725; b = f.add('button', 800, 1900, 225, 110); b['anchor'] = 'right,bottom'; b['events']['click'] = 'beside'
g = p.add_form(); g.title = 'second'; [g.add('label', 55, 1400 + i * 100, 970, 90).update(text=s, heading=1, fontsize=9, letterwidth=w) for i, (w, s) in enumerate(((100, 'vex 0789'), (50, 'vex 0789 boot'), (22, 'boot drive vex 0789'), (0, 'little bluetooth vex 0789')))]; g.add('tile', 55, 1800, 470, 200).update(text='bluetooth lab', heading=1, fontsize=9); g.events['load'] = 'loaded'; b = g.add('button', 55, 400); b['events']['click'] = 'asks'
p.code_path('form1').write_text('''#include "form1.h"
#include "form2.h"
static int n;
void hit(Control *sender) { printf("click %d\\n", ++n); }
void lit(Control *sender) { printf("switch %d\\n", sender->checked); }
void second(Control *sender) { show_form(form2); }
void beside(Control *sender) { printf("beside\\n"); }
void fall(Control *sender) { Control *c = sender->tag; c->x = 1; }
void chosen(Control *sender) { printf("row %d\\n", sender->selected); }
void typed(Control *sender) { printf("typed %s\\n", sender->text); if (!strcmp(sender->text, "wide")) sender->form->fullscreen = 1; else sender->form->fullscreen = 0; }
''')
p.code_path('form2').write_text('#include "form2.h"\nvoid loaded(Form *form) { printf("two\\n"); }\nstatic void said(int i) { printf("said %d\\n", i); toast("thanks %d", i); }\nvoid asks(Control *c) { ask(said, "yes,no", "Really?\\nIt cannot be undone."); }\n')
prog, errs, said = p.build()
if not prog: sys.exit(said + repr(errs))
shutil.copy(prog, D / 'run/apps/tester/app')
p = P.Project.new(D / 'backer', 'backer'); f = p.forms['form1']; f.title = ''; f.events['load'] = 'loaded'; c = f.add('canvas', 0, 200, 1080, 1500); c['events'] = {'paint': 'drawn', 'touch': 'touched', 'pinch': 'grew'}
b = f.add('button', 55, 1800); b['events']['click'] = 'where'; t = f.add('timer'); t['interval'] = 100; t['events']['tick'] = 'tick'
p.code_path('form1').write_text(r'''#include "form1.h"
#include <stdio.h>
#include <string.h>
static double size = 200; static int cx = 500, cy = 700;
static void opened(const char *title) { printf("opened %s\n", title); }
void loaded(Form *form) { on_notification(opened); printf("loaded %d\n", app_visible()); }
void drawn(Control *c) { draw_box(cx - size, cy - size, 2 * size, 2 * size, grey(200)); }
void touched(Control *c) { printf("touch %d\n", c->touch_down); }
void grew(Control *c) { size *= c->pinch; cx += c->pan_x; cy += c->pan_y; printf("size %.0f at %d %d\n", size, c->pinch_x, c->pinch_y); }
static void moved(const Place *p) { printf("place %d %d %d %.4f %.4f\n", p->refused, p->sure, p->satellites, p->lat, p->lon); }
void where(Control *c) { gps_start(moved); }
void tick(Control *c)
{
    if (rename("say", "said")) return; const char *w = read_file("said"), *slash = strchr(w, '/');
    if (*w == '!') *(volatile int *)0 = 1;
    notify(slash ? format_text("%.*s", (int)(slash - w), w) : "", "%s", slash ? slash + 1 : w);
}
''')
prog, errs, said = p.build()
if not prog: sys.exit(said + repr(errs))
shutil.copy(prog, D / 'run/apps/backer/app')
# one with a media activity: what is written into its file "do" it does
p = P.Project.new(D / 'player', 'player'); f = p.forms['form1']; f.events['load'] = 'loaded'; c = f.add('activity'); c['hint'] = 'previous play next seek like shuffle repeat lyrics artist album keep'; c['events'] = {'click': 'tapped', 'changed': 'moved'}
t = f.add('timer'); t['interval'] = 30; t['events']['tick'] = 'tick'
p.code_path('form1').write_text(r'''#include "form1.h"
void loaded(Form *form) { printf("player\n"); }
void tapped(Control *c) { printf("key %c playing %d like %d shuffle %d repeat %d at %d\n", c->key, c->checked, mark_of(c, "like"), mark_of(c, "shuffle"), mark_of(c, "repeat"), c->value); }
void moved(Control *c) { printf("sought %d\n", c->value); }
void tick(Control *t)
{
	if (rename("do", "doing")) return; const char *w = read_file("doing");
	if (!strncmp(w, "own", 3)) { set_text(activity1, "A song\tof its own"); set_sub(activity1, "Somebody"); set_album(activity1, "An album"); set_picture(activity1, app_file("cover.png")); set_words(activity1, "[ar: x]\n[00:31.00][00:35.5]twice sung\n[00:33.2]in <00:33.9>between\n"); activity1->max = 200; activity1->value = 30; activity1->checked = 1; }
	else if (!strncmp(w, "radio", 5)) { set_buttons(activity1, "play"); set_text(activity1, "Radio"); set_sub(activity1, "%s", ""); set_album(activity1, "%s", ""); set_picture(activity1, ""); activity1->max = 0; }
	else if (!strncmp(w, "bare", 4)) set_buttons(activity1, "");
	else if (!strncmp(w, "jump", 4)) activity1->value = atoi(w + 5);
	else if (!strncmp(w, "wait", 4)) activity1->checked = 0;
	else if (!strncmp(w, "go", 2)) activity1->checked = 1;
	else if (!strncmp(w, "file", 4)) { set_buttons(activity1, "play seek"); set_text(activity1, "%s", ""); sound_play(app_file("tone 1.wav")); }
	else if (!strncmp(w, "off", 3)) activity1->enabled = 0;
	else if (!strncmp(w, "on", 2)) activity1->enabled = 1;
	else if (!strncmp(w, "stop", 4)) sound_stop();
	else if (!strncmp(w, "all", 3)) set_buttons(activity1, "previous play next seek like shuffle repeat lyrics artist album keep");
	else if (!strncmp(w, "fall", 4)) *(volatile int *)0 = 1;
	else if (!strncmp(w, "where", 5)) printf("where %d of %d playing %d\n", activity1->value, activity1->max, activity1->checked);
}
''')
prog, errs, said = p.build()
if not prog: sys.exit(said + repr(errs))
shutil.copy(prog, D / 'run/apps/player/app')
import subprocess; F = D / 'run/apps/player/files'; F.mkdir(exist_ok=True)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'testsrc=s=640x360', '-frames:v', '1', str(F / 'cover.png')], check=True); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'sine=d=12', '-ar', '48000', str(F / 'tone 1.wav')], check=True)

# one that calls: what is written into its file "do" it does
p = P.Project.new(D / 'caller', 'caller'); f = p.forms['form1']; f.events['load'] = 'loaded'; c = f.add('call'); c['hint'] = 'mute hold keypad'; c['events'] = {'click': 'tapped', 'changed': 'moved'}
t = f.add('timer'); t['interval'] = 30; t['events']['tick'] = 'tick'
p.code_path('form1').write_text(r'''#include "form1.h"
#include <unistd.h>
void loaded(Form *form) { printf("caller\n"); }
void tapped(Control *c) { printf("key %c muted %d\n", c->key, c->checked); }
static int deaf;
void moved(Control *c) { printf("now %d by %c\n", c->value, c->key); if (deaf && c->value == CALL_NONE) { sleep(9); _exit(0); } }
void tick(Control *t)
{
	if (rename("do", "doing")) return; const char *w = read_file("doing");
	if (!strncmp(w, "face", 4)) set_picture(call1, app_file("cover.png"));
	else if (!strncmp(w, "deaf", 4)) deaf = 1;
	else if (!strncmp(w, "mute", 4)) call1->checked = !call1->checked;
	else if (!strncmp(w, "bare", 4)) set_buttons(call1, "");
	else if (!strncmp(w, "gone", 4)) call1->enabled = 0;
	else if (!strncmp(w, "fall", 4)) *(volatile int *)0 = 1;
	else if (*w >= '0' && *w <= '5') { char who[60] = ""; sscanf(w + 1, " %59[^\n]", who); if (*who) set_text(call1, "%s", who); set_sub(call1, "voice call"); call1->enabled = 1; call1->value = *w - '0'; }
}
''')
prog, errs, said = p.build()
if not prog: sys.exit(said + repr(errs))
shutil.copy(prog, D / 'run/apps/caller/app'); (D / 'run/apps/caller/files').mkdir(exist_ok=True); shutil.copy(F / 'cover.png', D / 'run/apps/caller/files/cover.png')
