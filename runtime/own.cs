// What Studio's C# has written in C# itself. Only what an app uses goes into it.

enum DayOfWeek { Sunday, Monday, Tuesday, Wednesday, Thursday, Friday, Saturday }

class EventArgs { public static EventArgs Empty = new EventArgs(); }

// ---- what can be thrown. The runtime throws some of them too, see ERRORS in cs.py
class Exception
{
	public string Message { get; }
	public Exception InnerException { get; }
	public Exception(string message = "something went wrong", Exception inner = null) { Message = message; InnerException = inner; }
	public override string ToString() => Message;
}
class SystemException : Exception { public SystemException(string message = "something went wrong") : base(message) { } }
class ApplicationException : Exception { public ApplicationException(string message = "something went wrong") : base(message) { } }
class ArgumentException : SystemException { public ArgumentException(string message = "this value does not fit") : base(message) { } }
class ArgumentNullException : ArgumentException { public ArgumentNullException(string message = "this must not be null") : base(message) { } }
class ArgumentOutOfRangeException : ArgumentException { public ArgumentOutOfRangeException(string message = "this is out of range") : base(message) { } }
class IndexOutOfRangeException : ArgumentOutOfRangeException { public IndexOutOfRangeException(string message = "there is no such row") : base(message) { } }
class NullReferenceException : SystemException { public NullReferenceException(string message = "this is null") : base(message) { } }
class InvalidCastException : SystemException { public InvalidCastException(string message = "this is something else") : base(message) { } }
class InvalidOperationException : SystemException { public InvalidOperationException(string message = "this does not work now") : base(message) { } }
class NotImplementedException : SystemException { public NotImplementedException(string message = "this is not written yet") : base(message) { } }
class NotSupportedException : SystemException { public NotSupportedException(string message = "this is not possible") : base(message) { } }
class FormatException : SystemException { public FormatException(string message = "this is not written the way it has to be") : base(message) { } }
class KeyNotFoundException : SystemException { public KeyNotFoundException(string message = "there is no such key") : base(message) { } }
class ArithmeticException : SystemException { public ArithmeticException(string message = "this cannot be calculated") : base(message) { } }
class DivideByZeroException : ArithmeticException { public DivideByZeroException(string message = "divided by zero") : base(message) { } }

// ---- more than List and Dictionary
class Stack<T>
{
	public List<T> Items = new List<T>();
	public int Count => Items.Count;
	public void Push(T x) { Items.Add(x); }
	public T Peek() { if (Items.Count == 0) throw new InvalidOperationException("the stack is empty"); return Items[Items.Count - 1]; }
	public T Pop() { T x = Peek(); Items.RemoveAt(Items.Count - 1); return x; }
	public void Clear() { Items.Clear(); }
	public bool Contains(T x) => Items.Contains(x);
}
class Queue<T>
{
	public List<T> Items = new List<T>();
	public int Count => Items.Count;
	public void Enqueue(T x) { Items.Add(x); }
	public T Peek() { if (Items.Count == 0) throw new InvalidOperationException("the queue is empty"); return Items[0]; }
	public T Dequeue() { T x = Peek(); Items.RemoveAt(0); return x; }
	public void Clear() { Items.Clear(); }
	public bool Contains(T x) => Items.Contains(x);
}
class HashSet<T>
{
	public List<T> Items = new List<T>();
	public HashSet() { }
	public HashSet(IEnumerable<T> all) { foreach (var x in all) Add(x); }
	public int Count => Items.Count;
	public bool Add(T x) { if (Items.Contains(x)) return false; Items.Add(x); return true; }
	public bool Remove(T x) => Items.Remove(x);
	public bool Contains(T x) => Items.Contains(x);
	public void Clear() { Items.Clear(); }
	public void UnionWith(IEnumerable<T> all) { foreach (var x in all) Add(x); }
}
class Grouping<K, T>
{
	public K Key;
	public List<T> Items = new List<T>();
	public Grouping(K key) { Key = key; }
}

static class Tasks
{
	public static async Task<T[]> WhenAll<T>(params Task<T>[] all) { var o = new List<T>(); foreach (var t in all) o.Add(await t); return o.ToArray(); }
	public static async Task WhenAll(params Task[] all) { foreach (var t in all) await t; }
	public static async Task<T> FromResult<T>(T x) { return x; }
}

