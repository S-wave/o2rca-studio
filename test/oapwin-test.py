"""The window for an .oap, with a phone that is a folder here. On the hidden desktop."""
from pathlib import Path
src = (Path(__file__).resolve().parent / 'phone-test.py').read_text().split("w.where.set_selected(1)")[0].replace("'tmp-phonewin'", "'tmp-oapwin'")
exec(compile(src, 'phone-test.py', 'exec'))
import zipfile, phone as Far, oap
shell = subprocess.Popen([str(HERE / 'fake-phone.py'), '--shell']); spin(.4)
w.make_oap(); spin(.5); m = w.making; note = m['note'].get_text; ok('starts with its name and 1.0', m['name'].get_text() == 'Hello World' and m['version'].get_text() == '1.0' and m['go'].get_sensitive()); ok('no warning', not m['care'].get_visible())
m['version'].set_text('one'); ok('a version is numbers: ' + note(), 'numbers' in note() and not m['go'].get_sensitive()); shot(m['window'], 'wrong.png'); m['version'].set_text('1.2'); ok('and then it is quiet', not m['note'].get_visible() and m['go'].get_sensitive())
m['name'].set_text('Tea timer'); m['icon'].set_selected(P.ICONS.index('sun') + 1); m['by'].set_text('Test Maker'); m['about'].set_text('Tells you when the tea is ready.'); shot(m['window'], 'oap.png'); ok('kept', m['keep']() and w.project.version == '1.2' and S.BY.read_text() == 'Test Maker\n' and oap.file_name(w.project) == 'tea-timer-1.2.oap')
F = T / 'tea.oap'; m['act'](T / 'tea'); ok('made: ' + note(), spin(40, lambda: 'is made' in note())); ok('the file', F.exists() and zipfile.ZipFile(F).read('app')[:4] == b'\x7fELF'); shot(m['window'], 'made.png')
m['code'].set_active(True); os.environ['O2_PHONE'] = '/bin/false'; F.unlink(); m['act'](F); ok('with its code it needs no phone: ' + note(), spin(40, lambda: F.exists() and not w.busy)); ok('code in it', 'code.tar.gz' in zipfile.ZipFile(F).namelist()); m['window'].close(); spin(.3)
p = w.project.code_path('form1'); p.write_text(p.read_text() + '\nstatic const char *api_key = "sk-or-v1-0123456789abcdef0123";\n'); w.load(P.Project(w.project.folder)); spin(.5); w.make_oap(); spin(.4); c = w.making['care']
ok('a key in the code: ' + c.get_text(), c.get_visible() and 'form1.c, line ' in c.get_text() and 'sk-or' not in c.get_text()); shot(w.making['window'], 'care.png'); ok('the names are still there', w.making['about'].get_text().startswith('Tells') and w.making['by'].get_text() == 'Test Maker'); w.making['window'].close()
shell.terminate(); print(n, 'checks,', bad, 'failed'); sys.exit(bad > 0)
