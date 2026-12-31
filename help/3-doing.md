# Forms
keys: show_form close_form set_title form load fullscreen heading orientation autorotate landscape portrait rotate sideways

*Add form* makes another page. Its name is `form2`; include its header, then show it.

```c
#include "form2.h"

void button1_click(Control *sender)
{
	show_form(form2);
}
```

The back arrow, or `close_form()`, goes back. Closing the last form ends the app.

```c
void form1_load(Form *form)   /* the form's Load event */
{
	set_title(form, "Hello");
}
```

`fullscreen` takes away the heading and the phone's status bar. The whole screen is yours, from the very top. It can change while the app runs, or be ticked in the form's properties.

```c
void button1_click(Control *sender)
{
	sender->form->fullscreen = !sender->form->fullscreen;
}
```

`orientation` says how a form is held. The phone turns the picture right away, and turns back when the form or the app is left.

```c
void form1_load(Form *form)
{
	form->orientation = LANDSCAPE;   /* or PORTRAIT, LANDSCAPE_REVERSED, PORTRAIT_REVERSED; 0 is any */
	form->autorotate = 0;            /* and it stays exactly so */
}
```

In C# it is `this.Orientation = Orientation.L;` (or `P`, `LR`, `PR`, or the whole words) and `this.Autorotate = false;`.

- `orientation` alone: sideways stays sideways, but it still follows the phone when it is turned from one side to the other.
- `autorotate = 0` alone: it stays the way it is right now.
- Both can be set in the form's properties. They work even when the phone's own auto-rotation is off.

- In fullscreen there is no back arrow: a swipe from the edge goes back, or your own button with `close_form()`. Pulling down from the top shows the status bar for a moment.
- Load comes when a form is shown, and again after it was closed. Going back to a form that was underneath does not call it.
- What another form's controls hold is reached by both names: `form2_label1`.
- `show_form()` of a form that is already underneath goes back to it.

# Events
keys: event click hold longpress press release twice doubleclick enter hitenter focus scrolled end shown hidden back resized keep_open

What a control or a form can tell you is under *Events*, beside *Properties*. The page of each control says which it has.

| Click, DoubleClick | it was tapped, or tapped twice |
| LongPress | a finger stayed on it for half a second. No Click comes then |
| Press, Release | the finger came down, the finger let go: for a button that works while it is held |
| Changed | a finger changed it, or chose something |
| HitEnter, GotFocus, LostFocus | a TextBox: Enter, the cursor comes, the cursor goes |
| Scrolled, ReachedEnd | a list was moved, or its last row came into sight |
| Opened, Closed | a DropDown |

A form has its own:

| Load, Close | it opens, it closed |
| Shown, Hidden | it is on the screen, or not any more: another form, another app, or the screen went off |
| Resized | the phone was turned |
| Back | the back arrow or the back swipe |

A button that talks while it is held:

```c
void button1_press(Control *sender)
{
	set_text(sender, "talking");
}

void button1_release(Control *sender)
{
	set_text(sender, "hold to talk");
}
```

`keep_open` in the Back event keeps the form where it is:

```c
static bool saved;

static void answered(int button)
{
	if (button == 0) close_form();
}

void form1_back(Form *form)
{
	if (saved) return;
	form->keep_open = 1;
	ask(answered, "leave,stay", "Leave without saving?");
}
```

- Shown comes after Load, and each time the form is back on the screen: the place to read things anew. Hidden is the place to stop what is only for the eye.
- Your own `close_form()` does not call Back.

# Messages and questions
keys: message_box toast ask

```c
toast("saved");                        /* goes by itself */
message_box("There is no internet.");   /* stays until ok */
```

`ask()` calls your function with the answer: 1 for the first button, 2 for the second, 0 for the back arrow. Three buttons at most.

```c
static void answered(int button)
{
	if (button == 1) list_clear(list1);
}

void button1_click(Control *sender)
{
	ask(answered, "delete,cancel", "Delete all %d rows?", list1->count);
}
```

> The code after `ask()` does not wait. What depends on the answer belongs into the function that gets it.

# Lists
keys: list_add list_clear list_text scroll_to set_count

These work for ListBox, RadioList, DropDown, Tabs, TileGrid and Lyrics.

```c
list_add(list1, "%s", "bread");
list_add(list1, "milk, %d litres", 2);
set_text(label1, "%d things, the first is %s", list1->count, list_text(list1, 0));
scroll_to(list1, list1->count - 1);   /* to the end */
```

