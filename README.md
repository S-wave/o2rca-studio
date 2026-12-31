# O²RCA Studio

A visual app builder for [O²RCA](https://o2rca.xyz), an independent Linux phone OS with its own interface.
Draw a form, double-click a button, write what it does in C, press F5.

![The designer: a tea timer with Orcinus](pictures/studio-design.webp)

The app runs in a window on the computer, or on the phone, where it gets a tile next to the system's own.

- **C or C#**, form by form: `form1.cs` beside `form2.c` in one app. Studio turns the C# into plain C you can read; nothing of .NET is needed. Classes, structs, interfaces, generics, tuples, LINQ, `yield`, `try`/`catch`, `async`/`await`, `Task.Run` and `HttpClient` with streams are there, and C# can call your own C. NuGet packages are not.
- **43 parts**, the ones O²RCA's own pages are made of: tiles, lists, tabs, charts, a chat, music controls, an empty canvas, and Orcinus, who says what you tell him.
- **More than buttons:** internet, sound, GPS, pinch, notifications, going on in the background. Python can run beside the C.
- **Portrait and landscape:** design one and Studio arranges the other.
- **Hints while you type**, mistakes marked before you run, breakpoints, and crash reports that name the line.
- **An editor for code:** find and replace in one file or all, go to where a name is made, every place that uses it, rename, tidy, brackets that come in twos.
- **Help inside** (F1): C from the beginning, every part and every function, with examples that a test compiles.

![The code: 36 lines of C](pictures/studio-code.webp)

## Start it

Studio runs on Linux. It needs Python 3, GTK 4, GtkSourceView 5, gcc, gdb and FreeType.

One line for Fedora, Debian, Ubuntu, Arch and openSUSE. It installs what is missing, puts Studio into your apps menu, and starts it:

```
curl -fsSL https://raw.githubusercontent.com/s-wave/o2rca-studio/main/install.sh | sh
```

Or by hand, on Fedora:

```
sudo dnf install python3-gobject gtk4 gtksourceview5 gcc gdb freetype
```

Then:

```
git clone https://github.com/S-wave/o2rca-studio
cd o2rca-studio
./studio.sh
```

You don't need the phone to make and try an app. `examples/` has a music player, a map and a chat; the start page makes you a copy of each.

## With the phone

1. On the phone: *Settings > Developer > Let computers debug*.
2. Connect it to the computer with a USB cable and unlock it.
3. In Studio, choose *on the phone* next to Start and press Start. The first time the phone asks whether to pair with this computer, with its name and a number. Studio shows the same: tap *Pair*. Later, *Phone > Pair* shows how the two are connected and parts them again.

After that it goes by itself. A phone that was reset asks once more. The phone keeps a list of the computers it lets in, and you can take one off there.
*Phone screen* also needs GStreamer.

**An app runs as root on the phone.** It may do whatever the system may do, so put only apps there that you trust.

## More

- [How it works](HOW-IT-WORKS.md): the files, the runtime, the tests.
- [The help as text](help/), and [all of it on one page](help/o2rca-studio-help.html).
- [What is not ours](CREDITS.md): fonts, emojis, FreeType.

O²RCA's shell itself is not here. `sync-shell.sh`, `test/host.sh`, `test/host-on-phone.sh` and `test/gallery.sh` need its source.

## Licence

Studio is under the [MIT licence](LICENSE). The apps you make with it are yours.
The fonts, emojis and FreeType headers have [their own licences](CREDITS.md).
The name O²RCA, its logo and Orcinus are not under the MIT licence; they belong to O²RCA.

Apps made by other people are not checked or approved by O²RCA.