// ---- LINQ, and what a List does with a =>
static class Linq
{
	public static List<T> Where<T>(this IEnumerable<T> l, Func<T, bool> f) { var o = new List<T>(); foreach (var x in l) if (f(x)) o.Add(x); return o; }
	public static List<T> Where<T>(this IEnumerable<T> l, Func<T, int, bool> f) { var o = new List<T>(); int i = 0; foreach (var x in l) if (f(x, i++)) o.Add(x); return o; }
	public static List<R> Select<T, R>(this IEnumerable<T> l, Func<T, R> f) { var o = new List<R>(); foreach (var x in l) o.Add(f(x)); return o; }
	public static List<R> Select<T, R>(this IEnumerable<T> l, Func<T, int, R> f) { var o = new List<R>(); int i = 0; foreach (var x in l) o.Add(f(x, i++)); return o; }
	public static List<R> SelectMany<T, R>(this IEnumerable<T> l, Func<T, IEnumerable<R>> f) { var o = new List<R>(); foreach (var x in l) o.AddRange(f(x)); return o; }
	public static List<R> SelectMany<T, R>(this IEnumerable<T> l, Func<T, List<R>> f) { var o = new List<R>(); foreach (var x in l) o.AddRange(f(x)); return o; }
	public static bool Any<T>(this IEnumerable<T> l) { foreach (var x in l) return true; return false; }
	public static bool Any<T>(this IEnumerable<T> l, Func<T, bool> f) { foreach (var x in l) if (f(x)) return true; return false; }
	public static bool All<T>(this IEnumerable<T> l, Func<T, bool> f) { foreach (var x in l) if (!f(x)) return false; return true; }
	public static int Count<T>(this IEnumerable<T> l) { int n = 0; foreach (var x in l) n++; return n; }
	public static int Count<T>(this IEnumerable<T> l, Func<T, bool> f) { int n = 0; foreach (var x in l) if (f(x)) n++; return n; }
	public static T First<T>(this IEnumerable<T> l) { foreach (var x in l) return x; throw new InvalidOperationException("First: there is nothing in it"); }
	public static T First<T>(this IEnumerable<T> l, Func<T, bool> f) { foreach (var x in l) if (f(x)) return x; throw new InvalidOperationException("First: nothing fits"); }
	public static T Single<T>(this IEnumerable<T> l) { if (l.Count() != 1) throw new InvalidOperationException("Single: there is not exactly one"); return l.First(); }
	public static T Single<T>(this IEnumerable<T> l, Func<T, bool> f) => l.Where(f).Single();
	public static T FirstOrDefault<T>(this IEnumerable<T> l) { foreach (var x in l) return x; return default; }
	public static T FirstOrDefault<T>(this IEnumerable<T> l, Func<T, bool> f) { foreach (var x in l) if (f(x)) return x; return default; }
	public static T Last<T>(this IEnumerable<T> l) { T o = default; bool any = false; foreach (var x in l) { o = x; any = true; } if (!any) throw new InvalidOperationException("Last: there is nothing in it"); return o; }
	public static T Last<T>(this IEnumerable<T> l, Func<T, bool> f) => l.Where(f).Last();
	public static T LastOrDefault<T>(this IEnumerable<T> l) { T o = default; foreach (var x in l) o = x; return o; }
	public static T LastOrDefault<T>(this IEnumerable<T> l, Func<T, bool> f) { T o = default; foreach (var x in l) if (f(x)) o = x; return o; }
	public static T ElementAt<T>(this IEnumerable<T> l, int at) => l.ToList()[at];
	public static T Sum<T>(this IEnumerable<T> l) { T o = default; foreach (var x in l) o += x; return o; }
	public static R Sum<T, R>(this IEnumerable<T> l, Func<T, R> f) { R o = default; foreach (var x in l) o += f(x); return o; }
	public static double Average<T>(this IEnumerable<T> l) { double o = 0; int n = 0; foreach (var x in l) { o += x; n++; } if (n == 0) throw new InvalidOperationException("Average: there is nothing in it"); return o / n; }
	public static double Average<T, R>(this IEnumerable<T> l, Func<T, R> f) => l.Select(f).Average();
	public static T Max<T>(this IEnumerable<T> l) { T o = l.First(); foreach (var x in l) if (Comparer.Compare(x, o) > 0) o = x; return o; }
	public static R Max<T, R>(this IEnumerable<T> l, Func<T, R> f) => l.Select(f).Max();
	public static T Min<T>(this IEnumerable<T> l) { T o = l.First(); foreach (var x in l) if (Comparer.Compare(x, o) < 0) o = x; return o; }
	public static R Min<T, R>(this IEnumerable<T> l, Func<T, R> f) => l.Select(f).Min();
	public static T MaxBy<T, K>(this IEnumerable<T> l, Func<T, K> f) { T o = l.First(); K k = f(o); foreach (var x in l) { K a = f(x); if (Comparer.Compare(a, k) > 0) { o = x; k = a; } } return o; }
	public static T MinBy<T, K>(this IEnumerable<T> l, Func<T, K> f) { T o = l.First(); K k = f(o); foreach (var x in l) { K a = f(x); if (Comparer.Compare(a, k) < 0) { o = x; k = a; } } return o; }
	public static R Aggregate<T, R>(this IEnumerable<T> l, R start, Func<R, T, R> f) { R o = start; foreach (var x in l) o = f(o, x); return o; }
	public static List<T> Take<T>(this IEnumerable<T> l, int n) { var o = new List<T>(); foreach (var x in l) { if (o.Count >= n) break; o.Add(x); } return o; }
	public static List<T> Skip<T>(this IEnumerable<T> l, int n) { var o = new List<T>(); foreach (var x in l) if (n-- <= 0) o.Add(x); return o; }
	public static List<T> TakeWhile<T>(this IEnumerable<T> l, Func<T, bool> f) { var o = new List<T>(); foreach (var x in l) { if (!f(x)) break; o.Add(x); } return o; }
	public static List<T> SkipWhile<T>(this IEnumerable<T> l, Func<T, bool> f) { var o = new List<T>(); bool on = false; foreach (var x in l) { if (!on && !f(x)) on = true; if (on) o.Add(x); } return o; }
	public static List<T> Concat<T>(this IEnumerable<T> l, IEnumerable<T> more) { var o = l.ToList(); o.AddRange(more); return o; }
	public static List<T> Append<T>(this IEnumerable<T> l, T x) { var o = l.ToList(); o.Add(x); return o; }
	public static List<T> Distinct<T>(this IEnumerable<T> l) { var o = new List<T>(); foreach (var x in l) if (!o.Contains(x)) o.Add(x); return o; }
	public static List<T> Except<T>(this IEnumerable<T> l, IEnumerable<T> not) { var o = new List<T>(); foreach (var x in l) if (!not.Contains(x) && !o.Contains(x)) o.Add(x); return o; }
	public static List<T> Intersect<T>(this IEnumerable<T> l, IEnumerable<T> with) { var o = new List<T>(); foreach (var x in l) if (with.Contains(x) && !o.Contains(x)) o.Add(x); return o; }
	public static List<T> Union<T>(this IEnumerable<T> l, IEnumerable<T> more) => l.Concat(more).Distinct();
	public static List<T> Reverse<T>(this IEnumerable<T> l) { var o = l.ToList(); o.Reverse(); return o; }
	public static List<R> Zip<T, U, R>(this IEnumerable<T> l, IEnumerable<U> with, Func<T, U, R> f) { var a = l.ToList(); var b = with.ToList(); var o = new List<R>(); for (int i = 0; i < a.Count && i < b.Count; i++) o.Add(f(a[i], b[i])); return o; }
	public static Dictionary<K, V> ToDictionary<T, K, V>(this IEnumerable<T> l, Func<T, K> k, Func<T, V> v) { var o = new Dictionary<K, V>(); foreach (var x in l) o.Add(k(x), v(x)); return o; }
	public static Dictionary<K, T> ToDictionary<T, K>(this IEnumerable<T> l, Func<T, K> k) { var o = new Dictionary<K, T>(); foreach (var x in l) o.Add(k(x), x); return o; }
	public static HashSet<T> ToHashSet<T>(this IEnumerable<T> l) => new HashSet<T>(l);
	public static List<Grouping<K, T>> GroupBy<T, K>(this IEnumerable<T> l, Func<T, K> f)
	{
		var o = new List<Grouping<K, T>>();
		foreach (var x in l)
		{
			K k = f(x);
			Grouping<K, T> g = null;
			foreach (var y in o) if (y.Key == k) { g = y; break; }
			if (g == null) { g = new Grouping<K, T>(k); o.Add(g); }
			g.Items.Add(x);
		}
		return o;
	}