> `list_text()` of a row that is not there is an empty text, never a crash. There is no function for removing one row: keep your own rows, `list_clear()`, and add them again.

# Charts, chats and logs
keys: chart_add chart_clear bar_add chat_add log_add

```c
chart_add(chart1, 21.5);
bar_add(bars1, 30, "tue");
chat_add(chat1, 1, "mine");
chat_add(chat1, 0, "theirs");
log_add(log1, "line %d", 1);
```

To start anew: `chart_clear()` for charts and waves, `list_clear()` for chats and logs, and both for bars.

# Changing controls
keys: set_text set_sub set_picture set_face visible enabled shade redraw

```c
set_text(label1, "words");
set_sub(row1, "the small line");
set_picture(picture1, "https://example.com/cat.jpg");
button1->enabled = 0;     /* grey, cannot be pressed */
button1->visible = 0;     /* gone */
label1->x += 20;          /* moved, until the screen is turned */
```

The form is drawn anew after every event by itself. `redraw()` is only for the rare case outside of one.

# An app in one file: .oap
keys: oap package share give away install send file signed maker version tile phone xap apk

An **.oap** (O²RCA Application Package) is your whole app in one file. Give it to somebody with an O²RCA phone: they tap it in **Files**, see what it is, and install it. No Studio, no computer.

**Make .oap** in the toolbar asks for:

- **The tile's name** and **its icon**, the same as Put on phone.
- **Version**, numbers with points: 1.0, 1.1, 2.0. The phone knows by it which one is newer. 1.10 comes after 1.9.
- **Made by** and **What it is**: people see this before they install it.
- **What goes in.** *The program*: your phone has to be connected, because it builds it. *Its C code*: needs no phone now, the phone that installs it builds it, and everybody can read your code. C# goes in as the C it was turned into.

The pictures of the app and everything in its `files` folder come along.

## A new version

Change the app, give it a higher version, make the .oap again. On the phone it takes the place of the old one. What the app saved stays, and so does its tile.

## Who made it

Studio signs every .oap with a key of yours, which it makes by itself the first time: `~/.config/o2rca-studio/maker.key`. When somebody has your app and opens a newer one, their phone tells them whether it is from the same maker. A signed file that was changed on the way does not install.

- **Keep a copy of that key.** Without it your next version looks like it is from somebody else.
- **Never give it away.** With it, others can make updates that look like yours.

## Good to know

- An app can do everything on the phone. The phone says so before it installs one. Install only what you trust.
- Passwords and keys in your code can be read out of the file, also without the code. Studio warns when it sees one.
- The phone needs O²RCA A14 or newer to open an .oap. To take an app off again: Settings > Apps.

# The wide letters
keys: font heading headingfont letterwidth letter_width narrow wide long name title fit variable

The font of the headings is a wide one. Tick **HeadingFont** on a Label, a Tile, a Row, a TileGrid or a Card to get it.

**LetterWidth** says how wide: 100 is how the letters were drawn, 0 is the narrowest. Only their straight parts get shorter, so they stay as high and as thick as they were, and readable at 0, too. The names on the home screen have 22.

```c
void button1_click(Control *sender)
{
	label1->letter_width = 22;
}
```

- A name that is too long for a Tile, a Row or a TileGrid gets narrower by itself first, and smaller only after that.
- Every letter keeps enough of its straight parts to be told from the others, so below about 15 hardly anything changes any more.
- For several names beside each other, give all of them the same LetterWidth. It looks calmer.
- In a Paint event it is `letter_width(22);` before `draw_words()`, and the size with 32 added: `9 + 32` is size 9 in the wide letters.
- A phone with O²RCA A11 or older shows the letters as wide as ever.

# Drawing
keys: draw_box draw_line draw_circle draw_words draw_icon draw_picture draw_tone draw_text_block text_block_height words_width letter_width rgb grey canvas

Only inside the **Paint** event of a Canvas or a DrawList. 0,0 is its upper left corner; a form is 1080 wide.

