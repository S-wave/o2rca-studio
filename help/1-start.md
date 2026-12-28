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
keys: shortcuts keyboard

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
| Ctrl + wheel | zoom the designer |
| Ctrl + Space | finish the word, in the code |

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
