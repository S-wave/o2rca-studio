# Label
kind: label

Words on the form. For several lines, draw text yourself on a Canvas with `draw_text_block()`.

```c
set_text(label1, "%d new", 3);
label1->shade = 120;   /* 0 black to 255 white */
```

# Button
kind: button

Does something when it is pressed.

```c
void button1_click(Control *sender)
{
	set_text(sender, "again");
	toast("pressed");
}
```

> Several buttons can share one function: type the same name into the event of each. `sender` is the one that was pressed.

# Tile
kind: tile

A big button like on the home screen, with an icon.

```c
#include "form2.h"

void tile1_click(Control *sender)
{
	show_form(form2);
}
```

# TextBox
kind: textbox

A field to type into. **Changed** comes with every letter, **Click** when Enter is pressed.

```c
void textbox1_click(Control *sender)
{
	if (!*sender->text) return;   /* nothing typed */
	list_add(list1, "%s", sender->text);
	set_text(sender, "%s", "");
}
```

> `atoi(textbox1->text)` makes a whole number of it, `atof()` one with a point.

# Switch
kind: switch

On or off, at once: for settings.

```c
void switch1_changed(Control *sender)
{
	set_text(label1, sender->checked ? "on" : "off");
}
```

> Changing `checked` in code does not call Changed. That is so for every control.

# CheckBox
kind: check

A thing to tick, in a list of several.

```c
if (check1->checked) toast("it is ticked");
```

# Slider
kind: slider

A number set by dragging.

```c
void slider1_changed(Control *sender)
{
	set_text(label1, "%d", sender->value);
}
```

# ListBox
kind: list

Rows of text. Changed comes when one is tapped; `selected` is which one, counted from 0.

```c
list_clear(list1);
for (int i = 1; i <= 20; i++) list_add(list1, "row %d", i);
```

```c
void list1_changed(Control *sender)
{
	toast("%s", list_text(sender, sender->selected));
}
```

> `selected` is -1 while nothing is chosen. For pictures or two lines in a row, take a DrawList.

# Timer
kind: timer
use: void timer1_tick(Control *sender)\n{\n\tprogress1->value++;\n}

Calls Tick again and again, every *Interval* milliseconds. It is not seen on the form.

```c
#include <time.h>

void timer1_tick(Control *sender)
{
	time_t now = time(NULL);
	struct tm *t = localtime(&now);
	set_text(label1, "%02d:%02d:%02d", t->tm_hour, t->tm_min, t->tm_sec);
}
```

```c
timer1->enabled = 0;      /* stop it */
timer1->interval = 200;   /* five times a second */
```

> A timer ticks only while its form is on top. Under another form it waits.

# Row
kind: row

A line of a settings page: icon, words, a small line under them.

```c
#include "form2.h"

void row1_click(Control *sender)
{
	set_sub(sender, "opened");
	show_form(form2);
}
```

# ToggleTile
kind: toggle

A square that is on or off, like in the pull-down panel.

```c
void toggle1_changed(Control *sender)
{
	set_sub(sender, sender->checked ? "on" : "off");
}
```

# RoundButton
kind: round

A round button with only an icon, such as + in a corner.

```c
void round1_click(Control *sender)
{
	list_add(list1, "one more");
}
```

# RadioList
kind: radio

One of several. The rows are in *Items*, or added with `list_add()`.

```c
void radio1_changed(Control *sender)
{
	set_text(label1, "%s", list_text(sender, sender->selected));
}
```

# DropDown
kind: choice

Shows the chosen one; a tap opens the rest. *Text* is what it says before anything is chosen.

```c
void choice1_changed(Control *sender)
{
	set_text(label1, "%s", list_text(sender, sender->selected));
}
```

# Tabs
kind: tabs

Shows one part of a form and hides the others.

```c
void tabs1_changed(Control *sender)
{
	list1->visible = sender->selected == 0;
	chart1->visible = sender->selected == 1;
}
```

# TileGrid
kind: grid

Squares in columns, from *Items* or `list_add()`.

```c
void grid1_changed(Control *sender)
{
	toast("number %d: %s", sender->selected + 1, list_text(sender, sender->selected));
}
```

# NumberBox
kind: stepper

A number with - and +. *Step* is how far one tap goes.

```c
void stepper1_changed(Control *sender)
{
	set_text(label1, "%d pieces", sender->value);
}
```

# LevelBlocks
kind: blocks

Ten blocks, like the volume.

```c
void blocks1_changed(Control *sender)
{
	sound_volume(sender->value);
}
```

# ColourPicker
kind: colour

`value` is the colour as one number, 0xRRGGBB.

```c
void colour1_changed(Control *sender)
{
	int v = sender->value;
	set_text(label1, "red %d, green %d, blue %d", v >> 16, v >> 8 & 255, v & 255);
}
```

# Keypad
kind: keypad
use: void keypad1_click(Control *sender)\n{\n\ttoast("%c", sender->key);\n}

Digits. `key` says which was pressed. With *ForCodes* the two lower corners are delete (8) and done (13).

