struct Point : IArea
{
	public int X, Y;
	public string Name { get; set; }
	public Point(int x, int y) { X = x; Y = y; }
	public double Length => Math.Sqrt(X * X + Y * Y);
	public void Move(int by) { X += by; Y += by; }
	public static Point operator +(Point a, Point b) => new Point(a.X + b.X, a.Y + b.Y);
	public static Point operator -(Point a) => new Point(-a.X, -a.Y);
	public static Point operator *(Point a, int k) => new Point(a.X * k, a.Y * k);
	public static bool operator ==(Point a, Point b) => a.X == b.X && a.Y == b.Y;
	public static bool operator !=(Point a, Point b) => !(a == b);
	public static explicit operator double(Point p) => p.Length;
	public static implicit operator Point((int x, int y) t) => new Point(t.x, t.y);
	public double Area() => X * Y;
	public void Deconstruct(out int x, out int y) { x = X; y = Y; }
	public override string ToString() => $"<{X},{Y}>";
}
interface IArea { double Area(); }
struct Line { public Point A, B; public string Name; public List<Point> More; }
struct Bare { public int N; public string S; }
class Money
{
	public int Cents;
	public Money(int c) { Cents = c; }
	public static implicit operator Money(int c) => new Money(c);
	public static Money operator +(Money a, Money b) => new Money(a.Cents + b.Cents);
	public static Money operator ++(Money a) => new Money(a.Cents + 100);
	public static bool operator <(Money a, Money b) => a.Cents < b.Cents;
	public static bool operator >(Money a, Money b) => a.Cents > b.Cents;
	public override string ToString() => $"${Cents / 100.0:F2}";
}
class Shelf
{
	string[] all = new string[5];
	Dictionary<string, int> by = new Dictionary<string, int>();
	public string this[int i] { get { return all[i] ?? "-"; } set { all[i] = value + "!"; } }
	public int this[string k] { get => by.ContainsKey(k) ? by[k] : -1; set => by[k] = value; }
}
class Holder { public Point Where; public Point Prop { get; set; } }
Point kept = new Point(7, 8);
(string name, int age) who = ("Ada", 36);
Dictionary<(int, int), string> cells = new Dictionary<(int, int), string>();
(int least, int most) Ends(List<int> l) { int a = l[0], b = l[0]; foreach (var x in l) { if (x < a) a = x; if (x > b) b = x; } return (a, b); }
void Change(Point p) { p.X = 100; }
void Really(ref Point p) { p.X = 100; }
async Task<Line> Later() { await Task.Delay(5); return new Line { A = new Point(1, 2), B = (3, 4), Name = "late" }; }
async void form1_load(object sender, EventArgs e)
{
	Point a = new Point(1, 2), b = a;
	b.X = 50; b.Move(1);
	Console.WriteLine($"{a} {b}"); // <1,2> <51,3>
	Change(a); Console.WriteLine(a); // <1,2>
	Really(ref a); Console.WriteLine(a); // <100,2>
	var l = new List<Point> { a, b }; var c = l[0]; c.X = 5; Console.WriteLine(l[0] + " " + c); // <100,2> <5,2>
	Console.WriteLine((a + b) * 2 + (1, 1)); // <303,11>
	Console.WriteLine($"{-a} {a == b} {a != b} {(double)new Point(3, 4)} {default(Point)}"); // <-100,-2> False True 5 <0,0>
	Holder h = new Holder(); h.Where.X = 3; h.Where.Move(2); h.Prop = new Point(1, 1); h.Prop.Move(5); Console.WriteLine($"{h.Where} {h.Prop} {kept}"); // <5,2> <1,1> <7,8>
	Line line = await Later(); var copy = line; copy.A.X = 9; Console.WriteLine($"{line.A} {copy.A} {line.B} {line.Name} {line.More == null}"); // <1,2> <9,2> <3,4> late True
	object o = a; a.X = 1; Console.WriteLine($"{o} {((Point)o).X} {o is Point} {o is Line}"); // <100,2> 100 True False
	IArea s = new Point(4, 5); Console.WriteLine($"{s.Area()} {s} {(s is Point q ? q.X : 0)}"); // 20 <4,5> 4
	Point? none = null; Point? some = a; Console.WriteLine($"{none.HasValue} {some.Value.X} {some?.Length > 2} {none?.X == null}"); // False 1 True True
	var bare = new Bare { N = 1, S = "x" }; Console.WriteLine($"{bare.Equals(new Bare { N = 1, S = "x" })} {bare.Equals(default(Bare))} {l.Contains(new Point(100, 2))} {l.IndexOf(b)}"); // True False True 1
	var (x, y) = a; Console.WriteLine(x + y); // 3
	(x, y) = (y, x); Console.WriteLine($"{x} {y}"); // 2 1
	var ends = Ends(new List<int> { 4, 1, 9 }); Console.WriteLine($"{ends.least} {ends.most} {ends.Item1} {ends}"); // 1 9 1 (1, 9)
	who.age++; Console.WriteLine($"{who.name} {who.age} {who == ("Ada", 37)} {who != ("Ada", 37)}"); // Ada 37 True False
	(int n, string t) = (5, "five"); (_, string t2) = (1, "two"); Console.WriteLine(n + t + t2); // 5fivetwo
	cells[(1, 2)] = "one two"; cells[(3, 4)] = "three"; cells.Add((5, 6), "x"); cells.Remove((5, 6));
	Console.WriteLine($"{cells[(1, 2)]} {cells.ContainsKey((3, 4))} {cells.ContainsKey((4, 3))} {cells.Count}"); // one two True False 2
	foreach (var ((r, k), v) in cells) Console.Write($"{r}-{k}={v} ");
	Console.WriteLine("."); // 1-2=one two 3-4=three .
	var pairs = new List<(string word, int many)> { ("b", 2), ("a", 2), ("c", 1) };
	foreach (var (word, many) in pairs.OrderBy(p => (p.many, p.word))) Console.Write(word + many + " ");
	Console.WriteLine(""); // c1 a2 b2
	var age = new Dictionary<string, int> { ["z"] = 1 }; foreach (var (key, val) in age) Console.WriteLine(key + val); // z1
	Console.WriteLine((1, 2) switch { (0, _) => "none", (1, > 1) => "yes", _ => "no" }); // yes
	Money m = 250; m += 50; m++; Console.WriteLine($"{m} {m > 100} {m < 100}"); // $4.00 True False
	var shelf = new Shelf(); shelf[1] = "hi"; shelf["k"] = 4; shelf["k"] += 2; Console.WriteLine($"{shelf[1]} {shelf[2]} {shelf["k"]} {shelf["z"]}"); // hi! - 6 -1
	var sb = new StringBuilder("héllo"); sb[0] = 'J'; sb[4] = '🐳'; Console.WriteLine($"{sb} {sb[1]} {sb.Length}"); // Jéll🐳 é 5
	var an = new { Name = "Orca", a.X, Deep = new { N = 5 } }; Console.WriteLine($"{an.Name} {an.X} {an.Deep.N} {an}"); // Orca 1 5 { Name = Orca, X = 1, Deep = { N = 5 } }
	var people = new[] { new { N = "a", A = 1 }, new { N = "b", A = 2 } }; Console.WriteLine(people.Where(p => p.A > 1).First().N + people[0].Equals(new { N = "a", A = 1 })); // bTrue
	Dictionary<Point, int> seen = new Dictionary<Point, int>(); seen[a] = 1; seen[new Point(1, 2)] = 2; Console.WriteLine($"{seen.Count} {seen[a]}"); // 1 2
	foreach (var g in pairs.GroupBy(p => new { p.many })) Console.Write($"{g.Key.many}:{g.Count()} ");
	Console.WriteLine(); // 2:2 1:1
	Func<Point, Point> twice = p => p * 2; Func<double> len = new Point(6, 8).Area; Console.WriteLine($"{twice(a)} {len()}"); // <2,4> 48
	// ---- kinds of numbers
	uint u = 4000000000; u += 500000000; Console.WriteLine(u); // 205032704
	byte by = 250; by += 10; sbyte sb1 = -128; sb1--; ushort us = 65535; us++; short sh = (short)40000; Console.WriteLine($"{by} {sb1} {us} {sh}"); // 4 127 0 -25536
	ulong big = ulong.MaxValue; Console.WriteLine($"{big} {big / 3} {long.MinValue} {uint.MaxValue} {big:X} {(byte)255:x2} {(short)-1:X}"); // 18446744073709551615 6148914691236517205 -9223372036854775808 4294967295 FFFFFFFFFFFFFFFF ff FFFF
	uint hash = 2166136261; foreach (char ch in "orca") { hash ^= ch; hash *= 16777619; } Console.WriteLine($"{hash} {hash >> 28} {hash % 1000}"); // 3542840972 13 972
	int neg = -1; Console.WriteLine($"{neg < u} {u - 300000000} {neg + u} {-u}"); // True 4200000000 205032703 -205032704
	float f = 0.1f; float third = 1f / 3; Console.WriteLine($"{f} {third} {f + 0.2f} {f * 2.0} {(int)3.9f} {third:F2} {1e10f}"); // 0.1 0.33333334 0.3 0.20000000298023224 3 0.33 1E+10
	Console.WriteLine($"{0b1010_0001} {0xFFu} {5UL} {int.MinValue} {-2147483648} {uint.Parse("77")} {long.Parse("9007199254740993")} {byte.TryParse("256", out var bb)} {bb} {short.TryParse("-7", out short s7)} {s7}"); // 161 255 5 -2147483648 -2147483648 77 9007199254740993 False 0 True -7
	Console.WriteLine($"{Math.Max(f, 2f)} {Math.Abs(-3L)} {MathF.Sqrt(2f)} {Math.Min(u, 5)} {Convert.ToByte("12")} {Convert.ToInt32(2.6)}"); // 2 3 1.4142135 5 12 3
	try { byte.Parse("300"); } catch (FormatException x1) { Console.WriteLine(x1.Message); } // "300" does not go into byte
	var nums = new[] { 1, 2.5, 3 }; var shorts = new List<short> { 3, 1, 2 }; shorts.Sort(); Console.WriteLine($"{nums.Sum()} {string.Join(",", shorts)} {shorts.Contains(2)}"); // 6.5 1,2,3 True
	unchecked { int over = int.MaxValue; over++; Console.WriteLine(over); } // -2147483648
	Console.WriteLine($"{"ab".GetHashCode() == ("a" + "b").GetHashCode()} {HashCode.Combine(1, "x") == HashCode.Combine(1, "x")} {(1, "a").GetHashCode() == (1, "b").GetHashCode()}"); // True True False
}
