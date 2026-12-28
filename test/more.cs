interface IShape { double Area { get; } string Name(); }
abstract class Shape : IShape
{
	public abstract double Area { get; }
	public virtual string Name() => "shape";
	public override string ToString() => $"{Name()} {Area:F1}";
}
class Circle : Shape
{
	double r;
	public Circle(double r) { this.r = r; }
	public override double Area => Math.PI * r * r;
	public override string Name() => "round " + base.Name();
}
class Box : Shape { public double W = 2, H = 3; public override double Area => W * H; }
class Point : IShape, IComparable<Point>
{
	public int X { get; set; }
	public int Y { get; set; }
	public double Area { get; set; }
	public Point(int x, int y = 0) { X = x; Y = y; }
	public Point(string s) : this(int.Parse(s.Split(",")[0]), int.Parse(s.Split(",")[1])) { }
	public string Name() => "point";
	public int CompareTo(Point o) => X - o.X;
}
interface IComparable<T> { int CompareTo(T other); }
class Node<T>
{
	public T Value; public Node<T> Next;
	public Node(T v, Node<T> next = null) { Value = v; Next = next; }
	public int Length() { int n = 0; for (var i = this; i != null; i = i.Next) n++; return n; }
}
class NotEnough : Exception { public int Missing; public NotEnough(int m) : base($"{m} are missing") { Missing = m; } }
class Counter
{
	public event Action<int> Changed;
	int n;
	public int N { get => n; set { n = value; Changed?.Invoke(n); } }
	public void Up() { N++; N += 10; }
}
enum Size { Small, Big = 5 }
delegate string Speak(string what, int times);
static class Extra
{
	public static string Twice(this string s) => s + s;
	public static T Middle<T>(this List<T> l) => l[l.Count / 2];
	public static int Total(params int[] all) => all.Sum();
	public static void Split(int n, out int tens, out int ones) { tens = n / 10; ones = n % 10; }
	public static void Swap<T>(ref T a, ref T b) { T c = a; a = b; b = c; }
}
int fired = 0;
int Depth(int n) { if (n == 0) throw new NotEnough(3); try { return Depth(n - 1); } finally { fired++; } }
string Kind(object o) => o switch { null => "nothing", int n when n > 5 => "big int", int => "int", string s => "text " + s.Length, Circle c => "circle", IShape => "some shape", _ => "else" };
int Early() { try { return 1; } finally { fired = 100; } }

