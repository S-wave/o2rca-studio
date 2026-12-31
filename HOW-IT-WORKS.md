# How O²RCA Studio works

- `studio.py` the windows, one for each app (`Studio.bring` finds or makes it; `Shared` is what they have together: copied controls, the phone's screen, which apps come back at the next start). Test: `test/windows-test.py`. `project.py` forms as text, the glue around them, building.
- `runtime/` what every app shares: `o2app.h` is all an app may use; `o2app.c` draws and turns touches into events.
- `runtime/shell/` letters, emoji and icons, copied from the shell by `sync-shell.sh`. `fonts/` come with it.
- An app is a folder in `~/o2rca-apps`: `app.o2app`, and a `.form` and a `.c` for each form. `build/` can be deleted.
- `hints.py` what the code editor offers while you type (Tab puts it in). It knows the functions and fields from the tables "Every ..." in `help/5-book.md`: name, what it does, a line that uses it; `test/help-test.py` compiles those lines, `test/hints-test.py` types on a hidden desktop.
- `editing.py` the rest of the code editor: `Bar` is Ctrl+F, `Everywhere` the tab Find, `Hands` what happens while typing (brackets, new lines), `Editing` a part of the Studio window with all the actions of the Edit menu. `names.py`, without a window: comments and texts, what is made where, locals, tidying. It reads by brackets and not by grammar, so it works in half-typed code; `test/names-test.py` runs it over all code in here, `test/editing-test.py` uses the editor with a real keyboard. `look.xml` the colours of the code.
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
- *The way to the phone* (`bridge.py`): the phone's debug bridge, over its own serial line in the cable, the cable's network, Wi-Fi or Bluetooth. A key of this computer's own (`~/.config/o2rca-bridge`), which the phone lets in after asking its owner. An ssh of your own instead: one way a line, as ssh would be told, in `~/.config/o2rca-studio-phone`.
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

## C#

- `cs.py`: one `.cs` to one `.c`. `split()` words, `Reader` the tree, `World` what all files of a project share (classes, enums, forms), `Unit` one file: it writes the C and knows the type of everything on the way. What controls have comes from `project.KINDS` and `runtime/o2app.h`, so a new control or function needs nothing here. `#line` keeps the lines, so gcc, gdb and crash reports speak of the `.cs`.
- `runtime/cs.h`: texts, `List`, `Dictionary` and the memory. `build/cs.gen.c` is the one file that has its code in it; `build/cs_types.h` has the classes. Nothing is looked for on the stack: what cannot be reached any more is freed when the last event is over (`cs_out`).
- `runtime/own.cs`: what is written in C# itself: exceptions, LINQ, `Stack`, `Queue`, `HashSet`. Only what an app uses is translated, into `cs.gen.c`. Generics are written once for each type they are used with (`World.of`, `Unit.closed`).
- A `=>` is a `CsFn`: its code, and boxes for the variables it shares with the method around it (`n__box`, which the debugger shows as `n`). Handed to C it goes through one of 128 places for each kind of function (`cs_lend_...`).
- `throw` is a `longjmp` to the nearest `CsTry`. What nobody caught ends as signal 7, at the line of the `throw`.
- An `async` method runs on a small stack of its own (`cs_go`); `await` leaves it, and the end of an event goes on with those that are ready. While one waits its stack is looked through for things still in use.
- C functions of the project are found by `c_functions()`, those with simple types only.
- `sharp.py`: the help's C examples said in C#, shown only when `cs.py` takes them; the few it cannot do are in `help/by-hand.cs`.
- Tests: `python3 test/cs-test.py`, `python3 test/cs-more-test.py`, `python3 test/cs-help-test.py`, `test/hidden-desktop.sh python3 test/cs-debug-test.py`, `test/hidden-desktop.sh python3 test/cs-window-test.py`.
