using System;
using System.Collections.Generic;

enum Size { Small, Big = 5, Huge }

const int Most = 3;
List<Song> songs = new List<Song>();
Dictionary<string, int> ages = new Dictionary<string, int>();
Random dice = new Random();
int turn = 0;
string trace = "";

int Next(string name) { trace += name; return ++turn; }
static double Half(int n) => n / 2.0;
bool IsEven(int n) { return n % 2 == 0; }

int Fib(int n)
{
	if (n < 2) return n;
	return Fib(n - 1) + Fib(n - 2);
}

void form1_load(Form form)
{
	Console.WriteLine("hello " + 5 + " " + 2.5 + " " + true + " " + 'x'); // hello 5 2.5 True x
	Console.WriteLine(1 + 2 + "3" + 4 + 5); // 3345
	Console.WriteLine($"{7 / 2} {7 / 2.0} {7 % 3} {-7 / 2:D3} {3.14159:F2} {1234567.891:N1} {5:00} {{x}}"); // 3 3.5 1 -003 3.14 1,234,567.9 05 {x}
	Console.WriteLine(Next("a") * 10 + Next("b") + trace); // 12ab
	Console.WriteLine(Fib(20) + " " + Half(5) + " " + IsEven(4)); // 6765 2.5 True
	songs.Add(new Song("Orca", 125));
	songs.Add(new Song("Fin"));
	songs.Insert(0, new Song("First") { Seconds = 61 });
	Console.WriteLine(songs[1] + ", " + songs[2].Long + ", " + songs.Count + ", " + Song.Made); // Orca 2:05, 1:00, 3, 3
	string all = "";
	foreach (var s in songs) { if (s.Title == "Fin") continue; all += s.Title + ";"; }
	Console.WriteLine(all); // First;Orca;
	int[] a = { 5, 3, 9 };
	a[1] += 10; a[0]++;
	Array(a);
	Console.WriteLine(string.Join(", ", a) + " " + a.Length); // 6, 9, 13 3
	ages["Ann"] = 30; ages["Bob"] = 5; ages["Ann"] += 1;
	foreach (var p in ages) all += p.Key + p.Value;
	Console.WriteLine(all + ages.Count + ages.ContainsKey("Bob") + ages.Remove("Bob") + ages.ContainsKey("Bob")); // First;Orca;Ann31Bob52TrueTrueFalse
	Size z = Size.Big; Size q = (Size)6;
	Console.WriteLine(z + " " + q + " " + (int)z + " " + (z == Size.Big)); // Big Huge 5 True
	string t = "  Привет, Orca  ";
	Console.WriteLine(t.Trim().ToUpper() + t.Trim().Length + t.Trim()[1] + t.IndexOf("Orca") + t.Trim().Substring(8, 2)); // ПРИВЕТ, ORCA12р10Or
	Console.WriteLine("a,b,,c".Split(',').Length + "abcabc".Replace("bc", "-") + "x".PadLeft(3, '0') + "abc".Contains("bc")); // 4a-a-00xTrue
	if (int.TryParse("42", out int n) && !int.TryParse("4x", out var bad)) Console.WriteLine(n + bad + int.Parse("8") + " " + double.Parse("2.5")); // 50 2.5
	switch ("two") { case "one": Console.WriteLine("no"); break; case "two": case "three": all = "sw"; break; default: all = ""; break; }
	switch (z) { case Size.Small: all += "s"; break; case Size.Big: all += "b"; break; }
	Console.WriteLine(all + (n > 40 ? " more" : " less")); // swb more
	int i = 0; do { i += 2; if (i == 6) break; } while (true); while (i > 1) i--; for (int x = 0, y = 9; x < y; x++, y--) i += x;
	Console.WriteLine(i + " " + Math.Max(3, 4.5) + " " + Math.Round(2.567, 1) + " " + Math.Abs(-3) + " " + (int)3.9 + " " + Math.Sqrt(16)); // 11 4.5 2.6 3 3 4
	string nothing = null; long big = 3000000000; char c = 'a'; c++;
	Console.WriteLine((nothing ?? "none") + nothing + big * 2 + c + (nothing == null) + (char)65 + 0x1f); // none6000000000bTrueA31
	int r = dice.Next(1, 7); Console.WriteLine((r >= 1 && r <= 6) + " " + (0.1 + 0.2) + " " + 1e20 + " " + 100.0); // True 0.30000000000000004 1E+20 100
	label1.Text = "a"; string old = label1.Text; label1.Text += "b"; label1.text = label1.Text + old;
	Console.WriteLine(label1.Text + old); // abaa
	list1.Items.Add("one"); list1.Add("two"); list1.Items.Add("%d" + 3);
	Console.WriteLine(list1.Items.Count + list1.Items[2] + list1.Count); // 3%d33
	switch1.Checked = !switch1.Checked; slider1.Value = 40; slider1.Value -= 5; label1.FontSize = 7; label1.Visible = false; label1.Visible = true;
	Console.WriteLine(switch1.Checked + " " + slider1.Value + " " + slider1.Maximum); // True 35 100
	button1.Tag = songs[0]; Song back = (Song)button1.Tag;
	Console.WriteLine(back.Title + (back == songs[0]) + (button1.Tag != null)); // FirstTrueTrue
	List<List<int>> deep = new List<List<int>>(); deep.Add(new List<int> { 1, 2 }); deep[0].Add(7); deep[0].RemoveAt(0); deep[0].Remove(2);
	Console.WriteLine(deep[0][0] + deep[0].Count + Most + " " + orcinus.Mood); // 11 calm
	slider1.Changed += (s, e) => { Console.WriteLine("slid"); };
	Mood before = orcinus.Mood; orcinus.Mood = Mood.Happy; orcinus.setmood(before);
	SaveValue("key", "v" + 1); Console.WriteLine(SavedValue("key", "-") + SavedValue("no", "-")); // v1-
}

void Array(int[] a) { for (int i = 0; i < a.Length; i++) for (int j = i + 1; j < a.Length; j++) if (a[j] < a[i]) { int t = a[i]; a[i] = a[j]; a[j] = t; } }

void orcinus_click(control *sender)
{
	orcinus.setmood("smug");
	orcinus.say("I like fish, " + orcinus.mood.ToString());
	Mood a = new Orcinus.Mood();
	Console.WriteLine("mood " + orcinus.Mood + ", a is " + a);
}

void orcinus_changed(object sender, EventArgs e) { Console.WriteLine("said " + orcinus.Says); }

void button1_click(Control sender)
{
	form2.label1.Text = "from C#";
	form2.Show();
	Console.WriteLine("form2 shown");
}
