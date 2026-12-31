"""Find, replace, go to, rename, lines, brackets: in Studio's own window with a real keyboard, on the hidden desktop."""
from pathlib import Path
src = (Path(__file__).resolve().parent / 'mouse-test.py').read_text().split("click(*spot(rows['button']))")[0].replace("'tmp-mouse'", "'tmp-editing'")
exec(compile(src, 'mouse-test.py', 'exec'))
def picture(win, name):
    for _ in range(9):   # in the middle of being laid out there is nothing to draw yet
        q = Gtk.WidgetPaintable.new(win); sn = Gtk.Snapshot(); q.snapshot(sn, win.get_width(), win.get_height()); node = sn.to_node()
        if node: return win.get_renderer().render_texture(node, None).save_to_png(str(T / name))
        spin(.1)
C, SH, AL = Gdk.KEY_Control_L, Gdk.KEY_Shift_L, Gdk.KEY_Alt_L
w.save(); w.project = None   # the window counts as empty, or the new app gets one of its own
w.new_app(); spin(.3); ask, e, go_ = w.asking; e.set_text('Edits'); go_(); spin(.6); f = w.project.forms['form1']; f.add('label', 55, 40); f.add('button', 55, 300); f.control('button1')['events'] = {'click': 'button1_click'}
CODE = '''class Song
{
	public string Title;
	public int Long;
	public Song(string t) { Title = t; }
}

List<Song> songs = new List<Song>();
int count = 0;

// Adds one more.
// Twice, if asked.
void add_one(string name, int times = 1)
{
	for (int i = 0; i < times; i++) songs.Add(new Song(name) { Long = i });
	count += times;
	label1.Text = $"{count} songs, count";
}

void button1_click(Control sender)
{
	add_one("Count me", 2);
	foreach (var s in songs) if (s.Long > 0) count--;
}
'''
OTHER = 'static class Tools\n{\n\tpublic static int Half(int count) => count / 2;\n\tpublic static Song Make() => new Song("count");\n}\n'
(w.project.folder / 'tools.cs').write_text(OTHER); w.project.save(); w.fill_files(); w.show_tab('code', 'form1'); b = w.buffer('form1'); b.set_text(CODE); spin(.9); v = w.view('form1'); t = lambda n='form1': w.text(n)
def put(where, off=0, n=0): i = t().index(where) + off; b.select_range(b.get_iter_at_offset(i), b.get_iter_at_offset(i + n)); v.grab_focus(); spin(.05)
def fresh(code=CODE): b.set_text(code); v.grab_focus(); spin(.05)
sel = lambda: (lambda x: x[0].get_text(x[1]) if x else '')(w.buffer(w.current()[1]).get_selection_bounds() or (lambda q: q.get_visible() and q.match())(w.pages[w.current()].bar)); cur = lambda: b.get_iter_at_mark(b.get_insert()).get_offset()
ok(f'no mistakes in it: {w.project.check("form1", t())}', not w.project.check('form1', t()))
# find
put('class', 0); bar = w.pages['code', 'form1'].bar; key(Gdk.KEY_f, C); spin(.15); ok('Ctrl+F opens it', bar.get_visible() and not bar.low.get_visible()); typ('count'); spin(.25); ok(f'the first one: {sel()!r}, {bar.said.get_text()}', sel() == 'count' and cur() == t().index('count') and bar.said.get_text() == '1 of 6'); picture(w, 'find.png')
key(Gdk.KEY_Return); spin(.1); ok('Enter: the next', cur() == t().index('count +=') and bar.said.get_text() == '2 of 6'); key(Gdk.KEY_Return, SH); spin(.1); ok('Shift+Enter: the one before', cur() == t().index('count')); key(Gdk.KEY_Return, SH); spin(.1); ok('around the end', bar.said.get_text() == '6 of 6')
bar.ways['case'].set_active(True); spin(.15); ok('capitals count: ' + bar.said.get_text(), bar.said.get_text().endswith('5')); bar.ways['case'].set_active(False); bar.ways['pattern'].set_active(True); bar.words.set_text(r'\bs\w+s\b'); spin(.2); ok('a pattern: ' + bar.said.get_text(), bar.said.get_text().endswith('4')); bar.words.set_text('('); spin(.1); ok('half a pattern: ' + bar.said.get_text(), 'whole' in bar.said.get_text()); bar.ways['pattern'].set_active(False)
bar.words.set_text('nowhere'); spin(.1); ok('nothing', bar.said.get_text() == 'nothing'); bar.words.set_text('Long'); spin(.1); key(Gdk.KEY_Escape); spin(.1); ok('Esc: back in the code', not bar.get_visible() and v.has_focus()); key(Gdk.KEY_F3); spin(.1); ok('F3 goes on without the bar: ' + sel(), sel().lower() == 'long' and not bar.get_visible())
# replace
put('times', 0, 5); key(Gdk.KEY_h, C); spin(.15); ok(f'Ctrl+H takes what is chosen: {bar.low.get_visible()} {bar.words.get_text()} {bar.said.get_text()}', bar.low.get_visible() and bar.words.get_text() == 'times' and bar.said.get_text() == '1 of 3'); bar.put.set_text('often'); bar.put.grab_focus(); key(Gdk.KEY_Return); spin(.1); ok('one', t().count('often') == 1 and bar.said.get_text() == '1 of 2'); picture(w, 'replace.png'); bar.replace_all(); spin(.1); ok('all', t().count('often') == 3 and 'times' not in t()); key(Gdk.KEY_Escape); spin(.1); key(Gdk.KEY_z, C); key(Gdk.KEY_z, C); spin(.1); ok('two undos', t() == CODE)
# all files
put('count', 0, 5); key(Gdk.KEY_f, C, SH); spin(.3); ev = w.everywhere; ok(f'all files: {ev.said.get_text()}', w.bottom.get_nth_page(w.bottom.get_current_page()) is ev and ev.said.get_text() == '9 in 2 files'); picture(w, 'everywhere.png'); ev.go(ev.list.get_row_at_index(7)); spin(.2); ok('a click goes there', w.current() == ('code', 'tools.cs') and sel() == 'count')
key(Gdk.KEY_Left, AL); spin(.2); ok(f'Alt+Left comes back: {w.current()}', w.current() == ('code', 'form1')); key(Gdk.KEY_Right, AL); spin(.2); ok(f'Alt+Right goes again: {w.current()}', w.current() == ('code', 'tools.cs')); w.show_tab('code', 'form1')
ev.ways['word'].set_active(True); ev.ways['case'].set_active(True); ev.words.set_text('Song'); ev.put.set_text('Tune'); ev.replace_all(); spin(.1); ok(f'replace in all: {w.status.get_text()}', 'Song' not in t() + t('tools.cs') and 'songs' in t() and '7 replaced in 2 files' in w.status.get_text()); fresh(); w.buffer('tools.cs').set_text(OTHER); ev.ways['word'].set_active(False); ev.ways['case'].set_active(False); ev.words.set_text(''); spin(.3)
# to where it is made
put('add_one("C'); key(Gdk.KEY_F12); spin(.2); ok('F12: a method', sel() == 'add_one' and cur() == t().index('add_one(string')); key(Gdk.KEY_F12); spin(.2); ok(f'there already: its uses. {ev.said.get_text()}', ev.said.get_text() == 'add_one: 2 places'); put('s.Long', 2); key(Gdk.KEY_F12); spin(.15); ok('a field', cur() == t().index('Long;')); put('(s.Long', 1); key(Gdk.KEY_F12); spin(.15); ok('a local', cur() == t().index('s in songs')); put('label1'); key(Gdk.KEY_F12); spin(.3); ok('a control: in the designer', w.current() == ('design', 'form1') and w.canvases['form1'].sel == ['label1'])
key(Gdk.KEY_Left, AL); spin(.2); w.show_tab('code', 'form1'); spin(.1); r = v.get_iter_location(b.get_iter_at_offset(t().index('add_one("C') + 2)); x, y = v.buffer_to_window_coords(Gtk.TextWindowType.WIDGET, r.x + 3, r.y + 6); do('NotifyKeyboardKeysym', '(ub)', C, True); click(*spot(v, x, y)); do('NotifyKeyboardKeysym', '(ub)', C, False); spin(.2); ok('Ctrl and a click', cur() == t().index('add_one(string'))
w.show_tab('code', 'tools.cs'); b2 = w.buffer('tools.cs'); b2.place_cursor(b2.get_iter_at_offset(t('tools.cs').index('Song Make'))); w.define(); spin(.15); ok('into another file', w.current() == ('code', 'form1') and sel() == 'Song')
# rename
def name(new): spin(.15); a, e_, g = w.asking; e_.set_text(new); g(); spin(.2)
put('count += '); key(Gdk.KEY_F2); name('all'); ok(f'a variable, also in $"{{ }}": {w.status.get_text()}', t() == CODE.replace('int count', 'int all').replace('count +=', 'all +=').replace('{count}', '{all}').replace('count--', 'all--') and t('tools.cs') == OTHER); fresh()
put('name, int'); key(Gdk.KEY_F2); name('who'); ok('a local only in its method', t() == CODE.replace('string name', 'string who').replace('Song(name)', 'Song(who)')); fresh(); put('Song\n'); key(Gdk.KEY_F2); name('Tune'); ok(f'a class, in both files {w.status.get_text()} {[t()[i-15:i+9] for i in range(len(t())) if t().startswith(chr(83)+chr(111)+chr(110)+chr(103), i)]} {t(chr(116)+chr(111)+chr(111)+chr(108)+chr(115)+chr(46)+chr(99)+chr(115))}', 'Song' not in t() + t('tools.cs') and 'Tune Make' in t('tools.cs') and 'songs' in t()); fresh(); w.buffer('tools.cs').set_text(OTHER)
put('Long;'); key(Gdk.KEY_F2); name('Seconds'); ok(f'a field, also in new {{ }}: {w.status.get_text()}', 'Long' not in t() and t().count('Seconds') == 3); fresh(); w.asking = None; put('Title;'); key(Gdk.KEY_F2); spin(.2); ok('a name others have too: ' + w.status.get_text(), not w.asking and 'one by one' in w.status.get_text() and ev.places)
put('button1_click'); key(Gdk.KEY_F2); name('more'); ok('what a button calls', f.control('button1')['events'] == {'click': 'more'} and 'void more(' in t()); put('label1'); key(Gdk.KEY_F2); name('counter'); ok('a control, also in $"{ }"', [c['name'] for c in f.controls] == ['counter', 'button1'] and 'counter.Text' in t() and w.current() == ('code', 'form1')); w.asking = None; put('songs.Add', 6); key(Gdk.KEY_F2); spin(.2); ok('not mine: ' + w.status.get_text(), not w.asking); put('count = 0'); key(Gdk.KEY_F2); name('songs'); spin(.1); ok('taken', 'int count' in t() and w.asking[0].get_mapped()); w.asking[0].destroy(); spin(.1)
fresh(); f.control('counter')['name'] = 'label1'; f.control('button1')['events']['click'] = 'button1_click'; w.save(); prog, errs, out = w.project.build(); ok(f'it builds: {errs}', prog)
# lines
put('count += times'); key(Gdk.KEY_slash, C); spin(.05); ok('Ctrl+/', '\t// count += times;' in t()); key(Gdk.KEY_slash, C); spin(.05); ok('and back', t() == CODE); i = t().index('for (int'); b.select_range(b.get_iter_at_offset(i), b.get_iter_at_offset(t().index('\tlabel1'))); key(Gdk.KEY_slash, C); spin(.05); ok('three lines', t().count('\n\t// ') == 2 and '\tlabel1' in t()); key(Gdk.KEY_z, C); spin(.05); ok('one undo', t() == CODE)
put('count = 0'); key(Gdk.KEY_d, C); spin(.05); ok('Ctrl+D', t().count('int count = 0;\n') == 2); key(Gdk.KEY_k, C, SH); spin(.05); ok('Ctrl+Shift+K', t() == CODE); put('int count'); key(Gdk.KEY_Up, AL); spin(.05); ok('Alt+Up', t().index('int count') < t().index('List<Song>')); key(Gdk.KEY_Down, AL); spin(.05); ok('Alt+Down', t() == CODE)
fresh(CODE.replace('\t', '  ').replace('// Adds', '     // Adds')); w.toggle_break('form1', 16); key(Gdk.KEY_f, SH, AL); spin(.1); ok('tidy: ' + w.status.get_text(), t() == CODE and w.project.breaks.get('form1', w.breaks()) in ([16], [('form1.cs', 16)])); w.toggle_break('form1', 16)
# brackets
fresh('void f()\n'); b.place_cursor(b.get_end_iter()); typ('{\n'); spin(.05); ok('{ and Enter: ' + repr(t()), t() == 'void f()\n{\n\t\n}'); typ('if (a'); ok('( brings its )', t().endswith('\tif (a)\n}')); typ(')\n'); typ('x = "b'); ok('and " its "', t().endswith('\n\t\tx = "b"\n}')); typ('";\n'); typ('y[0'); typ('];\n'); ok('one line in an if, then back: ' + repr(t()), t() == 'void f()\n{\n\tif (a)\n\t\tx = "b";\n\ty[0];\n\t\n}')
typ('}'); spin(.05); ok('} goes to the one there is: ' + repr(t()), t() == 'void f()\n{\n\tif (a)\n\t\tx = "b";\n\ty[0];\n}' and cur() == len(t())); fresh('int a'); b.place_cursor(b.get_end_iter()); typ(' = ('); key(Gdk.KEY_BackSpace); spin(.05); ok('Backspace takes both', t() == 'int a = '); typ("\"it's"); ok('no pair inside a text: ' + repr(t()), t() == 'int a = "it\'s"')
fresh('a = b;'); put('b'); b.select_range(b.get_iter_at_offset(4), b.get_iter_at_offset(5)); typ('('); ok('around what is chosen', t() == 'a = (b);' and sel() == 'b'); fresh('{\n\tif (a)\n\t{\n\t\tb();\n\t\t'); b.place_cursor(b.get_end_iter()); typ('}'); ok('a } finds its place: ' + repr(t()), t().endswith('\t\tb();\n\t}'))
fresh('int f(int n)\n{\n\tswitch (n)\n\t{\n\t\tcase 1:'); b.place_cursor(b.get_end_iter()); typ('\nx'); ok('behind case', t().endswith('case 1:\n\t\t\tx')); fresh('string s = $"a'); b.place_cursor(b.get_end_iter()); typ('{n'); ok('{ } in $"": ' + repr(t()), t() == 'string s = $"a{n}')
# palette, line, letters, tabs, tips, the same word
fresh(); key(Gdk.KEY_p, C); spin(.3); pop, pe, rows_ = w.pal; typ('addo'); spin(.15); ok('Ctrl+P: ' + str(rows_.get_row_at_index(0) and rows_.get_row_at_index(0).get_child().get_first_child().get_text()), rows_.get_row_at_index(0).get_child().get_first_child().get_text() == 'add_one'); picture(pop, 'palette.png'); key(Gdk.KEY_Return); spin(.3); ok('goes there', sel() == 'add_one')
key(Gdk.KEY_g, C); spin(.3); typ('9\n'); spin(.3); ok(f'Ctrl+G: {w.spot.get_text()}', w.spot.get_text() == 'line 9, 1'); key(Gdk.KEY_equal, C); spin(.05); ok('bigger', w.bigness == 15); key(Gdk.KEY_0, C); spin(.05); ok('as usual', w.bigness == 14)
put('count += ', 2); spin(.35); same = [i for i in range(len(t())) if any(x.get_property('name') == 'same' for x in b.get_iter_at_offset(i).get_tags())]; ok(f'the same word lights up: {len(same)}', len(same) == 20); picture(w, 'code.png')
class Tip: set_text = lambda s, x: setattr(s, 'x', x); set_markup = set_text
def tip(where, off=1): r = v.get_iter_location(b.get_iter_at_offset(t().index(where) + off)); q = Tip(); q.x = None; w.tip_value('form1', v, *v.buffer_to_window_coords(Gtk.TextWindowType.WIDGET, r.x + 2, r.y + 5), q); return q.x
ok(f'over a method: {tip("add_one(" + chr(34))!r}', tip('add_one("') == 'Adds one more.\nTwice, if asked.\nvoid add_one(string name, int times = 1)'); ok(f'over a control: {tip("label1")}', 'form1' in (tip('label1') or '')); ok(f'over a local: {tip("times;")}', 'int times' in (tip('times;') or '')); b.set_text(CODE.replace('count += times', 'count += "a"')); spin(1.5); ok(f'over a mistake: {tip(chr(34) + "a" + chr(34))}', 'int' in (tip('"a"') or '')); fresh(); spin(.1)
r = v.get_iter_location(b.get_iter_at_offset(t().index('add_one("C') + 2)); x, y = v.buffer_to_window_coords(Gtk.TextWindowType.WIDGET, r.x + 3, r.y + 6); click(*spot(v, x, y), b=0x111); spin(.3); ok('the right button takes the cursor along', abs(cur() - t().index('add_one("C') - 2) <= 1); picture(w, 'menu.png'); key(Gdk.KEY_Escape); spin(.1)
w.save(); n0 = w.tabs.get_n_pages(); w.show_tab('code', 'form1'); put('count--'); at0 = cur(); folder = w.project.folder; now = w.current(); w.load(folder); spin(.4); b = w.buffer('form1'); v = w.view('form1'); ok(f'the same tabs next time: {w.tabs.get_n_pages()} {w.current()}', w.tabs.get_n_pages() == n0 and w.current() == now and cur() == at0); key(Gdk.KEY_w, C); spin(.1); ok('Ctrl+W', w.tabs.get_n_pages() == n0 - 1); a_ = w.current(); key(Gdk.KEY_Tab, C); spin(.1); ok('Ctrl+Tab', w.current() != a_)
def all_of(x):
    c = x.get_first_child()
    while c: yield c; yield from all_of(c); c = c.get_next_sibling()
eb = next(x for x in all_of(w.get_titlebar()) if isinstance(x, Gtk.MenuButton) and x.get_label() == 'Edit'); w.unfullscreen(); w.unmaximize(); spin(.6); print('the bar needs', w.get_titlebar().measure(Gtk.Orientation.HORIZONTAL, -1)[:2]); picture(w, 'top.png'); eb.popup(); spin(.4); ok('the Edit menu', eb.get_popover().get_mapped()); picture(eb.get_popover(), 'edit.png'); eb.popdown(); spin(.1)
names_ = {k for k, _ in S.editing.KEYS}; ok('every line of the menu does something', all(a in names_ for part in S.editing.MENU for _, a in part) and all(w.lookup_action(k) for k in names_))
print(n, 'checks,', bad, 'failed'); sys.stdout.flush(); os._exit(bad > 0)
