# When something is wrong
keys: error mistake problem crash

| what it says | what it is |
| `expected ';' before ...` | a `;` is missing at the end of the line *before* |
| `'label7' undeclared` | nothing on this form is called that. Look at its name in the properties |
| `'form2' undeclared` | `#include "form2.h"` is missing at the top |
| `implicit declaration of function` | the name is mistyped, or your function stands further down: move it up |
| `makes pointer from integer` | a text was expected and a number came: use `"%d", number` |
| `assignment of ...` to a `text` | texts are not set with `=`: use `set_text()` |
| `format '%s' expects ...` | the value does not go with its %: `%d` numbers, `%s` texts, `%f` with a point |
| went past the end of an array | the row or number is too big, or -1: check `selected >= 0` |
| used a pointer that points nowhere | often something that is `NULL`, or a text kept without `strdup()` |

Studio marks mistakes while you write; a double-click in the error list goes there. When the app falls over, the line is shown.

To see what your code is doing, print it. It comes up under *Output*, from the phone too:

```c
printf("value %d, text %s\n", slider1->value, textbox1->text);
```

# Breakpoints
keys: breakpoint debugger debug step watch pause variable f9 f10 f11 stop

A breakpoint is a line where your app stands still, so that you can look at it. Click left of a line number to put one there, or press **F9** on the line; the same takes it away. Then **F5**, as always.

When the app gets to that line it stops **before** doing it. The line is lit, Studio comes to the front, and the Debugger tab under the code shows:

- **your variables** and what is in them. Tap one with an arrow to open it: every field of a control, for example
- **the way here**: the function it stands in, and below it the one that called it. Tap one to see its line and its variables
- the box on the right **watches** whatever you write there, `count * 2` or `label1->visible`

The mouse over a name in the code shows what is in it as well.

| key | what it does |
|---|---|
| F5, Continue | goes on until the next breakpoint |
| F10, Step over | does this line and stands at the next one |
| F11, Step into | goes into your function that this line calls |
| Shift+F11, Step out | finishes this function and stands where it was called |
| Pause | stands still right now, wherever it is |
| Shift+F5 | ends the app |

**When the app falls over** while the debugger is there, it does not go away. It stands at the line that did it, with every variable as it was. F5 lets it end, and it writes its crash report.

Breakpoints stay with the project, and move along with their line when you write above them. You can add and remove them while the app runs. It is all the same here and on the phone.

> The debugger comes along only when there is a breakpoint. Without one the app runs at full speed. With one it is built so that every line can be looked at, which makes it slower: do not judge how smooth it is then.

> While it stands still, nothing in it moves: no timers, no touches, no drawing. Music it plays may stop after a moment.

# Crash reports
keys: crash report fall hang stuck freeze slow

When an app falls over, or does not answer for 5 seconds, it writes down by itself where it was. It does so here and on the phone, also when you started it from its tile and Studio was not there. The tab *Crash reports*, next to *Output*, has them all:

- what went wrong, and the line it was at. Click a line and it opens
- *called from*: how it got there
- which control and which row it was busy with, how long it had been running, how much memory it used
- what it printed last

An app that is stuck gets its report while it still hangs. If it goes on later, the report says after how long.

The newest 20 are kept. *Copy* takes one as text, *Delete all* removes them, on the phone too.

> Stuck at the start or after a tap? Then something takes long inside an event. Work on a big file is often the reason: `sscanf()` and `strlen()` go through the whole text every time, so in a loop over a long text they are very slow. Move a pointer along with `strchr()` instead.

# Good to know
keys: static global variable sleep wait freeze thread

**Do not wait inside an event.** While your function runs, the app stands still. No `sleep()`, no long loops: take a Timer, or `run_command()`, which answers later.

**Variables that stay** stand outside of functions, with `static`:

```c
static int count;

void button1_click(Control *sender)
{
	count++;
	set_text(label1, "%d", count);
}
```

**Answers come later.** The line after `fetch()`, `run_command()` or `ask()` runs at once, before there is an answer.

**A form can be gone** by the time an answer comes. That does no harm: its controls are still there and only not seen.

**Several C files:** any `.c` in the app's folder is built with it. Put what they share into a `.h`, with `extern` before variables.

# Icons
keys: icon icons

For the *Icon* property and `draw_icon("name", ...)`:

@icons

# Everything there is
keys: o2app reference functions

All functions and what a control holds, as in `o2app.h`:

@header