	// sorting keeps the order of what is equal, so ThenBy is sorting by the last one first: cs.py turns the calls round
	static void Merge<T, K>(List<T> l, List<K> k, List<T> l2, List<K> k2, int a, int b, int way)
	{
		if (b - a < 2) return;
		int m = (a + b) / 2;
		Merge(l, k, l2, k2, a, m, way);
		Merge(l, k, l2, k2, m, b, way);
		int i = a, j = m;
		for (int n = a; n < b; n++)
		{
			bool left = j >= b || i < m && Comparer.Compare(k[i], k[j]) * way <= 0;
			l2[n] = left ? l[i] : l[j];
			k2[n] = left ? k[i++] : k[j++];
		}
		for (int n = a; n < b; n++) { l[n] = l2[n]; k[n] = k2[n]; }
	}
	static List<T> Sorted<T, K>(IEnumerable<T> l, Func<T, K> f, int way) { var o = l.ToList(); var k = new List<K>(); foreach (var x in o) k.Add(f(x)); Merge(o, k, o.ToList(), k.ToList(), 0, o.Count, way); return o; }
	public static List<T> OrderBy<T, K>(this IEnumerable<T> l, Func<T, K> f) => Sorted(l, f, 1);
	public static List<T> OrderByDescending<T, K>(this IEnumerable<T> l, Func<T, K> f) => Sorted(l, f, -1);
	static void MergeBy<T>(List<T> l, List<T> l2, Func<T, T, int> f, int a, int b)
	{
		if (b - a < 2) return;
		int m = (a + b) / 2;
		MergeBy(l, l2, f, a, m);
		MergeBy(l, l2, f, m, b);
		int i = a, j = m;
		for (int n = a; n < b; n++) l2[n] = j >= b || i < m && f(l[i], l[j]) <= 0 ? l[i++] : l[j++];
		for (int n = a; n < b; n++) l[n] = l2[n];
	}
	public static void Sort<T>(this List<T> l, Comparison<T> f) { MergeBy(l, l.ToList(), f, 0, l.Count); }
	public static void Sort<T>(this List<T> l) { l.Sort((a, b) => Comparer.Compare(a, b)); }