```c
void canvas1_paint(Control *sender)
{
	draw_box(0, 0, sender->w, sender->h, grey(20));          /* x, y, width, height */
	draw_line(20, 20, 300, 200, 6, rgb(255, 120, 0));         /* from, to, how thick */
	draw_circle(400, 200, 80, 0, grey(255));                  /* 0: filled */
	draw_circle(600, 200, 80, 8, grey(255));                  /* a ring, 8 thick */
	draw_icon("heart", 800, 200, 50, grey(255));              /* its middle, half its size */
	draw_words(20, 320, 6, grey(255), "%d points", 12);       /* x, y, size */
	draw_text_block(20, 400, 600, 3, 5, grey(170), "A longer text that goes on in the next line, three lines at most.");
	draw_picture("cat.png", 20, 640, 300, 200, 1);            /* 1: fills the place and is cut */
}
```

Something in the middle:

```c
void canvas1_paint(Control *sender)
{
	const char *t = "middle";
	draw_words((sender->w - words_width(8, t)) / 2, (sender->h - 64) / 2, 8, grey(255), "%s", t);
}
```

- Letters are 8 times their size high: size 8 is 64.
- `text_block_height()` says how high a text will be, for example in MeasureRow.
- `draw_tone(1)` makes the pictures after it grey, `draw_tone(2)` grey and turned round, `draw_tone(0)` as they are.

> To see something new, change your variables in an event. Paint is called by itself afterwards. For things that move, use a Timer with an interval of 16.

# Touch and pinch
keys: touch_x touch_y touch_down pinch pinch_x pinch_y pan_x pan_y touch2_x touch2_y touch2_down held

Drawing with a finger:

```c
static int px[5000], py[5000], points;

void canvas1_touch(Control *sender)
{
	if (points < 5000) px[points] = sender->touch_x, py[points++] = sender->touch_y;
}

void canvas1_paint(Control *sender)
{
	for (int i = 0; i < points; i++) draw_circle(px[i], py[i], 8, 0, grey(255));
}
```

Two fingers, the **Pinch** event. In Studio the mouse wheel does it.

```c
static double size = 200; static int cx = 400, cy = 300;

void canvas1_pinch(Control *sender)
{
	size *= sender->pinch;   /* 1.1: a tenth bigger than before */
	cx += sender->pan_x;     /* how far both fingers moved */
	cy += sender->pan_y;
}
```

- `touch_down` is 1 while the finger is there and 0 the moment it leaves.
- `pinch_x`, `pinch_y` is the middle between the fingers.
- Without a Pinch event the second finger is in `touch2_x`, `touch2_y`, `touch2_down` of the Touch event: good for games.

# Running Linux commands
keys: run_command shell command linux terminal bash wifi nmcli

The answer comes to a function of yours, when the command is done. The app goes on meanwhile.

```c
static void done(int ok, const char *text)
{
	if (ok) set_text(label1, "%s", text); else toast("that did not work");
}

void button1_click(Control *sender)
{
	run_command("uname -r", done);
}
```

The networks around, one a row:

```c
static void found(int ok, const char *text)
{
	list_clear(list1);
	char *copy = strdup(text), *rest = copy, *line;
	while ((line = strsep(&rest, "\n"))) if (*line) list_add(list1, "%s", line);
	free(copy);
}

void button1_click(Control *sender)
{
	run_command("nmcli -t -f SSID dev wifi list", found);
}
```

Something typed in goes into a command only between quotes made for it:

```c
static const char *quoted(const char *s)
{
	const char *out = "'";
	for (; *s; s++) out = *s == '\'' ? format_text("%s'\\''", out) : format_text("%s%c", out, *s);
	return format_text("%s'", out);
}

static void joined(int ok, const char *text) { toast(ok ? "connected" : "it said no"); }

void button1_click(Control *sender)
{
	run_command(format_text("nmcli dev wifi connect %s password %s", quoted(list_text(list1, list1->selected)), quoted(textbox1->text)), joined);
}
```

> Without the quotes a name such as `x; rm -r ~` would be run as a command. Never leave them out for text you did not write.

> On the phone your app is root: no `sudo` needed, and nothing stops a wrong command. In the window on the PC it is your own user.

# Programs that stay
keys: start_program send_line close_link link_open link

For a program that keeps talking, line by line.

```c
static Link *ping;

static void heard(Link *l, const char *line) { log_add(log1, "%s", line); }
static void ended(Link *l) { log_add(log1, "it ended"); ping = NULL; }

void button1_click(Control *sender)
{
	if (!ping) ping = start_program("ping 127.0.0.1", heard, ended);
	else close_link(ping);
}
```

- `send_line(ping, "text")` writes a line to it.
- `link_open(ping)` says whether it is still there.
- When the app ends, its programs end too.

