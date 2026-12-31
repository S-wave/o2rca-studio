class Tree<T> : IEnumerable<T>
{
	public T Value; public Tree<T> Left, Right;
	public Tree(T v, Tree<T> l = null, Tree<T> r = null) { Value = v; Left = l; Right = r; }
	public IEnumerator<T> GetEnumerator()
	{
		if (Left != null) foreach (var x in Left) yield return x;
		yield return Value;
		if (Right != null) foreach (var x in Right) yield return x;
	}
	IEnumerator IEnumerable.GetEnumerator() => GetEnumerator();
}
class Song { public string Name; public string By; public int Year; public Song(string n, string b, int y) { Name = n; By = b; Year = y; } }
class Band { public string Name; public string From; }
struct Dot { public int X, Y; }
class Bag { List<int> l = new List<int> { 3, 1, 2 }; public IEnumerable<int> Big { get { foreach (var x in l) if (x > 1) yield return x; } } public IEnumerable<int> this[int by] { get { foreach (var x in l) yield return x * by; } } }
class Counter { int n; public int Current => n; public bool MoveNext() => ++n <= 3; }
class Odd { public Counter GetEnumerator() => new Counter(); }
IEnumerable<int> Count(int to) { Console.WriteLine("start"); while (to > 0) yield return to--; Console.WriteLine("end"); }
IEnumerable<int> Fibonacci() { int a = 0, b = 1; while (true) { yield return a; (a, b) = (b, a + b); } }
IEnumerable<string> Careful(string n) { try { yield return n + "1"; yield return n + "2"; yield break; } finally { Console.WriteLine("closed " + n); } }
IEnumerable<int> Bad() { yield return 1; throw new InvalidOperationException("no two"); }
async IAsyncEnumerable<int> Slow(int n) { for (int i = 0; i < n; i++) { await Task.Delay(2); yield return i * i; } }
IEnumerable<Dot> Dots() { for (int i = 0; i < 3; i++) yield return new Dot { X = i, Y = i * i }; }
int calls; bool Seen(int x) { calls++; return x > 1; }
readonly object door = new object();
int Locked(int x) { lock (door) { if (x > 3) return x; lock (door) x++; } return -x; }
int Find(int[,] g, int what) { int r = 0, c = 0; for (r = 0; r < 2; r++) for (c = 0; c < 3; c++) if (g[r, c] == what) goto found; return -1; found: return r * 10 + c; }
string Say(int n) { string s = ""; switch (n) { case 1: s += "one "; goto case 3; case 2: s += "two "; goto default; case 3: s += "three "; break; default: s += "many "; break; } return s; }
string Word(string w) { string s = ""; switch (w) { case "a": s += "A"; goto case "b"; case "b": s += "B"; break; } return s; }
async void form1_load(object sender, EventArgs e)
{
	foreach (var x in Count(2)) Console.WriteLine("got " + x); // start
	// got 2
	// got 1
	// end
	var once = Count(1); Console.WriteLine("nothing yet"); // nothing yet
	Console.WriteLine($"{once.Sum()} {once.Sum()}"); // start
	// end
	// start
	// end
	// 1 1
	Console.WriteLine(string.Join(" ", Fibonacci().Where(x => x % 2 == 0).Take(6))); // 0 2 8 34 144 610
	foreach (var x in Careful("a")) { Console.WriteLine(x); break; } // a1
	// closed a
	foreach (var x in Careful("b")) Console.WriteLine(x); // b1
	// b2
	// closed b
	try { foreach (var x in Bad()) Console.WriteLine(x); } catch (InvalidOperationException x1) { Console.WriteLine(x1.Message); } // 1
	// no two
	try { foreach (var x in Careful("c")) throw new Exception("mine"); } catch (Exception x2) { Console.WriteLine(x2.Message); } // closed c
	// mine
	var l = new List<int> { 1, 2, 3 }; var big = l.Where(Seen); l.Add(4); Console.WriteLine($"{calls} {big.Count()} {calls} {big.First()} {calls}"); // 0 3 4 2 6
	List<int> old = l.Where(x => x > 2); int[] arr = l.Select(x => x * 2).ToArray(); Console.WriteLine($"{old.Count} {arr.Length} {arr[3]}"); // 2 4 8
	try { foreach (var x in l.Where(y => y > 0)) l.Add(9); } catch (InvalidOperationException x3) { Console.WriteLine(x3.Message); } // the List was changed while somebody goes through it. Go through a copy: .ToList()
	var t = new Tree<int>(5, new Tree<int>(2, new Tree<int>(1)), new Tree<int>(9)); Console.WriteLine($"{string.Join(",", t)} {t.Max()} {t.Skip(1).First()} {t.ToList().Count}"); // 1,2,5,9 9 2 4
	var bag = new Bag(); Console.WriteLine(string.Join(" ", bag.Big) + " " + string.Join(" ", bag[10])); // 3 2 30 10 20
	foreach (int n in new Odd()) Console.Write(n + ";");
	Console.WriteLine(); // 1;2;3;
	using (var it = l.GetEnumerator()) { it.MoveNext(); it.MoveNext(); Console.WriteLine(it.Current); } // 2
	var two = Dots().Select(d => d.X + d.Y).ToList(); foreach (var d in Dots()) Console.Write($"{d.X}{d.Y} ");
	Console.WriteLine(two[2]); // 00 11 24 6
	int sum = 0; await foreach (var x in Slow(4)) sum += x; Console.WriteLine(sum); // 14
	await foreach (var x in Slow(100)) { if (x > 5) break; } Console.WriteLine("left"); // left
	// ---- from ... select
	var songs = new List<Song> { new Song("Blue", "Orca", 2001), new Song("Red", "Seal", 1999), new Song("Ice", "Orca", 1987), new Song("Fog", "Nobody", 2010) };
	var bands = new[] { new Band { Name = "Orca", From = "sea" }, new Band { Name = "Seal", From = "beach" } };
	var q = from s in songs where s.Year > 1990 orderby s.Name descending select s.Name.ToUpper(); Console.WriteLine(string.Join(" ", q)); // RED FOG BLUE
	var q2 = from s in songs join b in bands on s.By equals b.Name orderby b.From, s.Year descending select new { s.Name, b.From }; foreach (var x in q2) Console.Write($"{x.Name}/{x.From} ");
	Console.WriteLine("."); // Red/beach Blue/sea Ice/sea .
	var q3 = from s in songs group s by s.By into g where g.Count() > 1 select g.Key + g.Count(); Console.WriteLine(string.Join(",", q3)); // Orca2
	var q4 = from a in new[] { 1, 2, 3 } from b in Enumerable.Range(a, 2) let c = a * b where c % 2 == 0 select (a, b, c); foreach (var (a, b, c) in q4) Console.Write($"{a}*{b}={c} ");
	Console.WriteLine("."); // 1*2=2 2*2=4 2*3=6 3*4=12 .
	var q5 = from b in bands join s in songs on b.Name equals s.By into its select b.Name + its.Count(); Console.WriteLine(string.Join(",", q5)); // Orca2,Seal1
	int from = 3, select = 4; from = select; Console.WriteLine(from + select); // 8
	var g1 = from s in songs group s.Name by s.Year / 1000; foreach (var g in g1) Console.Write(g.Key + ":" + string.Join("+", g) + " ");
	Console.WriteLine("."); // 2:Blue+Fog 1:Red+Ice .
	object mixed = 5; var kinds = from x in new List<object> { "a", mixed, "b" } where x is string select (string)x; Console.WriteLine(string.Join("", kinds)); // ab
	Console.WriteLine((from x in l where x > 1 select x * x).Sum()); // 110
	// ---- more of LINQ
	Console.WriteLine(string.Join(" ", songs.OrderBy(s => s.By).ThenByDescending(s => s.Year).Select(s => s.Name))); // Fog Blue Ice Red
	foreach (var (a, b) in new[] { 1, 2, 3 }.Zip(new[] { "x", "y" })) Console.Write(a + b);
	Console.WriteLine(" " + string.Join("|", Enumerable.Range(1, 5).Chunk(2).Select(c => c.Sum()))); // 1x2y 3|7|5
	Console.WriteLine($"{new[] { 3, 1, 3, 2 }.Distinct().Order().Aggregate((a, b) => a * 10 + b)} {new[] { 1, 2 }.SequenceEqual(new List<int> { 1, 2 })} {string.Join(",", new[] { 1, 2, 3 }.Except(new[] { 2 }))} {string.Join(",", new[] { 1, 2, 2 }.Intersect(new[] { 2 }).Concat(Enumerable.Repeat(7, 2)))}"); // 123 True 1,3 2,7,7
	Console.WriteLine(string.Join(",", bands.SelectMany(b => songs.Where(s => s.By == b.Name).Select(s => s.Name)))); // Blue,Ice,Red
	// ---- lock, goto
	Console.WriteLine($"{Locked(5)} {Locked(1)} {Locked(7)}"); // 5 -2 7
	try { lock (door) throw new Exception("out"); } catch (Exception x4) { Console.WriteLine(x4.Message); } // out
	Console.WriteLine(Find(new int[,] { { 1, 2, 3 }, { 4, 5, 6 } }, 5) + " " + Find(new int[,] { { 1, 2, 3 }, { 4, 5, 6 } }, 8)); // 11 -1
	Console.WriteLine(Say(1) + Say(2) + Say(3) + Word("a") + Word("b")); // one three two many three ABB
	int k = 0; again: k++; if (k < 5) goto again; Console.WriteLine(k); // 5
	foreach (var x in Careful("d")) { goto away; } away: Console.WriteLine("away"); // closed d
	// away
	int many = 0; for (int i = 0; i < 3000; i++) { foreach (var x in Enumerable.Range(0, 10).Where(y => y % 2 == 0).Select(y => y.ToString())) many += x.Length; await Task.Yield(); } Console.WriteLine(many); // 15000
}
