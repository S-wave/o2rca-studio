# C: what a program is
keys: learn beginner statement

A program is a list of orders, done one after another from top to bottom. An order ends with `;`. What belongs together stands between `{` and `}`.

```c
int a = 2;              // make a box called a, put 2 into it
a = a + 3;              // now it holds 5
toast("a is %d", a);    // show it for a moment
```

- `//` starts a note for people; the computer skips the rest of the line. `/* ... */` does the same over several lines.
- Big and small letters are different: `Count` and `count` are two things.
- Spaces and line breaks do not matter to C. They are there for you.

In an app, your orders do not stand on their own. They stand in *functions*, and the functions are called when something happens: a tap, a tick of a timer, an answer.

# C: numbers and variables
keys: variable int double type const

A variable is a box with a name and a kind. The kind says what fits in.

| `int` | a whole number, about two thousand million up or down |
| `long long` | a whole number, practically without end. Shown with `%lld` |
| `double` | a number with a point: 3.14. Shown with `%f` or `%.2f` |
| `char` | one letter: `'a'`, in single quotes. Really a small number |
| `const char *` | a text: `"hello"`, in double quotes |

```c
int apples = 7, people = 2;
double each = (double)apples / people;
set_text(label1, "%.1f each, %d left over", each, apples % people);
```

- `+ - * /` calculate. `%` is what is left over after dividing.
- `a += 5` is short for `a = a + 5`, `a++` for one more, `a--` for one less.
- `const` in front means: this one is not changed.

> Two whole numbers divide to a whole number: `7 / 2` is 3. Put `(double)` before one of them to get 3.5. Dividing by 0 ends the app.

From `math.h`, there already: `sqrt(x)`, `sin(x)`, `cos(x)`, `pow(x, y)`, `fabs(x)`, `floor(x)`, `lround(x)`. A random number from 0 to 9 is `rand() % 10`. For other ones each time, write `srand(time(NULL));` once in the form's Load, with `#include <time.h>` at the top.

# C: deciding
keys: if else switch case compare

```c
if (slider1->value > 80)
	set_text(label1, "a lot");
else if (slider1->value > 0)
	set_text(label1, "a little");
else
	set_text(label1, "nothing");
```

| `a == b` | equal. Two signs: one alone puts b into a |
| `a != b` | not equal |
| `a < b`, `a <= b` | smaller, smaller or equal |
| `a && b` | both |
| `a, b` with two bars between | one of them, or both |
| `!a` | not |

0 is no, everything else is yes, so `if (switch1->checked)` is enough. More than one order needs `{ }`:

```c
if (check1->checked && strlen(textbox1->text) > 0) {
	list_add(list1, "%s", textbox1->text);
	set_text(textbox1, "");
}
```

For one of many, `switch`. Every case ends with `break`, or it runs on into the next:

```c
switch (list1->selected) {
case 0: toast("the first"); break;
case 1: toast("the second"); break;
default: toast("another one");
}
```

A short way to choose between two values:

```c
set_text(label1, "%s", switch1->checked ? "on" : "off");
```

# C: doing something many times
keys: for while loop break continue

```c
for (int i = 0; i < 5; i++)
	list_add(list1, "row %d", i);
```

It reads: begin with i = 0; go on while i is smaller than 5; after each round, one more. So it runs 5 times, with i from 0 to 4.

```c
int n = 100, halved = 0;
while (n > 1) {
	n /= 2;
	halved++;
}
toast("halved %d times", halved);
```

- `break` leaves the loop, `continue` goes on with the next round.

> A loop that never ends freezes the app, because nothing else gets its turn. Shift+F5 stops it.

# C: functions
keys: function return void parameter

A function is a piece of work with a name. It can take values, and give one back.

```c
static int area(int w, int h)
{
	return w * h;
}

void button1_click(Control *sender)
{
	set_text(label1, "%d", area(20, 30));
}
```

- The word in front is what it gives back. `void` is nothing.
- Between the brackets: what it takes, each with its kind.
- It must stand *above* the place where it is used. Or announce it at the top with a line ending in `;`: `static int area(int w, int h);`
- `static` in front says: only for this file. Use it for all functions of your own. Leave it out for events and for what another file calls.

What is made inside a function is gone when it ends. What must stay goes outside of all functions, with `static`:

```c
static int taps;

void button2_click(Control *sender)
{
	taps++;
	set_text(sender, "%d", taps);
}
```

# C: many of a kind
keys: array struct typedef sizeof

An *array* is a row of boxes with one name. Counting begins at 0, so the last of 7 is number 6.

```c
int week[7] = {12, 14, 11, 9, 15, 18, 17}, sum = 0;
for (int i = 0; i < 7; i++)
	sum += week[i];
set_text(label1, "on average %.1f", sum / 7.0);
```

> Beyond the end there is nothing of yours. Studio stops the app there and shows the line, instead of letting it go wrong later.

A *struct* holds things that belong together. An array of them is the usual way to keep what a list shows:

```c
typedef struct { char name[40]; int price; } Item;
static Item items[] = {{"tea", 3}, {"cake", 5}, {"soup", 7}};
#define ITEMS (int)(sizeof items / sizeof *items)

void form1_load(Form *form)
{
	list_clear(list1);
	for (int i = 0; i < ITEMS; i++)
		list_add(list1, "%s", items[i].name);
}

void list1_changed(Control *sender)
{
	if (sender->selected >= 0)
		toast("%d", items[sender->selected].price);
}
```

`#define ITEMS ...` gives something a name before C even begins: wherever ITEMS stands, the text behind it is put in.

# C: texts
keys: string strcmp strdup strlen snprintf