# Python beside the app
keys: start_python python helper app_file

*Add Python* puts `files/helper.py` into the app. The two talk in lines: what you send, it reads; what it prints, you get. This is how to use Python libraries from an app.

```python
import sys

for line in sys.stdin:
    name = line.rstrip("\n")
    print("hello " + name, flush=True)
```

```c
static Link *helper;

static void helper_said(Link *l, const char *line)
{
	set_text(label1, "%s", line);
}

void form1_load(Form *form)
{
	helper = start_python("helper.py", helper_said, NULL);
}

void button1_click(Control *sender)
{
	send_line(helper, "%s", textbox1->text);
}
```

> For more than one value, let Python print JSON (`print(json.dumps(...))`) and take it apart with `json_text()`.

> The libraries must be on the phone too, not only on this PC.

# The internet
keys: fetch fetch_with fetch_status fetch_timeout fetch_header fetch_piece fetch_stream fetch_number fetch_stop stream header download url_text http internet web api

```c
static void got(int ok, const char *text)
{
	if (!ok) { toast("no answer (%d)", fetch_status()); return; }
	set_text(label1, "%s", json_text(text, "description"));
}

void button1_click(Control *sender)
{
	fetch_timeout(10);
	fetch("https://api.github.com/repos/torvalds/linux", got);
}
```

Something typed in, inside an address:

```c
fetch(format_text("https://example.com/search?q=%s", url_text(textbox1->text)), got);
```

Sending, with headers:

```c
fetch_with("POST", "https://example.com/api", "Content-Type: application/json\nAuthorization: Bearer abc",
	format_text("{\"name\": %s}", json_quoted(textbox1->text)), got);
```

A file:

```c
static void saved(int ok, const char *file) { toast(ok ? "it is here" : "it did not come"); }

void button1_click(Control *sender)
{
	download("https://example.com/song.mp3", data_file("song.mp3"), saved);
}
```

- `ok` is 0 when nothing came, and also for answers like 404. `fetch_status()` has the number, and is only good inside the answer.
- `fetch_timeout(10);` right before it: after 10 seconds it is over, and `ok` is 0. With `fetch_stream()` it counts until the answer begins. Without it, it goes on for as long as something comes.
- `fetch_header("content-type")` is what the server said about its answer. It is only good inside the answer, too.
- `fetch_stream()` hands over every piece as soon as it is there: first with `more` 2 when the answer begins, then 1 for each piece, and 0 at the end. `fetch_stop(number)` calls one off, and `fetch_number()` right after starting it is its number.
- `fetch_piece(&bytes)` is the answer as it came, for a picture or anything else that is not text.

Word by word, for example:

```c
int mine;

void piece(int more, const char *text)
{
	if (more == 2) set_text(label1, "%d: ", fetch_status());
	if (more == 1) set_text(label1, "%s%s", label1->text, text);
	if (more == 0) toast("the end. %s", text);
}

void button1_click(Control *sender)
{
	fetch_timeout(10);
	fetch_stream("GET", "https://example.com", NULL, NULL, piece);
	mine = fetch_number();
}

void form1_close(Form *form)
{
	fetch_stop(mine);
}
```

> Passwords and keys do not belong into the code: whoever has the app has them. Let the user type them in.

# Live connections
keys: open_socket websocket socket live

A WebSocket: messages come by themselves, as in a chat.

```c
static Link *live;

static void heard(Link *l, const char *message) { chat_add(chat1, 0, "%s", message); }
static void ended(Link *l) { live = NULL; toast("the connection is gone"); }

void form1_load(Form *form)
{
	live = open_socket("wss://example.com/chat", NULL, heard, ended);
}

void button1_click(Control *sender)
{
	if (live) send_line(live, "%s", textbox1->text);
}
```

> It does not come back by itself. Open it again from a Timer, not at once in `ended()`, or it would try without a pause.

# JSON
keys: json_text json_number json_count json_key json_value json_quoted json

For this text:

```json
{"songs": [{"name": "One", "length": 201}, {"name": "Two", "length": 187}]}
```

```c
static void got(int ok, const char *text)
{
	int n = json_count(text, "songs");
	for (int i = 0; i < n; i++) {
		const char *song = json_text(text, format_text("songs.%d", i));
		list_add(list1, "%s, %.0f s", json_text(song, "name"), json_number(song, "length"));
	}
}
```