```c
static char number[20];

void keypad1_click(Control *sender)
{
	size_t n = strlen(number);
	if (sender->key == 8) { if (n) number[n - 1] = 0; }
	else if (sender->key == 13) toast("done: %s", number);
	else if (n < sizeof number - 1) number[n] = (char)sender->key, number[n + 1] = 0;
	set_text(label1, "%s", number);
}
```

# CodeDots
kind: pindots

How many digits of a code were typed, without saying which. Goes with a Keypad.

```c
pindots1->value = 3;   /* three are in */
```

# ProgressBar
kind: progress

How far something is, or that it is busy.

```c
progress1->value = 40;
progress1->value = -1;   /* busy: moving dots */
```

# Ring
kind: ring

A number as a part of a circle. Without a *Text* the number itself stands in the middle.

```c
ring1->value = 65;
set_text(ring1, "%d%%", ring1->value);
set_sub(ring1, "charged");
```

# BigNumber
kind: fact

A number to be read from afar, with its unit and a small line.

```c
set_text(fact1, "%.1f", 21.5);
set_sub(fact1, "in the room");
```

# LineChart
kind: chart

`chart_add()` puts one more on the right. *Minimum* and *Maximum* are the lower and the upper edge.

```c
void timer1_tick(Control *sender)
{
	chart_add(chart1, rand() % 100);
}
```

> The program behind it keeps the points for you; `chart_clear()` begins anew.

# BarChart
kind: bars

A few numbers beside each other, each with its word. A tap chooses one.

```c
chart_clear(bars1);
list_clear(bars1);
bar_add(bars1, 12, "mon");
bar_add(bars1, 30, "tue");
bar_add(bars1, 21, "wed");
```

```c
void bars1_changed(Control *sender)
{
	toast("%s: %g", list_text(sender, sender->selected), sender->data[sender->selected]);
}
```

# Signal
kind: signal

Four bars, for how well something is heard. `value` goes from *Minimum* to *Maximum*.

```c
signal1->value = 75;
```

# Battery
kind: battery

How full something is. *Charging* adds the lightning.

```c
battery1->value = atoi(read_file("/sys/class/power_supply/battery/capacity"));
battery1->checked = 1;   /* charging */
```

> That file is the phone's own battery. On a PC it is not there, and the value becomes 0.

# Badge
kind: badge

A small filled mark with a number. With an empty text it is not there.

```c
set_text(badge1, "%d", 3);
set_text(badge1, "%s", "");   /* gone */
```

# Orcinus
kind: orcinus

The orca from the setup. He says what you tell him, letter by letter.

```c
void orcinus1_click(Control *sender)
{
	set_face(orcinus1, "surprised");
	set_text(orcinus1, "You have tapped an orca.");
}
```

When he has said all of it, his *Changed* event comes:

```c
void orcinus1_changed(Control *sender)
{
	set_face(orcinus1, "calm");
}
```

> `set_text()` tells him what to say. The motor clicks for every letter, and he blinks by himself.

> His faces: calm, closed, curious, focused, happy, smug, bored, surprised, singing, angry.

> His words stand beside him when the part is wide, and over him when it is narrow. Long ones get smaller until they fit.

# Icon
kind: icon

One of the shell's icons, in any size. A tap is a Click.

```c
void icon1_click(Control *sender)
{
	sender->shade = sender->shade > 200 ? 90 : 255;
}
```

> To change which icon is shown, draw it on a Canvas with `draw_icon()`, or put two and show one.

# Picture
kind: picture

A picture from the app, from a file or from the internet.

```c
set_picture(picture1, "https://example.com/cat.jpg");
```

> *Picture* in the properties copies a picture of yours into the app. In code it goes by its name: `set_picture(picture1, "cat.png")`.

# Face
kind: face

A person: their picture, or the first letter of the *Text* while there is none.

```c
set_text(face1, "Ann");
set_picture(face1, data_file("ann.jpg"));
```

# Card
kind: card

A frame with a heading, to put other controls on. It takes no taps.

```c
set_text(card1, "Today");
```

> Controls that came later lie on top. Right click, *Send to back* puts the card behind them.

# Line
kind: line

A thin line between things. Nothing to write for it; make it thicker by its height.

```c
line1->visible = list1->count > 0;
```

# DrawList
kind: drawlist
use: set_count(drawlist1, 3);\n\nvoid drawlist1_paint(Control *sender)\n{\n\tdraw_words(0, 40, 6, grey(255), "row %d", sender->row);\n}

A list whose rows you draw yourself: pictures, two lines, anything. Say how many there are with `set_count()`; **Paint** draws one, `row` says which.

```c
static const char *name[] = {"Ann", "Bob", "Cleo"};

void form1_load(Form *form)
{
	set_count(drawlist1, 3);
}

void drawlist1_paint(Control *sender)
{
	if (sender->touch_down) draw_box(0, 0, sender->w, 120, grey(40));   /* a finger is on it */
	draw_circle(60, 60, 44, 0, grey(60));
	draw_words(130, 40, 6, grey(255), "%s", name[sender->row]);
}

void drawlist1_changed(Control *sender)
{
	toast("%s", name[sender->selected]);
}
```