A text is a row of letters that ends with a 0. A variable does not hold the letters, only the place where they begin. That explains three things that surprise people:

- `==` compares places, not letters. Use `strcmp(a, b) == 0` for "the same".
- `=` copies the place, not the letters. For a copy of the letters: `strdup(a)`.
- `+` does not join texts. Use `format_text("%s%s", a, b)`.

```c
const char *who = textbox1->text;
if (strcmp(who, "") == 0)
	toast("Who are you?");
else
	toast("%s", format_text("Hello, %s!", who));
```

| `strlen(s)` | how long it is, in bytes. é counts 2, an emoji 4 |
| `strcmp(a, b)` | 0 when they are the same |
| `strcasecmp(a, b)` | the same, big and small letters alike (needs `#include <strings.h>`) |
| `strncmp(a, b, n)` | 0 when the first n are the same: "begins with" |
| `strstr(a, b)` | where b is inside a, or `NULL` |
| `atoi(s)`, `atof(s)` | the number that is written there |
| `snprintf(box, sizeof box, ...)` | writes a text into a `char box[100]`, never past its end |

Inside a text, `\n` is a new line, `\"` a quote and `\\` a backslash.

# C: pointers, NULL and memory
keys: pointer null malloc free arrow star

A pointer is not a thing but the place where it is. `Control *` is "where a control is", and `->` reaches into it:

```c
Control *which = switch1->checked ? label1 : label2;
which->shade = 255;
set_text(which, "me");
```

That is all you need for most apps. `button1`, `label1` and `sender` are such pointers, made for you.

- `NULL` is "nowhere". Using it ends the app, so ask first: `if (p) ...`
- `&a` is "where a is". Some functions want that, to put something there.

```c
int w = 0, h = 0;
if (sscanf("640x480", "%dx%d", &w, &h) == 2)
	toast("%d wide", w);
```

When you do not know beforehand how much there will be, ask for memory, and give it back:

```c
static int *numbers, have;

static void keep(int n)
{
	int *more = realloc(numbers, (have + 1) * sizeof *more);
	if (!more)
		return;
	numbers = more;
	numbers[have++] = n;
}

static void forget(void)
{
	free(numbers);
	numbers = NULL;
	have = 0;
}
```

> Memory you asked for has no guard at its end, unlike an array with a size: mind the count yourself.

> What was given back with `free()` must not be used any more. Setting it to `NULL` right after makes such a mistake show itself at once.

# C: several files
keys: include header extern define

Lines with `#` are done before the rest. `#include "form1.h"` puts another file in at that place.

| `"form1.h"` | what is on form 1. Studio writes it anew; it is in `build/` |
| `"form2.h"` | the same for form 2. Needed to show it or to reach what is on it |
| `"o2app.h"` | everything an app can use. `form1.h` brings it along |
| `<time.h>` | in pointed brackets: what comes with C itself |

`o2app.h` already brings `math.h`, `stdint.h`, `stdio.h`, `stdlib.h`, `string.h` and `stdarg.h`.

To share something between forms, make a `.c` and a `.h` beside them. In `shared.h`:

```h
#pragma once
extern int score;            /* there is such a thing, somewhere */
void add_score(int points);
```

In `shared.c`:

```h
#include "o2app.h"
#include "shared.h"
int score;                   /* here it is */
void add_score(int points) { score += points; }
```

Each form that writes `#include "shared.h"` can now use both. In a file that is not a form, controls carry their form's name in front: `form1_label1`, after `#include "form1.h"`.

# How an app lives
keys: event loop lifecycle load close

An app spends nearly all its time waiting. It goes like this:

1. It starts, and makes all its forms with everything on them.
2. The first form is shown, and its **Load** event is called.
3. It waits: for a finger, a key, a timer, an answer.
4. Something comes. The function you gave it is called, and runs to its end.
5. If anything changed, the form is drawn once. Then back to 3.
6. At the end, **Close** is called, and what is still running is stopped.

What follows from this:

- **One thing at a time.** Two of your functions never run at once, so they cannot get in each other's way. There is nothing to lock.
- **The screen changes after your function, not during it.** Ten calls of `set_text()` on one label show only the last.
- **A slow function is a frozen app.** What takes long goes to `run_command()`, `fetch()` or Python. They work beside the app, and only their answer waits in line.
- **Doing nothing costs nothing.** Without changes nothing is drawn, and the battery rests.

Timers tick only while their form is the one on top. They also tick when the app is in the background. The first tick comes after one interval, not at once.

# How events find your code
keys: handler sender wire

An event in the properties holds the name of a function. A double-click writes it for you: `button1_click` for the Click of button1.

- Every function of a control has the form `void name(Control *sender)`. `sender` is the control it happened to.
- Load, Close and the other events of a form: `void name(Form *form)`.
- Several controls can have the same function. `sender` tells them apart:

```c
void button1_click(Control *sender)
{
	if (sender == button1)
		toast("the first");
	else
		toast("%s", sender->name);
}
```

- `sender->tag` is a place for anything of your own that belongs to that control. The app never touches it.
- Changing a value from code calls no event. **Changed** comes only from a finger, so there are no endless circles.
- If you delete a function but its name is still in the properties, the build says which event misses it. Empty the field, or write the function.

# The files of a project
keys: folder file format o2app form

An app is a folder in `~/o2rca-apps`. *Open folder*, above the list of forms, shows it in the file manager. All of it is plain text, so you can copy it, send it, or keep it in git.

