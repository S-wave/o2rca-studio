struct V2 { public float X, Y; public V2(float x, float y) { X = x; Y = y; } public static V2 operator +(V2 a, V2 b) => new V2(a.X + b.X, a.Y + b.Y); public static V2 operator *(V2 a, float k) => new V2(a.X * k, a.Y * k); public static readonly V2 Zero = new V2(0, 0); public float Len => MathF.Sqrt(X * X + Y * Y); }
struct Ball { public V2 At, Speed; public int Color; }
class Item { public string Name; public decimal Price; public List<string> Tags = new List<string>(); }
Ball[] balls = new Ball[50];
Dictionary<string, (int count, V2 at)> spots = new Dictionary<string, (int, V2)>();
event Action<V2> Moved;
static IEnumerable<T> Every<T>(IEnumerable<T> l, int n) { int i = 0; foreach (var x in l) if (i++ % n == 0) yield return x; }
static (T, T) Swap<T>(T a, T b) => (b, a);
async Task<(bool ok, string text)> Try(Func<Task<string>> f) { try { return (true, await f()); } catch (Exception e) { return (false, e.Message); } }
async void form1_load(object sender, EventArgs e)
{
	for (int i = 0; i < balls.Length; i++) { balls[i].At = new V2(i, 0); balls[i].Speed.X = 1; }
	for (int k = 0; k < 100; k++) for (int i = 0; i < balls.Length; i++) balls[i].At += balls[i].Speed * .5f;
	Console.WriteLine($"{balls[3].At.X} {balls.Sum(b => b.At.Len):F1} {balls.Max(b => b.At.X)}"); // 53 3725.0 99
	spots["a"] = (1, V2.Zero); spots["b"] = (2, new V2(3, 4)); var s = spots["b"]; s.count++; spots["b"] = s; Console.WriteLine($"{spots["b"].count} {spots["b"].at.Len} {spots.Values.Sum(v => v.count)}"); // 3 5 4
	if (spots.TryGetValue("b", out var got) && got is (3, _)) Console.WriteLine("three"); // three
	float all = 0; Moved += v => all += v.X; Moved?.Invoke(new V2(2, 0)); Moved(new V2(3, 0)); Console.WriteLine(all); // 5
	Console.WriteLine(string.Join(",", Every(Enumerable.Range(0, 10), 3)) + " " + Swap("a", "b") + " " + Swap(1, 2).Item1); // 0,3,6,9 (b, a) 2
	var (ok, text) = await Try(async () => { await Task.Delay(1); return "fine"; }); var bad = await Try(async () => { await Task.Delay(1); throw new Exception("no"); }); Console.WriteLine($"{ok} {text} {bad.ok} {bad.text}"); // True fine False no
	var items = new List<Item> { new Item { Name = "Pen", Price = 1.5m, Tags = { "a", "b" } }, new Item { Name = "Ink", Price = 12m } };
	var shop = from i in items let full = i.Price * 1.2m orderby full descending select new { i.Name, Full = full }; foreach (var x in shop) Console.Write($"{x.Name} {x.Full:F2}; ");
	Console.WriteLine(items[0].Tags.Count); // Ink 14.40; Pen 1.80; 2
	Dictionary<int, List<Item>> by = items.GroupBy(i => i.Name.Length).ToDictionary(g => g.Key, g => g.ToList()); Console.WriteLine(by[3].Count); // 2
	List<(int, string)> pairs = items.Select((x, i) => (i, x.Name)).ToList(); foreach ((int i, string n) in pairs) Console.Write(i + n + " ");
	Console.WriteLine(pairs.Any(p => p.Item2 == "Ink")); // 0Pen 1Ink True
	int[] nums = { 5, 3, 8 }; Array.Sort(nums); (nums[0], nums[2]) = (nums[2], nums[0]); Console.WriteLine(string.Join(" ", nums)); // 8 5 3
	uint rgb = 0xFF8040; byte r = (byte)(rgb >> 16), g2 = (byte)(rgb >> 8 & 0xFF); Console.WriteLine($"{r} {g2} {(r + g2) / 2} {(char)('a' + 2)} {(int)'a'}"); // 255 128 191 c 97
	object[] mixed = { 1, "two", 3.5, new V2(1, 1), null, 'c', 7UL }; Console.WriteLine(string.Join(" ", mixed.Select(o => o switch { int n => "int" + n, string t => t, double d => $"{d}", V2 v => "v" + v.X, null => "null", _ => "?" }))); // int1 two 3.5 v1 null ? ?
	var words = "the orca and the seal and the sea".Split(' '); var top = words.GroupBy(w => w).Select(w => (Word: w.Key, Many: w.Count())).OrderByDescending(w => w.Many).ThenBy(w => w.Word).Take(2); foreach (var w in top) Console.Write($"{w.Word}={w.Many} ");
	Console.WriteLine("."); // the=3 and=2 .
	int? maybe = nums.FirstOrDefault(x => x > 100) is int big && big > 0 ? big : null; Console.WriteLine(maybe ?? -1); // -1
}