Rows of different heights: say each one's in **MeasureRow**.

```c
void drawlist1_measure(Control *sender)
{
	sender->row_h = sender->row == 0 ? 200 : 130;
}
```

> Call `set_count()` again whenever the rows changed, also when there are as many as before. `StayAtEnd` keeps the newest in sight, as chats do.

# Canvas
kind: canvas
use: void canvas1_paint(Control *sender)\n{\n\tdraw_circle(200, 200, 60, 0, grey(255));\n}

An empty place that is all yours: games, maps, drawings. **Paint** draws it, **Touch** tells where the finger is, **Pinch** about two fingers. More under *Drawing* and *Touch and pinch*.

```c
static int x = 200, y = 200;

void canvas1_paint(Control *sender)
{
	draw_box(0, 0, sender->w, sender->h, grey(20));
	draw_circle(x, y, 60, 0, grey(255));
}

void canvas1_touch(Control *sender)
{
	x = sender->touch_x;
	y = sender->touch_y;
}
```

# Chat
kind: chat

Bubbles, mine on the right and theirs on the left.

```c
chat_add(chat1, 0, "Are you there?");
chat_add(chat1, 1, "Yes!");
```

> For names, pictures or times in the bubbles, draw your own with a DrawList.

# Log
kind: log

Lines that go on and on, such as what a program prints. It follows the newest one unless you have scrolled up.

```c
log_add(log1, "started");
log_add(log1, "%d files", 12);
```

# MediaActivity
kind: activity
keys: spotify player music nowplaying lockscreen headphones set_buttons set_mark mark_of set_album set_words
use: set_text(activity1, "Song");\nset_sub(activity1, "Artist");\nset_picture(activity1, "cat.png");\nactivity1->checked = 1;   /* it plays */

What your app plays, for the whole phone: the lock screen, the start screen, the pull-down panel, the big player and headphones. It is not seen on the form.

The app plays, the phone shows. Your app says what it is, and gets a **Click** when a button is tapped somewhere. *Buttons* are only the ones your app has: `previous play next seek like shuffle repeat lyrics artist album keep dislike`. A radio may have `play` alone, and with nothing there are no buttons at all.

```c
void activity1_click(Control *sender)
{
	if (sender->key == 'p') toast(sender->checked ? "plays" : "waits");
	if (sender->key == '>') toast("the next one, please");
	if (sender->key == 'l') toast(mark_of(sender, "like") ? "liked" : "not any more");
	if (sender->key == 'x') toast("stopped");
}
```

- With `sound_play()` there is nothing more to do for play, pause, the bar and the time: it follows that sound.
- An app with an engine of its own, a program such as librespot, says it with fields: `checked` 1 or 0, `max` how long, `value` where it is. The seconds then run by themselves until you say something else.
- A length of 0 is one that nobody knows, like radio: then there is no bar.
- When another app begins to play, or a call comes, yours is told to pause: a Click with `key` `'p'` and `checked` 0. After a call it goes on.

The keys: `'<'` previous, `'p'` play or pause, `'>'` next, `'l'` like, `'s'` shuffle, `'r'` repeat, `'a'` artist, `'b'` album, `'d'` keep, `'n'` dislike, `'x'` stop. Like, shuffle and repeat have changed by then: `mark_of()` says to what.

```c
set_album(activity1, "Greatest Hits");
set_buttons(activity1, "previous play next seek like lyrics");
set_mark(activity1, "like", 1);   /* the heart is lit */
set_words(activity1, "[00:01.0]The first line\n[00:05.5]The second one");
```

> It plays on while you are in other apps and while the phone is locked. Closing its card in Recents ends it, like any app.

# MediaButtons
kind: media
use: void media1_click(Control *sender)\n{\n\tif (sender->key == '>') toast("next");\n}

Back, play and next. `key` says which was tapped; *Playing* has already changed by then.

```c
void media1_click(Control *sender)
{
	if (sender->key == 'p') { if (sender->checked) sound_resume(); else sound_pause(); }
	else if (sender->key == '>') toast("next");
	else if (sender->key == '<') toast("back");
}
```

# SeekBar
kind: seek
use: void seek1_changed(Control *sender)\n{\n\tsound_seek(sender->value);\n}

Where a song is, in seconds. Changed comes when the finger lets go.

```c
void timer1_tick(Control *sender)
{
	seek1->max = (int)sound_length();
	if (!seek1->held) seek1->value = (int)sound_at();   /* not while a finger moves it */
}

void seek1_changed(Control *sender)
{
	sound_seek(sender->value);
}
```

# SoundWave
kind: wave

How loud it was lately, as a row of bars.

```c
void timer1_tick(Control *sender)
{
	chart_add(wave1, sound_level());
}
```

# Lyrics
kind: lyrics

Lines of a song; the one that is `selected` is lit and rolls into place. A tap on one is Changed.

```c
lyrics1->selected = 4;
```