| `app.o2app` | the app's name, its forms, which one comes first; the tile's name and icon; `id` |
| `form1.form` | what is on form 1, and where |
| `form1.c` | your code for it |
| any other `.c`, `.h` | yours too, built along |
| `*.png` | pictures. They go into the program itself |
| `files/` | goes along as it is: Python, data, sounds. `app_file("name")` finds it |
| `build/` | made by Studio. Can be deleted at any time |

A `.form` looks like this:

```form
form form1
  title "hello"
  size 1080 2162
  load form1_load

button button1
  at 55 380 470 132
  text "press me"
  click button1_click
```

- `at` is left, top, width, height. A form is 1080 wide, whatever the phone's screen has.
- `wide` is the same for landscape. It is only there when you arranged landscape yourself.
- The `id` is the app's own for good. It names its folders on the phone, so you can rename the app without losing what it saved. A copy made by Studio gets a new one.

# What Start does
keys: build compile gcc warning error

1. Everything is saved.
2. Studio writes `build/form1.h` (the names on each form) and `build/app.gen.c` (which makes the forms, ties your functions to the controls and starts it all). You can read them; changes there are lost.
3. `gcc`, the C compiler, turns each `.c` into machine code, all at the same time.
4. They are joined with the shared part, which draws, listens to fingers and does all that is in `o2app.h`.
5. The program runs, in the window or on the phone. What it prints comes to *Output*.

An **error** stops the build. A **warning** does not, but is nearly always a real mistake: read it. With several errors, begin at the top: the others often come from the first.

Built in are checks that stop the app where something goes wrong, instead of somewhere later: past the end of an array, a broken stack. Studio then finds the line and shows it.

*on the phone* does steps 3 to 5 there, because the phone has another kind of processor. Your code is sent over, built and run; output and mistakes come back the same way. The shared part is built only the first time, so later starts are quick.

# How an app works on the phone
keys: shell process socket memory frame

Your app is a program of its own, beside the shell (the home screen and everything around it). They talk over a small connection:

- The app draws nothing. It sends a short list of what is on its page: words, boxes, icons, lines, pictures. The shell draws that with the same functions it draws its own pages with. So the colours, the page turns, the buttons that tip toward the finger, the questions, notices and sounds are the shell's own, not a copy.
- A new list is sent only when something changed. A page that stands still costs nothing.
- The shell tells the app how big its place is, where the fingers are, what is typed, and whether it can be seen.
- The app says when it wants the keyboard, asks something, or has something to notify.

What follows from this:

- **If your app falls over, only your app does.** Its page says so and offers to start it again. The phone goes on.
- **It runs as root**, like the shell itself. It can change everything: files, settings, hardware. A wrong command can also break everything, so only put apps there that you trust.
- **When it is not seen, it draws nothing.** Its timers and answers go on.
- Closing its card in Recents ends it. With *Goes on in the background* a fresh one starts, unseen, and it also starts with the phone. If such an app keeps falling over, it is started less and less often.

# Where things are on the phone
keys: path folder data delete uninstall

| `~/o2rca/apps/ID/` | the app: the program, its tile, its `files` |
| `~/.local/share/o2rca-apps/ID/` | what it saved: `save_value()` and `data_file()` |
| `~/.cache/o2rca-apps/` | pictures from the internet, for all apps. Can be deleted |
| `~/.cache/o2rca-studio/ID/` | where it was built. Can be deleted |

ID is the one in `app.o2app`. On this PC, what an app saves is in `~/.local/share/o2rca-apps/` too.

**Deleting an app.** Either way asks first, and whether to delete what it saved as well:

- in Studio, *Apps on phone* at the top;
- on the phone, *Settings, Apps*. There the built-in apps can also be taken off the home screen, and brought back.

If you keep what it saved and put the same app on the phone again, it finds everything as it was.

There is room for 24 apps of your own.

# C#: write the same in C#
keys: c# csharp sharp .cs language string class list mood try catch async await linq interface using dispose httpclient stringbuilder .net struct tuple yield lock goto operator from select query task.run thread cancel cancellationtoken stream streamreader headers sse

Every form is written in C or in C#, whichever you like, and one app can have both: `form1.cs` beside `form2.c`. You choose when you make an app. For a form that is still empty, right-click its code in the list of files.

Studio turns `form1.cs` into plain C at every start. The result is beside it, `form1.c`, to look at. Changes belong into the `.cs`: the other one is written anew each time. After that everything is as with C: as quick, on the phone too, with the debugger and with crash reports that point at the line in your `.cs`. Nothing of .NET is needed.

```cs
void orcinus1_click(Control sender)
{
	orcinus1.SetMood("smug");
	orcinus1.Say("I am " + orcinus1.Mood.ToString());

	Mood before = orcinus1.Mood;
	orcinus1.Mood = Mood.Happy;
}
```

Controls have the names from the property grid: `label1.Text`, `slider1.Maximum`, `switch1.Checked`. A control moves with `orcinus1.X += 20`, and stays there. Rows are `Items`:

```cs
void button1_click(Control sender)
{
	list1.Items.Add($"{textbox1.Text}, {list1.Items.Count + 1}");
	label1.Text = list1.Items[0].ToUpper();
	form2.Show();
}
```

Every function of Studio is there, with a capital letter and without the `_`: `toast()` is `Toast()`, `draw_box()` is `DrawBox()`, `fetch()` is `Fetch()`. What comes back later goes to a method of yours, or to a `=>`:

```cs
void button1_click(Control sender)
{
	Fetch("https://example.com", (ok, text) =>
	{
		if (ok) label1.Text = text.Length + " letters";
	});
}
```

Classes, lists and dictionaries:

```cs
class Song
{
	public string Title;
	public int Seconds { get; set; }
	public Song(string title, int seconds = 180) { Title = title; Seconds = seconds; }
	public override string ToString() => $"{Title} {Seconds / 60}:{Seconds % 60:00}";
}

List<Song> songs = new List<Song>();

void form1_load(Form form)
{
	songs.Add(new Song("Fin", 125));
	foreach (var s in songs) list1.Items.Add(s.ToString());
}
```

A class in a file of its own, `songs.cs`, is there for all forms.

## Waiting without standing still

`await` waits for something, and the app stays alive meanwhile. What takes a function for the answer can be awaited instead:

```cs
async void button1_click(Control sender)
{
	label1.Text = "looking...";
	try
	{
		string found = await RunCommand("nmcli -t -f SSID dev wifi list");
		foreach (var name in found.Split("\n").Where(n => n != "").Distinct().OrderBy(n => n))
			list1.Items.Add(name);
		await Task.Delay(500);
		label1.Text = list1.Items.Count + " networks";
	}
	catch (Exception e) { label1.Text = e.Message; }
}
```

When it does not work, `await` throws, and `catch` gets it. `await Ask("yes,no", "Sure?") == 1` is the first button.

## Something that takes long

`Task.Run` does long work beside the window. The app can be scrolled and tapped meanwhile, and the result comes with `await`. A `CancellationTokenSource` calls it off:

```cs
CancellationTokenSource stop;

int Primes(int until, CancellationToken token)
{
	int found = 0;
	for (int n = 2; n < until; n++)
	{
		token.ThrowIfCancellationRequested();
		bool prime = true;
		for (int d = 2; d * d <= n && prime; d++) prime = n % d != 0;
		if (prime) found++;
	}
	return found;
}

async void button1_click(Control sender)
{
	if (stop != null) { stop.Cancel(); return; }   // the second tap calls it off
	stop = new CancellationTokenSource();
	try
	{
		label1.Text = "counting...";
		int found = await Task.Run(() => Primes(3000000, stop.Token), stop.Token);
		label1.Text = found + " of them";
	}
	catch (OperationCanceledException) { label1.Text = "called off"; }
	stop = null;
}
```

- It takes turns with the window, every few thousandths of a second. So it does not get faster by starting several, and it may touch `label1` and the rest directly.
- The turns change inside your own C#. One long call into your own C still holds the window.
- `new CancellationTokenSource(5000)` calls itself off after 5 seconds. `Task.Delay(1000, stop.Token)` and everything of `HttpClient` take a token too.
- `Task.WhenAll`, `Task.WhenAny`, `Thread.Sleep`, `Progress<T>`, `SemaphoreSlim`, `Stopwatch` and `lock (something) { }` are there. `await` does not go into a `lock`.

## When something goes wrong

`try`, `catch`, `finally` and `throw` are as in any C#. `null`, a row that is not there, a wrong number and a division by zero can be caught too. What nobody catches stops the app, with the line and the reason in Output.

## using: closed in any case

What has a `Dispose()` is closed at the end of the `{ }`, also after a `return` or when something went wrong:

```cs
class Lamp : IDisposable
{
	public Lamp() { orcinus1.Say("on"); }
	public void Dispose() { orcinus1.Say("off"); }
}

void button1_click(Control sender)
{
	using (var lamp = new Lamp())
	{
		label1.Text = "bright";
	}
	using var other = new Lamp();
	label1.Text = "until the last }";
}
```

At the very top, `using Row = List<string>;` gives something a second name, and with `using static Math;` it is `Sqrt(2)` instead of `Math.Sqrt(2)`. `using System;` does no harm, but is not needed. Long names such as `System.Text.StringBuilder` work as well.

## The internet, as in .NET

`Fetch()` is the short way. `HttpClient` works too, so what you find elsewhere can stay as it is:

```cs
HttpClient client = new HttpClient { Timeout = TimeSpan.FromSeconds(30) };

async void button1_click(Control sender)
{
	try
	{
		using var ask = new HttpRequestMessage(HttpMethod.Post, "https://httpbin.org/post");
		ask.Headers.Add("X-Title", "my app");
		ask.Content = new StringContent("{\"n\": 1}", Encoding.UTF8, "application/json");
		using var answer = await client.SendAsync(ask);
		string text = await answer.Content.ReadAsStringAsync();
		label1.Text = answer.IsSuccessStatusCode ? text : "error " + (int)answer.StatusCode;
	}
	catch (TaskCanceledException) { label1.Text = "it took too long"; }
	catch (Exception e) { label1.Text = e.Message; }
}
```

There are also `GetStringAsync`, `GetAsync`, `PostAsync`, `PutAsync`, `PatchAsync`, `DeleteAsync`, `DefaultRequestHeaders`, `BaseAddress` and `FormUrlEncodedContent`.

What the server says about its answer is in `answer.Headers` and `answer.Content.Headers`:

```cs
async void button1_click(Control sender)
{
	using var client = new HttpClient();
	using var answer = await client.GetAsync("https://example.com");
	label1.Text = answer.Content.Headers.ContentType.MediaType;
	if (answer.Headers.TryGetValues("Server", out var all)) label1.Text += " from " + string.Join(", ", all);
	foreach (var h in answer.Headers) list1.Items.Add(h.Key + ": " + string.Join(", ", h.Value));
}
```

**Word by word.** With `ResponseHeadersRead` you do not wait for the whole answer. Each line is there as soon as it comes, the way an AI writes:

```cs
async IAsyncEnumerable<string> Lines(string url, string question)
{
	using var client = new HttpClient();
	using var ask = new HttpRequestMessage(HttpMethod.Post, url) { Content = new StringContent(question, Encoding.UTF8, "application/json") };
	using var answer = await client.SendAsync(ask, HttpCompletionOption.ResponseHeadersRead);
	answer.EnsureSuccessStatusCode();
	using var reader = new StreamReader(await answer.Content.ReadAsStreamAsync());
	while (await reader.ReadLineAsync() is string line)
		if (line.StartsWith("data: ")) yield return line.Substring(6);
}

async void button1_click(Control sender)
{
	label1.Text = "";
	await foreach (var piece in Lines("https://example.com/chat", "{\"stream\": true}"))
	{
		if (piece == "[DONE]") break;
		label1.Text += piece;
	}
}
```

`GetStreamAsync`, `ReadAsByteArrayAsync` and `Stream.ReadAsync` are there for what is not text. `StreamReader`, `StreamWriter`, `FileStream`, `MemoryStream`, `File.ReadAllLines` and `File.ReadAllBytes` work on files as well.

## Your own C

What is in a `.c` of the same app can be called by its name, with numbers, texts and arrays. So the lowest things stay possible: pointers, system headers, drivers.

```h
int add_up(const int *v, int n)
{
	int s = 0;
	for (int i = 0; i < n; i++) s += v[i];
	return s;
}
```

In C# that is `int all = add_up(new int[] { 1, 2, 3 }, 3);`. What Linux itself has needs one line that says how it looks:

```cs
static extern int getpid();

void button1_click(Control sender)
{
	label1.Text = "I am number " + getpid();
}
```

## What there is

- Types: `int long double float bool char string object`, all the other numbers from `sbyte` to `ulong`, `int?`, arrays, also `int[,]`, `List`, `Dictionary`, `Stack`, `Queue`, `HashSet`, `StringBuilder`, `DateTime`, `TimeSpan`, `enum`, `delegate`, `Func`, `Action`.
- Classes that extend others, `abstract`, `virtual`, `override`, interfaces, properties with a `get` and `set` of their own, `this[int i]`, your own operators such as `operator +`, `event`, `static`, and generics of your own, `class Node<T>`.
- `=>` with everything around it, methods inside methods, several methods with one name, `out`, `ref`, `params`, `name: value`, `(this string s)`.
- `?.`, `??`, `is`, `as`, `switch` with `=>`, `foreach`, `$"..."`.
- `struct`: a value of its own. `b = a` makes a copy, and so does handing it to a method.
- Tuples: `(string name, int age) who = ("Ada", 36);`, `var (a, b) = Both();`, `(a, b) = (b, a);`, also as the key of a `Dictionary`. `new { Name = "Ada", Age = 36 }` too.
- LINQ on every list: `Where`, `Select`, `OrderBy`, `ThenBy`, `GroupBy`, `Sum`, `First`, `Any` and the others. It is worked out when you go through it, so `.ToList()` keeps what is there now. Also written as a question: `from s in songs where s.Year > 1990 orderby s.Name select s.Name`.
- `yield return` in a method that gives `IEnumerable<...>`, and `foreach` over classes with a `GetEnumerator()`.
- `goto`, `goto case`, `lock`.
- `button1.Click += ...` for one more method on an event.
- Not there: packages from NuGet, because there is no .NET underneath. `decimal` counts like `double`, so for money count in whole cents. What else is missing, Studio says where it stands.

> Memory cleans itself up between two events.

# Every function: forms and controls
keys: reference

`...` stands for a text with `%` places and their values.

| `set_text(c, ...)` | changes the words on a control | `set_text(label1, "%d new", 3);` |
| `set_sub(c, ...)` | changes its small line | `set_sub(row1, "opened");` |
| `set_title(form, ...)` | changes the heading of a form | `set_title(form1, "Hello");` |
| `set_face(orcinus, face)` | how Orcinus looks: calm, closed, curious, focused, happy, smug, bored, surprised, singing or angry | `set_face(orcinus1, "happy");` |
| `set_picture(c, name)` | shows a picture of the app, a whole path, or an address. `""` takes it away | `set_picture(picture1, "cat.png");` |
| `list_add(c, ...)` | puts one more row at the end | `list_add(list1, "row %d", 1);` |
| `list_clear(c)` | takes all rows out | `list_clear(list1);` |
| `list_text(c, row)` | what a row says; `""` when there is none | `toast("%s", list_text(list1, list1->selected));` |
| `set_count(c, rows)` | DrawList: how many rows there are | `set_count(drawlist1, 20);` |
| `scroll_to(c, row)` | brings a row into sight | `scroll_to(list1, list1->count - 1);` |
| `chart_add(c, value)` | Chart and SoundWave: one more value on the right | `chart_add(chart1, 21.5);` |
| `chart_clear(c)` | takes all values out | `chart_clear(chart1);` |
| `bar_add(c, value, ...)` | Bars: one more, with its word | `bar_add(bars1, 12, "mon");` |
| `chat_add(c, mine, ...)` | Chat: a message; `mine` 1 is on your side | `chat_add(chat1, 1, "Yes!");` |
| `log_add(c, ...)` | Log: a line. A `\n` in it makes several | `log_add(log1, "%d files", 12);` |
| `show_form(form)` | puts a form on top | `show_form(form2);` |
| `close_form()` | back to the one before; after the last one the app ends | `close_form();` |
| `message_box(...)` | a message with OK | `message_box("There is no internet.");` |
| `toast(...)` | a notice at the edge that goes after 2.6 seconds | `toast("saved");` |
| `ask(answered, buttons, ...)` | a question with up to 3 buttons, `"delete,cancel"`. `answered(1)` is the first of them, `answered(0)` the back arrow | `ask(answered, "delete,cancel", "Delete %s?", "all");` |
| `redraw()` | draw anew, when nothing else says that something changed | `redraw();` |
| `seconds()` | a clock that only goes forward: for measuring how long something took | `double from = seconds();` |

