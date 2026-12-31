# Your first app
keys: start first new

1. **New app**, give it a name. An empty form opens.
2. Click **Button** in the toolbox, then draw it on the form. Do the same with a **Label**.
3. Double-click the button. Studio writes its function and puts the cursor inside.
4. Write what it does:

```c
void button1_click(Control *sender)
{
	set_text(label1, "Hello!");
}
```

5. Press **F5**. The app runs. **Shift+F5** stops it.

To run it on the phone, choose *on the phone* next to Start. *Put on phone* gives it a tile of its own.

> A control's name is its variable: `label1` in the code is the thing called label1 on the form. Rename it in the properties and the code follows.

# From C# to here
keys: c# csharp winforms

If you know Windows Forms, most of it is the same with other words.

| C# | here |
| `label1.Text = "hi";` | `set_text(label1, "hi");` |
| `string s = textBox1.Text;` | `const char *s = textbox1->text;` |
| `trackBar1.Value` | `slider1->value` |
| `checkBox1.Checked = true;` | `check1->checked = 1;` |
| `button1.Enabled = false;` | `button1->enabled = 0;` |
| `button1.Visible = false;` | `button1->visible = 0;` |
| `new Form2().Show();` | `show_form(form2);` |
| `this.Close();` | `close_form();` |
| `MessageBox.Show("hi");` | `message_box("hi");` |
| `listBox1.Items.Add("one");` | `list_add(list1, "one");` |
| `Process.Start("ls")` | `run_command("ls", done);` |
| `$"{n} of {m}"` | `"%d of %d", n, m` |

> Numbers and yes/no are set with `=`. Texts are not: use `set_text()`, `set_sub()`, `set_title()`, `set_picture()`.

# Putting values into text
keys: printf format %d %s

Every function that takes a text also takes values for it. A `%` marks the place.

| `%d` | a whole number |
| `%s` | a text |
| `%.1f` | a number with one digit after the point |
| `%02d` | a whole number, at least two digits: 07 |
| `%%` | the % sign itself |

```c
set_text(label1, "%d of %d", slider1->value, slider1->max);
set_text(label2, "Hello, %s!", textbox1->text);
set_text(label1, "%d %%", progress1->value);
```

> Text from outside (typed in, or from the internet) always goes behind a `"%s"`: `set_text(label1, "%s", textbox1->text)`. Alone, a % sign inside it could crash the app.

# Keys and mouse in Studio
keys: shortcuts keyboard edit menu

| F1 | help for what is chosen or under the cursor |
| F5, Shift+F5 | start, stop |
| F9 | a breakpoint on this line, or away with it |
| F10, F11, Shift+F11 | at a breakpoint: step over, into, out |
| F6 | build only |
| F8 | the phone's screen |
| Ctrl+Shift+O | the project's folder in the file manager |
| F7, Shift+F7 | the code, the designer |
| F4 | to the properties |
| Ctrl+S | save |
| Ctrl+T | turn the running phone window |
| Ctrl+Z, Ctrl+Y | undo, redo |
| Ctrl+C, Ctrl+X, Ctrl+V | copy, cut, paste controls |
| Arrow keys | move what is chosen; with Shift: resize it |
| Ctrl + arrow keys | the same, one dot at a time |
| Two fingers apart or together on the touchpad, Ctrl + wheel, Ctrl and plus or minus | zoom the designer |
| Ctrl+0 | the whole phone again |
| Ctrl+Q | close all windows; the next start brings them back |
| Ctrl + Space | finish the word, in the code |

In the code, and most of it also under *Edit* at the top or with the right mouse button:

| Ctrl+F, Ctrl+H | find, replace, in this file |
| F3, Shift+F3 | the next one, the one before |
| Ctrl+Shift+F | find and replace in all files |
| Ctrl+P | go to a file, a function or a control by a few letters of its name |
| Ctrl+G | go to a line |
| F12, or Ctrl and a click | to where this name is made |
| Shift+F12 | everywhere this name is used |
| Alt+Left, Alt+Right | back to where you were, and forward |
| F2 | rename, everywhere at once |
| Ctrl+/ | make a comment of these lines, or not |
| Ctrl+D | the same line once more |
| Ctrl+Shift+K | delete the line |
| Alt+Up, Alt+Down | move the line |
| Shift+Alt+F | tidy: every line as far in as its brackets say |
| Ctrl and plus, minus, 0, wheel | bigger and smaller letters |
| Ctrl+Tab, Ctrl+W | the next tab, close this one |