- A path goes inwards with dots: `"songs.0.name"`. Counting begins at 0.
- What is not there is an empty text, or 0.
- When you do not know the names: `json_key(text, "", i)` is the i-th name and `json_value(text, "", i)` what it holds.
- `json_quoted()` puts a text into quotes, to build JSON yourself.

# Keeping things
keys: save_value saved_value data_file app_file read_file write_file save settings file

Settings and small values:

```c
void form1_load(Form *form)
{
	slider1->value = atoi(saved_value("level", "50"));   /* 50: the first time */
}

void slider1_changed(Control *sender)
{
	save_value("level", "%d", sender->value);
}
```

Whole files:

```c
write_file(data_file("notes.txt"), textbox1->text);
set_text(textbox1, "%s", read_file(data_file("notes.txt")));
```

| `data_file("x")` | the app's own place, stays when the app is updated |
| `app_file("x")` | what you put into the project's `files` folder; only for reading |
| `"/home/..."` | any other file, by its whole path |

> `read_file()` of a file that is not there is an empty text.

# Texts
keys: format_text text string strdup

```c
const char *t = format_text("%s and %s", "one", "two");
set_text(label1, "%s", t);
```

Texts from `format_text()`, `json_text()`, `saved_value()`, `read_file()` and answers live only until your function ends. To keep one, copy it:

```c
static char *kept;

static void got(int ok, const char *text)
{
	free(kept);
	kept = strdup(text);
}
```

| `strcmp(a, b) == 0` | are they the same? Never `a == b` |
| `strlen(t)` | how long, in bytes; Cyrillic letters take two |
| `strstr(t, "x")` | is "x" in it? |
| `!*t` | is it empty? |

# Sound
keys: sound_play sound_pause sound_resume sound_stop sound_seek sound_volume sound_playing sound_at sound_length sound_level on_sound_end music

A file or an address, of nearly any sort. To have it on the lock screen and on headphones, put a MediaActivity on the form: it follows the sound by itself.

```c
static void over(int ok) { toast(ok ? "the end" : "it cannot be played"); }

void form1_load(Form *form)
{
	on_sound_end(over);
}

void button1_click(Control *sender)
{
	sound_play(app_file("song.mp3"));
}
```

```c
if (sound_playing()) sound_pause(); else sound_resume();
sound_seek(60);     /* to one minute */
sound_volume(40);   /* of 100, only this app */
sound_stop();
```

> One sound at a time: a new one ends the one before.

# Where the phone is (GPS)
keys: gps_start gps_stop metres_between place gps location position

```c
static void moved(const Place *p)
{
	if (p->refused) { toast("GPS stays off"); return; }
	if (!p->sure) { set_text(label1, "looking, %d satellites", p->satellites); return; }
	set_text(label1, "%.5f, %.5f", p->lat, p->lon);
	set_text(label2, "%.0f km/h", p->speed * 3.6);
}

void button1_click(Control *sender)
{
	gps_start(moved);
}
```

- It comes about once a second. `gps_stop()` ends it.
- `accuracy` and `height` are metres, `course` degrees from north (-1: not known).
- `metres_between(lat1, lon1, lat2, lon2)` is the way through the air.
- The phone asks you before it switches GPS on.
- On this PC it pretends a walk in Moscow.

> The first position can take many minutes, and hardly comes indoors.

# Notifications and background
keys: notify on_notification app_visible background notification

```c
static void opened(const char *title) { toast("about %s", title); }

void form1_load(Form *form)
{
	on_notification(opened);   /* one was tapped */
}

void timer1_tick(Control *sender)
{
	if (!app_visible()) notify("Tea", "it is ready");
	timer1->enabled = 0;
}
```

- A newer notification with the same title takes the place of the older one.
- While the app is on the screen it is only a short notice at the top.
- To be told things after closing the app, tick *Goes on in the background* in *Put on phone*.
- More than 30 in a minute are left out.

> In the background, do things seldom: a Timer every minute, not every second. It is your battery.

# The time
keys: seconds time date clock

```c
#include <time.h>

void form1_load(Form *form)
{
	time_t now = time(NULL);
	struct tm *t = localtime(&now);
	set_text(label1, "%d.%02d.%d", t->tm_mday, t->tm_mon + 1, t->tm_year + 1900);
}
```

`seconds()` is a clock for measuring. It only goes forward:

```c
static double from;

void button1_click(Control *sender)
{
	if (from) set_text(label1, "%.2f s", seconds() - from);
	from = seconds();
}
```