# Every function: drawing
keys: reference

Only inside a Paint event. x, y count from the upper left corner of the canvas or row.

| `rgb(r, g, b)` | a colour, each part 0 to 255 | `draw_box(0, 0, 200, 90, rgb(255, 120, 0));` |
| `grey(level)` | 0 black to 255 white | `draw_box(0, 0, 200, 90, grey(40));` |
| `draw_box(x, y, w, h, c)` | a filled box | `draw_box(0, 0, 200, 90, grey(40));` |
| `draw_line(x0, y0, x1, y1, thick, c)` | a line | `draw_line(20, 20, 300, 200, 6, grey(255));` |
| `draw_circle(x, y, radius, thick, c)` | a ring; thick 0 fills it | `draw_circle(200, 200, 60, 0, grey(255));` |
| `draw_words(x, y, size, c, ...)` | one line of text; its letters are 8 times size high | `draw_words(20, 40, 6, grey(255), "%d points", 12);` |
| `words_width(size, text)` | how wide that would be | `int wide = words_width(6, "hello");` |
| `letter_width(percent)` | how wide the letters of the heading font are in what comes after it, until the event ends; a size with 32 added is that font | `letter_width(22); draw_words(20, 40, 9 + 32, grey(255), "flipper zero");` |
| `draw_text_block(x, y, w, lines, size, c, text)` | a text over several lines; gives back how high it was | `draw_text_block(20, 40, 600, 3, 5, grey(170), "A longer text");` |
| `text_block_height(w, lines, size, text)` | how high it would be, without drawing | `int high = text_block_height(600, 3, 5, "A longer text");` |
| `draw_icon(icon, x, y, half, c)` | an icon around the middle x, y; `half` is half its size | `draw_icon("heart", 200, 200, 50, grey(255));` |
| `draw_picture(name, x, y, w, h, cut)` | cut 1 fills the place, 0 shows all of it. Gives back 0 while it is still on its way | `draw_picture("cat.png", 0, 0, 300, 200, 1);` |
| `draw_tone(tone)` | for the pictures after it: 0 as they are, 1 grey, 2 grey and turned round | `draw_tone(1);` |

# Every function: internet and programs
keys: reference

`done` is a function of yours, `void done(int ok, const char *text)`, and is called later.

| `fetch(url, done)` | gets a page or data | `fetch("https://example.com", done);` |
| `fetch_with(method, url, headers, body, done)` | the same with `"POST"` and so on. Headers one on a line, or `NULL`; body or `NULL` | `fetch_with("POST", "https://example.com", NULL, "a=1", done);` |
| `download(url, file, done)` | straight into a file | `download("https://example.com/a.mp3", data_file("a.mp3"), done);` |
| `fetch_timeout(seconds)` | for the next fetch: how long it may take at most. After that `ok` is 0 | `fetch_timeout(10);` |
| `fetch_status()` | inside the answer: 200, 404... | `toast("%d", fetch_status());` |
| `fetch_header(name)` | inside the answer: what the server said about it, or `NULL`. `""` is all of it, one on a line | `const char *left = fetch_header("x-ratelimit-remaining");` |
| `fetch_piece(&bytes)` | inside the answer: what came, when it is not text | `int n; const void *d = fetch_piece(&n);` |
| `fetch_stream(method, url, headers, body, part)` | the answer piece by piece. `part(more, text)`: 2 it begins, 1 a piece, 0 the end | `fetch_stream("GET", "https://example.com", NULL, NULL, done);` |
| `fetch_number()` | which fetch was started last | `int mine = fetch_number();` |
| `fetch_stop(number)` | calls it off. Its answer is then "stopped" | `fetch_stop(fetch_number());` |
| `run_command(command, done)` | a line for the Linux shell; text is what it printed, ok whether it went well | `run_command("uname -r", done);` |
| `start_program(command, heard, ended)` | one that stays. `heard(l, line)` for each line it prints, `ended(l)` when it is over | `Link *ping = start_program("ping 127.0.0.1", heard, ended);` |
| `start_python(file, heard, ended)` | the same with a Python file from `files` | `Link *helper = start_python("helper.py", heard, ended);` |
| `open_socket(url, headers, heard, ended)` | a WebSocket, `wss://...`; `heard` gets each message | `Link *live = open_socket("wss://example.com", NULL, heard, ended);` |
| `send_line(l, ...)` | something to a program or socket | `send_line(helper, "hello");` |
| `close_link(l)` | ends it | `close_link(helper);` |
| `link_open(l)` | 1 while it is there | `if (link_open(helper)) toast("still there");` |

# Every function: texts and what is kept
keys: reference

| `format_text(...)` | puts a text together | `const char *s = format_text("%d of %d", 2, 5);` |
| `url_text(s)` | makes a text safe inside an address | `const char *s = url_text("two words");` |
| `json_text(json, path)` | a text out of JSON, `"songs.0.name"` | `const char *name = json_text(text, "songs.0.name");` |
| `json_number(json, path)` | a number out of it | `double long_ = json_number(text, "songs.0.length");` |
| `json_count(json, path)` | how many there are in a list or object | `int n = json_count(text, "songs");` |
| `json_key(json, path, i)` | the i-th name of an object | `const char *name = json_key(text, "songs", 0);` |
| `json_value(json, path, i)` | the i-th thing of a list or object | `const char *song = json_value(text, "songs", 0);` |
| `json_quoted(s)` | with quotes, to put into JSON | `const char *s = json_quoted(textbox1->text);` |
| `save_value(key, ...)` | keeps a value for good | `save_value("level", "%d", 50);` |
| `saved_value(key, otherwise)` | what was kept, or the other | `int level = atoi(saved_value("level", "50"));` |
| `app_file(name)` | where a file of the project's `files` folder is | `sound_play(app_file("song.mp3"));` |
| `data_file(name)` | a place of the app's own, to write to | `write_file(data_file("notes.txt"), "hello");` |
| `read_file(path)` | a whole file as a text, up to 32 MB; `""` when it is not there | `const char *s = read_file(data_file("notes.txt"));` |
| `write_file(path, text)` | writes it, all or nothing: 1 when it worked | `write_file(data_file("notes.txt"), "hello");` |