# Several apps at once
keys: windows two projects second another window side split copy between

Every app has a window of its own, as many as you want. **New app** and **Open** leave the one you have alone and open the next beside it. An app that is open already only comes to the front.

- For two side by side, press **Super+Left** in one and **Super+Right** in the other. In a narrow window the buttons at the top fold into menus.
- Controls can be copied from one app into another with Ctrl+C and Ctrl+V. Their pictures come along, their code does not.
- On this PC all of them can run at the same time. On the phone Studio tries one at a time: starting the second ends the first. Apps with a tile are not touched by that.
- **Ctrl+Q** closes all of them, and the next start brings all of them back.

# Finding your way in the code
keys: find search replace rename refactor definition usages references goto jump back tidy format indent brackets comment regex pattern

**Find.** Ctrl+F looks while you type. Enter goes on, Shift+Enter goes back, Esc returns to the code. *Aa* lets capital letters count, *word* finds only whole words, and *.\** takes a pattern: `\d+` is any number. In a pattern, `( )` can be used again when replacing, as `\1`. Ctrl+Shift+F does the same in all files, in the tab *Find* at the bottom.

**Names.** With the cursor on a name:

- **F12** goes to where it is made. For a control that is the designer, for a function of Studio its page here. Alt+Left comes back.
- **Shift+F12** lists every place that uses it.
- **F2** gives it a new name, everywhere at once. A variable of one function changes only there, and what stands in texts and comments stays. When several classes have something with this name, Studio lists the places instead of guessing.
- Leave the mouse on it for a moment, and it says what it is, with the comment above it. On a red line it says what is wrong.

**Brackets.** `(`, `[`, `{` and `"` bring their other half. Type the other half anyway, and the cursor only steps over it. With something chosen, they go around it. Enter after `{` starts a block.

**Tidy.** Shift+Alt+F moves every line as far in as its brackets say, or only the lines you chose. In Python it does nothing, because there the space in front has a meaning.

The next time you open an app, its tabs are open as you left them.

# Portrait and landscape
keys: landscape portrait orientation showin anchor

The two buttons over the designer are the two ways of holding the phone. They hold the same controls, each with its own place and size.

- Until you move something in landscape, it arranges itself. Right click, *Arrange landscape for me* goes back to that.
- **ShowIn** keeps a control for only one of the two.
- **Anchor** says which edges a control keeps its distance to. With left and right it grows as the screen does.

```c
if (form1->w > form1->h) set_text(label1, "landscape");
```

# On the phone
keys: publish tile background

- **on the phone** next to Start: the app is built there and shown at once. Its output and mistakes come back to Studio.
- **Put on phone**: a tile, with the name and icon you choose. 
- **Phone screen** (F8) shows the phone's own screen in a window, as it happens, and you use it from here: the mouse is a finger, the wheel scrolls, Ctrl with the mouse is two fingers, and what you type goes into the phone. Ctrl+V pastes. Power and volume are at the top. It shows everything that is on the screen, Linux apps too.
- **Apps on phone** lists what is there and deletes it. On the phone itself: *Settings, Apps*. Both ask first, and whether to delete what the app saved too.
- After changing an app, put it on the phone again: the one there does not change by itself.
- **Goes on in the background**: starts with the phone, and goes on when its card is closed. For apps that wait for messages.

> The app runs as your own user, so it can reach your files and programs like you can.

# Hints while you write
keys: hint hints tab completion suggest offers arguments ctrl+space

Type two letters, and a list offers what fits: functions, your controls, your own functions. Each says what it does, and the chosen one shows a line that uses it.

- **Tab** puts the chosen one in, a function with its brackets.
- **Up and down** choose another one, **Esc** sends the list away, **Ctrl+Space** shows everything.
- Between the brackets the hint says which argument comes next. Tab at the end goes behind the brackets.
- After `->` it lists what a control has, the most useful for its kind first.