	public static T Find<T>(this List<T> l, Func<T, bool> f) => l.FirstOrDefault(f);
	public static List<T> FindAll<T>(this List<T> l, Func<T, bool> f) => l.Where(f);
	public static int FindIndex<T>(this List<T> l, Func<T, bool> f) { for (int i = 0; i < l.Count; i++) if (f(l[i])) return i; return -1; }
	public static bool Exists<T>(this List<T> l, Func<T, bool> f) => l.Any(f);
	public static bool TrueForAll<T>(this List<T> l, Func<T, bool> f) => l.All(f);
	public static List<R> ConvertAll<T, R>(this List<T> l, Func<T, R> f) => l.Select(f);
	public static void ForEach<T>(this List<T> l, Action<T> f) { foreach (var x in l) f(x); }
	public static int RemoveAll<T>(this List<T> l, Func<T, bool> f) { int n = 0; for (int i = 0; i < l.Count; i++) if (f(l[i])) n++; else l[i - n] = l[i]; l.RemoveRange(l.Count - n, n); return n; }
	public static void RemoveRange<T>(this List<T> l, int at, int n) { while (n-- > 0) l.RemoveAt(at + n); }
	public static List<T> GetRange<T>(this List<T> l, int at, int n) => l.Skip(at).Take(n);
	public static V GetValueOrDefault<K, V>(this Dictionary<K, V> d, K k, V none) { if (d.TryGetValue(k, out var v)) return v; return none; }
	public static bool ContainsValue<K, V>(this Dictionary<K, V> d, V v) => d.Values.Contains(v);
}