void form1_load(Form form)
{
	var shapes = new List<Shape> { new Circle(1), new Box { W = 4 } };
	Console.WriteLine(string.Join(", ", shapes)); // round shape 3.1, shape 12.0
	Console.WriteLine($"{shapes.Sum(s => s.Area):F2}"); // 15.14
	IShape i = new Point("3,4") { Area = 9 };
	Console.WriteLine($"{i.Name()} {i.Area} {(i as Point).Y} {i is Shape} {i is Point p && p.X == 3}"); // point 9 4 False True
	var chain = new Node<string>("a", new Node<string>("b"));
	Console.WriteLine(chain.Length() + chain.Next.Value); // 2b
	try { Depth(4); } catch (NotEnough e) { Console.WriteLine($"{e.Message}, {e.Missing}, {fired}"); } // 3 are missing, 3, 4
	Console.WriteLine($"{Early()} {fired}"); // 1 100
	try { List<int> none = null; none.Add(1); } catch (NullReferenceException e) { Console.WriteLine(e.Message); } // this is null, there is nothing in it
	try { var a = new int[3]; a[3] = 1; } catch (IndexOutOfRangeException e) { Console.WriteLine(e.Message); } // row 3 does not exist, there are 3 (counted from 0)
	try { int.Parse("x"); } catch (FormatException e) { Console.WriteLine(e.Message); } // "x" is not a whole number
	try { object o = "s"; var c = (Circle)o; } catch (InvalidCastException e) { Console.WriteLine(e.Message); } // this is a string, not a Circle
	try { try { throw new Exception("in"); } catch (Exception e) { throw new ArgumentException("out of " + e.Message); } finally { fired = 55; } } catch (Exception e) { Console.WriteLine(e.Message + fired); } // out of in55
	string went = ""; for (int k = 0; k < 5; k++) { try { if (k == 1) continue; if (k == 3) break; went += "k" + k; } finally { fired = k; } }
	Console.WriteLine(went + " " + fired); // k0k2 3
	Console.WriteLine($"{Kind(null)}, {Kind(3)}, {Kind(9)}, {Kind("abc")}, {Kind(new Circle(1))}, {Kind(new Box())}, {Kind(2.5)}"); // nothing, int, big int, text 3, circle, some shape, else
	var c2 = new Counter(); int sum = 0, calls = 0;
	Action<int> add = n => sum += n;
	c2.Changed += add; c2.Changed += n => calls++; c2.Up(); c2.Changed -= add; c2.Up();
	Console.WriteLine($"{sum} {calls} {c2.N}"); // 12 4 22
	Speak say = (what, times) => { string o = ""; for (int k = 0; k < times; k++) o += what; return o; };
	Console.WriteLine(say("ha", 3).Twice()); // hahahahahaha
	int? maybe = null; Console.WriteLine($"[{maybe}] {maybe ?? 4} {maybe.HasValue} {maybe == null}"); // [] 4 False True
	maybe = 7; Console.WriteLine($"{maybe} {maybe + 1} {maybe.Value * 2} {maybe > 5}"); // 7 8 14 True
	string nul = null; Point np = null; Console.WriteLine($"{nul?.Length ?? -1} {np?.X} {np?.Name() ?? "no point"}"); // -1  no point
	Extra.Split(42, out int t, out var u); Extra.Swap(ref t, ref u); Console.WriteLine($"{t} {u} {Extra.Total(1, 2, 3)} {Extra.Total()}"); // 2 4 6 0
	var grid = new int[3, 4]; grid[1, 2] = 5; grid[2, 3] += 6; int all = 0; foreach (var g in grid) all += g; Console.WriteLine($"{all} {grid.GetLength(0)}x{grid.GetLength(1)} {grid.Length}"); // 11 3x4 12
	try { grid[3, 0] = 1; } catch (Exception e) { Console.WriteLine(e.Message); } // [3, 0] does not exist, it is 3 by 4 (counted from 0)
	var words = new[] { "pear", "fig", "apple", "kiwi", "plum" };
	Console.WriteLine(string.Join(" ", words.OrderBy(w => w.Length).ThenByDescending(w => w))); // fig plum pear kiwi apple
	string groups = ""; foreach (var g in words.GroupBy(w => w.Length)) groups += $"{g.Key}: {string.Join("+", g)} {g.Count()}; "; Console.WriteLine(groups + "."); // 4: pear+kiwi+plum 3; 3: fig 1; 5: apple 1; .
	Console.WriteLine($"{words.Max(w => w.Length)} {words.First(w => w[0] == 'k')} {words.FirstOrDefault(w => w == "x") ?? "none"} {words.Any(w => w.Contains("w"))} {words.MinBy(w => w.Length)}"); // 5 kiwi none True fig
	var ages = new Dictionary<string, int> { ["Ann"] = 30, ["Bob"] = 25 };
	string young = ""; foreach (var kv in ages.OrderBy(x => x.Value)) young += $"{kv.Key}={kv.Value} "; Console.WriteLine(young + "."); // Bob=25 Ann=30 .
	Console.WriteLine(ages.Where(x => x.Value > 26).Select(x => x.Key).First()); // Ann
	Console.WriteLine(string.Join(",", Enumerable(5).Select((x, n) => x * n).Skip(1).Take(3))); // 1,4,9
	var pts = new List<Point> { new Point(3), new Point(1), new Point(2) }; pts.Sort(); Console.WriteLine(string.Join("", pts.Select(x => x.X)) + pts.Max().X); // 1233
	pts.Sort((a, b) => b.X - a.X); pts.RemoveAll(x => x.X == 2); Console.WriteLine(pts.Count + "" + pts[0].X); // 23
	var fs = new List<Func<int>>(); for (int k = 0; k < 3; k++) { int m = k; fs.Add(() => m * 10); } Console.WriteLine(string.Join(" ", fs.Select(f => f()))); // 0 10 20
	var st = new Stack<int>(); st.Push(1); st.Push(2); Console.WriteLine($"{st.Pop()} {st.Count} {st.Peek()}"); // 2 1 1
	var hs = new HashSet<string> { "a", "b", "a" }; Console.WriteLine($"{hs.Count} {hs.Contains("b")}"); // 2 True
	try { new Queue<int>().Dequeue(); } catch (InvalidOperationException e) { Console.WriteLine(e.Message); } // the queue is empty
	int Fib(int n) => n < 2 ? n : Fib(n - 1) + Fib(n - 2); Console.WriteLine(Fib(15)); // 610
	Console.WriteLine($"{add_up(new int[] { 1, 2, 3 }, 3)} {greet("Studio")}"); // 6 hello Studio from C
	var raw = new byte[4]; fill(raw, 4); byte b1 = raw[3]; int got = 0; later(n => got = n, 21); Console.WriteLine($"{b1} {raw[1] + 200} {got}"); // 44 300 42
	var when = new DateTime(2026, 12, 28); var d = when.AddDays(3) - when; Console.WriteLine($"{d.TotalHours} {when.AddDays(4):dd.MM.yyyy} {when.DayOfWeek}"); // 72 01.01.2027 Monday
	Size z = Size.Big; string how = z switch { Size.Small => "s", Size.Big => "b", _ => "?" }; Console.WriteLine(how + z + new string('-', 3)); // bBig---
	Console.WriteLine(string.Format("{0} is {1:F2}", "pi", Math.PI) + nameof(form1_load)); // pi is 3.14form1_load
	object bag = 5; bag = shapes; Console.WriteLine($"{bag is List<Shape>} {bag is int} {((List<Shape>)bag).Count}"); // True False 2
	button1.Tag = new Point(8); if (button1.Tag is Point q) Console.WriteLine(q.X); // 8
	button1.Click += (s, e) => Console.WriteLine("second"); button1.Click += Third; label1.Text = "x"; Console.WriteLine(label1.Text?.Length); // 1
	Console.WriteLine($"{Named(b: 2, a: 1)} {default(int)} {10 % 4} {(maybe is > 3 and < 9)}"); // 1-2-0 0 2 True
}
string Named(int a, int b, int c = 0) => $"{a}-{b}-{c}";
List<int> Enumerable(int n) { var o = new List<int>(); for (int i = 0; i < n; i++) o.Add(i); return o; }
void Third(object sender, EventArgs e) { Console.WriteLine("third " + (sender as Button).Name); }
async void button1_click(Control sender)
{
	Console.WriteLine("start");
	try { await Fail(); } catch (Exception e) { Console.WriteLine("caught " + e.Message); }
	var a = Slow(1, 120); var b = Slow(2, 60);
	var both = await Task.WhenAll(a, b);
	Console.WriteLine(string.Join("+", both));
	string text = await RunCommand("echo hi there");
	Console.WriteLine(text.Trim());
	try { await RunCommand("exit 3"); } catch (Exception e) { Console.WriteLine("command failed"); }
	Func<int, Task<int>> sq = async x => { await Task.Delay(10); return x * x; };
	int s = 0; for (int i = 0; i < 4; i++) s += await sq(i);
	Console.WriteLine(s);
	var junk = new List<string>(); for (int i = 0; i < 30000; i++) junk.Add("row " + i);
	await Task.Delay(30);
	Console.WriteLine(junk[29999] + " done");
}
async Task Fail() { await Task.Delay(20); throw new InvalidOperationException("late"); }
async Task<int> Slow(int n, int ms) { await Task.Delay(ms); Console.WriteLine("slow " + n); return n; }