> What gives back a text here gives it only until your function ends. `strdup()` it to keep it.

# Every function: sound, place and notifications
keys: reference

| `sound_play(what)` | a file or an address. Ends the one before | `sound_play(app_file("song.mp3"));` |
| `sound_pause()` | holds on | `sound_pause();` |
| `sound_resume()` | goes on | `sound_resume();` |
| `sound_stop()` | ends | `sound_stop();` |
| `sound_seek(seconds)` | jumps there | `sound_seek(60);` |
| `sound_volume(percent)` | how loud this app is, 0 to 100 | `sound_volume(40);` |
| `sound_playing()` | 1 while it plays | `if (sound_playing()) sound_pause();` |
| `sound_at()` | where it is, in seconds | `int at = sound_at();` |
| `sound_length()` | how long it is, in seconds | `int all = sound_length();` |
| `sound_level()` | how loud it is right now, 0 to 100 | `chart_add(wave1, sound_level());` |
| `on_sound_end(ended)` | `ended(ok)` when it is over; ok 0: it could not be played | `on_sound_end(over);` |
| `set_buttons(activity, which)` | which buttons your app has, `""` for none; a call has `mute hold keypad` | `set_buttons(activity1, "previous play next seek");` |
| `set_mark(activity, button, on)` | lights a button: like, shuffle; repeat 1 all, 2 one | `set_mark(activity1, "like", 1);` |
| `mark_of(activity, button)` | whether it is lit | `if (mark_of(activity1, "like")) toast("liked");` |
| `set_album(activity, ...)` | the album under the artist | `set_album(activity1, "Greatest Hits");` |
| `set_words(activity, lyrics)` | the words of the song, as LRC or just lines | `set_words(activity1, "[00:01.0]The first line");` |
| `gps_start(moved)` | `moved(const Place *p)` about once a second | `gps_start(moved);` |
| `gps_stop()` | ends it | `gps_stop();` |
| `metres_between(lat1, lon1, lat2, lon2)` | how far apart two places are | `double m = metres_between(55.75, 37.61, 59.93, 30.33);` |
| `app_visible()` | 1 while the app is on the screen | `if (!app_visible()) notify("Tea", "it is ready");` |
| `notify(title, ...)` | sends a notification | `notify("Tea", "it is ready");` |
| `on_notification(opened)` | `opened(title)` when one was tapped | `on_notification(opened);` |

What is in a `Place`: `lat`, `lon`, `height`, `accuracy` (metres), `speed` (metres a second), `course` (degrees, -1 not known), `sure` (0: no position yet), `satellites`, `refused` (1: the user said no).

# Every function: C's own, the useful ones
keys: atoi atof strlen strcmp strstr strchr snprintf strdup free rand abs fabs sqrt sin cos fmin fmax floor time

C has many more. These come up most in an app. They are there without an `#include`, except where it says so.

| `atoi(s)` | a whole number out of a text; 0 when there is none | `int n = atoi(textbox1->text);` |
| `atof(s)` | a number with a point out of a text | `double d = atof(textbox1->text);` |
| `strlen(s)` | how long a text is, in bytes | `if (strlen(textbox1->text) < 4) toast("too short");` |
| `strcmp(a, b)` | 0 when two texts are the same | `if (!strcmp(textbox1->text, "yes")) toast("yes!");` |
| `strstr(text, part)` | where a text has another in it, or `NULL` | `if (strstr(textbox1->text, "cat")) toast("a cat");` |
| `strchr(text, letter)` | where the first such letter is, or `NULL` | `char *dot = strchr(textbox1->text, '.');` |
| `strdup(s)` | a copy that stays until you `free()` it | `char *mine = strdup(textbox1->text);` |
| `free(p)` | gives back what `strdup()` or `malloc()` gave | `free(mine);` |
| `snprintf(to, size, ...)` | writes a text into a `char` array, never past its end | `snprintf(line, sizeof line, "%d of %d", 2, 5);` |
| `printf(...)` | a line into Studio's output, for finding mistakes | `printf("here, n is %d\n", 5);` |
| `rand()` | a big number by chance; `% 6` makes it 0 to 5 | `int dice = rand() % 6 + 1;` |
| `abs(n)` | without the minus, for whole numbers | `int far = abs(slider1->value - 50);` |
| `fabs(x)` | the same for numbers with a point | `double far = fabs(0.5 - seconds());` |
| `fmin(a, b)` | the smaller one | `double low = fmin(3, 5);` |
| `fmax(a, b)` | the bigger one | `double high = fmax(3, 5);` |
| `floor(x)` | the whole number below | `int whole = floor(7.9);` |
| `sqrt(x)` | the square root | `double side = sqrt(2);` |
| `sin(x)` | the sine; the angle is in radians, a full turn is 2 * `M_PI` | `double y = sin(seconds());` |
| `cos(x)` | the cosine | `double x = cos(seconds());` |

# Every field of a control
keys: field reference sender->

