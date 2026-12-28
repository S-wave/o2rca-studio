# How O²RCA Studio works

- `studio.py` the window. `project.py` forms as text, the glue around them, building.
- `runtime/` what every app shares: `o2app.h` is all an app may use; `o2app.c` draws and turns touches into events.
- `runtime/shell/` letters, emoji and icons, copied from the shell by `sync-shell.sh`. `fonts/` come with it.
- An app is a folder in `~/o2rca-apps`: `app.o2app`, and a `.form` and a `.c` for each form. `build/` can be deleted.
- `hints.py` what the code editor offers while you type (Tab puts it in). It knows the functions and fields from the tables "Every ..." in `help/5-book.md`: name, what it does, a line that uses it; `test/help-test.py` compiles those lines, `test/hints-test.py` types on a hidden desktop.
- `debugger.py` breakpoints: the talk with gdb (its MI writing) and the Debugger tab. The app holds itself at the start (`runtime/falls.h`, `hold_for_debugger`); on the phone it brings its own gdbserver behind `debug.sock` and gdb runs there over ssh. `test/debugger-test.py` here, `test/debugger-live.py` on the real phone (shows a small app there for a minute).
- `help/*.md` the help: F1 in Studio (`helpwin.py`), the tips of the toolbox, and the one long document (`python3 helptext.py > help.html`, or *Everything on one page* in the help window); its chapters on C and on how it all works are `5-book.md`. `test/help-test.py` compiles every demo and sees that no control, property or function is missing.
- Tests: `test/app-test.py` (no window), `test/hidden-desktop.sh python3 test/window-test.py` and `.../mouse-test.py` (never on the real screen).

Not there yet: the phone's own hardware, opening the shell's own pages.

## What an app can do
All of it is in `runtime/o2app.h`, each with a line of explanation.
- 43 controls (`KINDS` in `project.py`, drawn in `runtime/controls.h`): everything the shell's own pages are made of. *DrawList* is the free one: say how many rows, draw a row in its Paint event. *Canvas* is wholly your own.
- `runtime/world.h`: the internet (`fetch`, `fetch_with`, `download`), connections that stay open (`open_socket`), other programs (`run_command`, `start_program`), Python beside the app (*Add Python*, `start_python`), JSON, saved values, sound of any sort, pictures from the app, a file or an address. Slow things never stop the app: the answer comes to a function of yours.
- The project's `files` folder goes along with the app: `app_file("name")`.
- `examples/`: a music player, a map and a chat, written with nothing but the above. The start page makes a copy.
- Tests: `test/controls-test.py`, `test/world-test.py` (pretend servers, no sound), `test/examples-test.py [online]`.

## On the phone
- *Crash reports* (`runtime/falls.h`, `reports.py`): the app itself writes one when it falls over or does not come back for 5 seconds, next to the program in `crashes/`; Studio collects them from here and from the phone.
- *Phone screen* (F8, `phonescreen.py`): the phone's screen, live, used with the mouse and the keyboard. `live/live.c` is sent to the phone and built there; the shell hands it the pictures (`live-view.h`), the phone's video chip makes a film of them.
- The choice next to Start: *on this PC* or *on the phone*. On the phone the app is built there, shown at once, and its output, errors and the line of a crash come back to Studio. Shift+F5 stops it. Nothing of it stays on the home screen.
- *Put on phone*: the tile's name and icon, a picture of the tile, and *Take it off* (what the app has saved there stays). *Apps on phone* lists and deletes them (`runtime/apps.py`); so does Settings > Apps on the phone (`own-app-set.h`). An app is `~/o2rca/apps/<id>/{app,tile}` on the phone; `id` in `app.o2app` is its own for good, so it can be renamed freely. 24 apps at most.
- The ways to the phone, one a line, as ssh would be told: `~/.config/o2rca-studio-phone`.
- `phone.py` sends, `runtime/agent.py` builds/runs/publishes there, the shell's side is `own-app-ui.h`. Apps run as root, in a program of their own: one that falls over takes nothing with it. On the phone they draw nothing: `o2app.c` sends a list (`put()`), the shell draws it (`ua_replay()`).
- Tests: `test/host.sh` (the shell's page with a real app), `test/host-on-phone.sh` (the same on the phone's graphics chip, off screen), `test/hidden-desktop.sh python3 test/phone-test.py` (F5 and the tile against a pretend phone).

## Portrait and landscape
- Two buttons over the designer. The same things, each with its own place and size both ways (`at` and `wide` in the .form file); *ShowIn* keeps one for only one way.
- Until something is moved sideways, the landscape side arranges itself from the portrait one. *Arrange landscape for me* (right click) goes back to that.
- *Turn* (Ctrl+T) in the running window holds the phone the other way. Test: `test/hidden-desktop.sh python3 test/turn-test.py`.

## Two fingers, GPS, notifications, going on when closed

- **Canvas, Pinch event:** `sender->pinch` is how much it grew since the last event, `pinch_x/pinch_y` where, `pan_x/pan_y` how far both fingers moved. In Studio the mouse wheel does it. Without a Pinch event a canvas gets the second finger as `touch2_x`, `touch2_y`, `touch2_down` in its Touch event.
- **GPS:** `gps_start(moved)` and `void moved(const Place *p)`, about once a second: `lat`, `lon`, `sure` (0: no position yet), `satellites`, `speed`, `course`, `accuracy`. The phone asks first when its receiver is off (`refused` is 1 after a no). A computer pretends a walk in Moscow.
- **Notifications:** `notify("Ann", "%s", text)`. A newer one with the same title takes its place. `on_notification(opened)` gets the title when it is tapped. `app_visible()` says whether the app is on the screen.
- **Goes on in the background:** a tick in *Put on phone*. The app starts with the phone, and when its card is closed a fresh one starts unseen. Without the tick, closing the card ends it. Such an app that falls over is started again, less and less often.
