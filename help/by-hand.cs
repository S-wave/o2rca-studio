How some examples of the help are said in C#. test/cs-help-test.py compiles every one of them.
////
#include <time.h>

void timer1_tick(Control *sender)
////
void timer1_tick(Control sender)
{
	label1.Text = DateTime.Now.ToString("HH:mm:ss");
}
////
static char number[20];

void keypad1_click(Control *sender)
////
string number = "";

void keypad1_click(Control sender)
{
	if (sender.Key == 8) { if (number != "") number = number.Substring(0, number.Length - 1); }
	else if (sender.Key == 13) Toast("done: " + number);
	else number += (char)sender.Key;
	label1.Text = number;
}
////
void bars1_changed(Control *sender)
////
void bars1_changed(Control sender)
{
	Toast(sender.Items[sender.Selected]);
}
////
static const char *name[] = {"Ann", "Bob", "Cleo"};

void form1_load(Form *form)
////
string[] names = { "Ann", "Bob", "Cleo" };

void form1_load(Form form)
{
	drawlist1.SetCount(names.Length);
}

void drawlist1_paint(Control sender)
{
	if (sender.TouchDown) DrawBox(0, 0, sender.Width, 120, Grey(40));   // a finger is on it
	DrawCircle(60, 60, 44, 0, Grey(60));
	DrawWords(130, 40, 6, Grey(255), names[sender.Row]);
}

void drawlist1_changed(Control sender)
{
	Toast(names[sender.Selected]);
}
////
static int px[5000], py[5000], points;

void canvas1_touch(Control *sender)
////
class Point { public int X, Y; }

List<Point> points = new List<Point>();

void canvas1_touch(Control sender)
{
	points.Add(new Point { X = sender.TouchX, Y = sender.TouchY });
}

void canvas1_paint(Control sender)
{
	foreach (Point p in points) DrawCircle(p.X, p.Y, 8, 0, Grey(255));
}
////
static void found(int ok, const char *text)
////
void found(bool ok, string text)
{
	list1.Items.Clear();
	foreach (string line in text.Split('\n')) if (line != "") list1.Items.Add(line);
}

void button1_click(Control sender)
{
	RunCommand("nmcli -t -f SSID dev wifi list", found);
}
////
static const char *quoted(const char *s)
////
string quoted(string s) { return "'" + s.Replace("'", "'\\''") + "'"; }

void joined(bool ok, string text) { Toast(ok ? "connected" : "it said no"); }

void button1_click(Control sender)
{
	RunCommand($"nmcli dev wifi connect {quoted(list1.Items[list1.Selected])} password {quoted(textbox1.Text)}", joined);
}
////
static char *kept;

static void got(int ok, const char *text)
////
string kept = "";

void got(bool ok, string text)
{
	kept = text;   // in C# a text stays as long as you need it
}
////
#include <time.h>

void form1_load(Form *form)
////
void form1_load(Form form)
{
	label1.Text = DateTime.Now.ToString("d.MM.yyyy");
}
////
void ada_calls(void)                       /* your server says so */
////
void AdaCalls()                            // your server says so
{
	call1.Text = "Ada";
	call1.State = CallState.Incoming;
}

void call1_changed(Control sender)         // the user did something
{
	if (sender.Key == 'a') Toast("answered: connect the sound");
	if (call1.State == CallState.Held) Toast("send no sound now");
	if (call1.State == CallState.None) Toast("hung up: tell the other side");
}

void call1_click(Control sender)
{
	if (sender.Key == 'm') Toast(call1.Muted ? "microphone off" : "microphone on");
}

void AdaHangsUp() { call1.State = CallState.None; }