Read and change them with `->`. After your function the form is drawn anew.

| `name` | what it is called in the code. Only to read | `toast("%s", sender->name);` |
| `form` | the form it is on. Only to read | `set_title(sender->form, "Hello");` |
| `kind` | what sort of control it is. Only to read | `if (sender->kind == button1->kind) toast("a button");` |
| `x` | how far from the left, 0 to 1080 | `button1->x = 100;` |
| `y` | how far from the top | `button1->y += 20;` |
| `w` | how wide, the whole form is 1080 | `button1->w = 400;` |
| `h` | how high | `button1->h = 140;` |
| `visible` | 1 there, 0 hidden | `button1->visible = 0;` |
| `enabled` | 0: grey, and it cannot be touched | `button1->enabled = 0;` |
| `text` | its words, to read. Change them with `set_text()` | `toast("%s", textbox1->text);` |
| `sub` | its small line, to read. Change it with `set_sub()` | `toast("%s", row1->sub);` |
| `value` | its number. A Progress with -1 is busy | `slider1->value = 50;` |
| `min` | the lowest number | `slider1->min = 0;` |
| `max` | the highest number | `slider1->max = 200;` |
| `checked` | 1 on, 0 off | `switch1->checked = 1;` |
| `selected` | the chosen row, from 0; -1: none | `list1->selected = 0;` |
| `count` | how many rows it has | `toast("%d rows", list1->count);` |
| `interval` | timer: milliseconds from one tick to the next | `timer1->interval = 500;` |
| `size` | how big the letters are, 3 to 16 | `label1->size = 12;` |
| `letter_width` | of the heading font: 100 as it is, 0 the narrowest | `label1->letter_width = 40;` |
| `shade` | 0 black to 255 white | `label1->shade = 120;` |
| `filled` | 1: white with black words | `button1->filled = 1;` |
| `multiline` | 1: Enter makes a new line | `textbox1->multiline = 1;` |
| `key` | the key that was tapped: `'0'` to `'9'`, `'*'`, `'#'`, 8 delete, 13 done; Media `'<'`, `'p'`, `'>'`; an activity and a call have more | `if (keypad1->key == 13) toast("done");` |
| `data` | the numbers in a chart | `toast("%.1f", chart1->data[0]);` |
| `points` | how many numbers are in a chart | `toast("%d values", chart1->points);` |
| `held` | 1 while a finger is on it | `if (!seek1->held) seek1->value = 30;` |
| `row` | the row to draw or to measure, from 0 | `draw_words(0, 40, 6, grey(255), "row %d", sender->row);` |
| `row_h` | how high that row is; set it in Measure | `sender->row_h = 200;` |
| `step` | how far one tap goes | `stepper1->step = 5;` |
| `columns` | how many beside each other | `grid1->columns = 3;` |
| `touch_x` | where the finger is, from its left edge | `draw_circle(sender->touch_x, 300, 60, 0, grey(255));` |
| `touch_y` | where the finger is, from its top | `draw_circle(300, sender->touch_y, 60, 0, grey(255));` |
| `touch_down` | 1 while the finger is on it | `if (sender->touch_down) toast("touched");` |
| `touch2_x` | the second finger, from the left edge | `draw_circle(sender->touch2_x, 300, 60, 0, grey(255));` |
| `touch2_y` | the second finger, from the top | `draw_circle(300, sender->touch2_y, 60, 0, grey(255));` |
| `touch2_down` | 1 while the second finger is on it | `if (sender->touch2_down) toast("two fingers");` |
| `pinch` | how much two fingers grew it since the last time; 1: not | `zoom *= sender->pinch;` |
| `pinch_x` | the middle between the fingers, from the left | `int x = sender->pinch_x;` |
| `pinch_y` | the middle between the fingers, from the top | `int y = sender->pinch_y;` |
| `pan_x` | how far two fingers moved sideways | `left += sender->pan_x;` |
| `pan_y` | how far two fingers moved down | `top += sender->pan_y;` |
| `tag` | yours: any text or address to remember with it | `button1->tag = "red";` |

Of a form: `name`, `title`, `w`, `h`, `tag`, `controls` (all of them, one after another) and `count`:

```c
void form1_load(Form *form)
{
	for (int i = 0; i < form->count; i++)
		form->controls[i]->shade = 200;
}
```

# What an app cannot do
keys: limit limitation

- No function waits for an answer. Everything slow comes back through a function of yours.
- One sound at a time.
- Icons cannot be changed from code. Put two controls on top of each other and show one of them.
- Rows cannot be taken out of a list one by one: clear it, and add the rest again.
- On the PC `sudo` cannot ask for a password. On the phone your app is root anyway.
- 24 apps on the phone, 30 notifications a minute, 32 MB for `read_file()`, 64 MB for an answer from the internet.
- It is C, not C#: no classes, and no `text1.text = "..."`.

Everything Linux can do is still in reach, through `run_command()`, `start_program()` and Python.

# Words that come up
keys: glossary meaning

| **app, project** | the folder with your forms and code, and what comes out of it |
| **array** | a row of boxes with one name |
| **build, compile** | turn the code into a program |
| **canvas** | an empty place where you draw yourself |
| **control** | a thing on a form: a button, a label |
| **event** | something happened: a tap, a tick |
| **form** | one page of an app |
| **function** | a piece of work with a name |
| **header, .h** | a file that says what there is, so that others can use it |
| **pointer** | the place where something is |
| **property** | something you set in the designer: Text, Icon |
| **shell** | the phone's home screen and all around it. Also the Linux program that runs commands |
| **struct** | things that belong together, under one name |
| **variable** | a box with a name |
