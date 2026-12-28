"""F1, the help window, inserting a demo, and the tips of the toolbox, with a real mouse on a hidden desktop."""
import re, sys
from pathlib import Path
src = (Path(__file__).resolve().parent / 'mouse-test.py').read_text().split("click(*spot(rows['button']))")[0].replace("'tmp-mouse'", "'tmp-helpwin'")
exec(compile(src, 'mouse-test.py', 'exec'))
def picture(win, name):
    q = Gtk.WidgetPaintable.new(win); sn = Gtk.Snapshot(); q.snapshot(sn, win.get_width(), win.get_height()); win.get_renderer().render_texture(sn.to_node(), None).save_to_png(str(T / name))
go(*spot(rows['keypad'])); spin(.7); ok('no tip yet', not getattr(w, 'tip', None)); spin(1.2); ok('a tip after a second', w.tip and w.tip.get_mapped()); picture(w.tip, 'tip.png')
go(*spot(rows['slider'])); ok('it goes with the mouse', not w.tip); spin(1.4); ok('the next one', w.tip); w.help(); spin(.3); ok('F1 on a tip', w.helper.page.kind == 'slider' and not w.tip); w.helper.close(); spin(.3); go(*spot(rows['switch'])); click(*spot(rows['button'])); ok('and with a click', not w.tip and w.tool == 'button'); go(*f(300, 500)); but(True); but(False); spin(.3); go(*spot(rows['wave'], 20)); 
click(*f(300, 520)); ok('a button', c.sel == ['button1']); key(Gdk.KEY_F1); spin(.6); h = w.helper; ok('F1 on a button', h.is_visible() and h.page.kind == 'button'); picture(h, 'help-button.png')
said = w.insert_demo(next(b[1] for b in h.page.blocks if b[0] == 'code')); spin(.3); t = w.text('form1'); ok('inserted: ' + said, said == 'Inserted' and 'void button1_click' in t and c.form.control('button1')['events'] == {'click': 'button1_click'} and w.current() == ('code', 'form1'))
ok('not twice', w.insert_demo('void button1_click(Control *sender)\n{\n}') == 'It is there already')
b = w.buffer('form1'); a = b.get_iter_at_offset(t.index('toast(')); b.place_cursor(a); w.help(); ok('F1 on a word: ' + h.page.title, h.page.title.startswith('Messages')); a = b.get_iter_at_offset(t.index('button1_click') + 3); b.place_cursor(a); w.help(); ok("F1 on a control's function", h.page.kind == 'button')
b.place_cursor(b.get_end_iter()); ok('single lines go into a function', 'function' in w.insert_demo('toast("x");')); a = b.get_iter_at_offset(t.index('\ttoast(')); b.place_cursor(a); ok('there they do', w.insert_demo('int a = 1;\nset_text(button1, "%d", a);') == 'Inserted'); w.insert_demo('#include "form2.h"\n#include <time.h>\n\nstatic int demo_n;\n\nvoid timer1_tick(Control *sender)\n{\n}'); t = w.text('form1'); print(t)
ok('includes on top', t.startswith('#include "form1.h"\n#include "form2.h"\n#include <time.h>\n')); ok('it says what is missing', 'timer1' in w.status.get_text())
h.find.set_text('wifi'); spin(.2); h.first(); spin(.3); ok('search: ' + h.page.title, 'commands' in h.page.title); picture(h, 'help-wifi.png'); was = h.page; h.go_back(); ok('back', h.page is not was)
for p in h.pages: h.show(p); spin(.02)
ok('every page opens', True); h.close(); spin(.2); ok('closed, and back again', not h.is_visible()); w.help('canvas'); ok('again', h.is_visible() and h.page.kind == 'canvas'); spin(.4); picture(h, 'help-canvas.png')
print(n, 'checks,', bad, 'failed'); sys.stdout.flush(); os._exit(bad > 0)
