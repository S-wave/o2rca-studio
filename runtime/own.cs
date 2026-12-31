// What Studio's C# has written in C# itself. Only what an app uses goes into it.

enum CallState { None, Incoming, Calling, Ringing, Active, Held }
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
class OperationCanceledException : SystemException { public OperationCanceledException(string message = "this was called off") : base(message) { } }
class TaskCanceledException : OperationCanceledException { public TaskCanceledException(string message = "this was called off") : base(message) { } }
class TimeoutException : SystemException { public TimeoutException(string message = "it took too long") : base(message) { } }
class IOException : SystemException { public IOException(string message = "this file does not work") : base(message) { } }
class FileNotFoundException : IOException { public FileNotFoundException(string message = "there is no such file") : base(message) { } }
class EndOfStreamException : IOException { public EndOfStreamException(string message = "there is nothing more") : base(message) { } }
class ObjectDisposedException : InvalidOperationException { public ObjectDisposedException(string message = "this is closed already") : base(message) { } }
class HttpRequestException : Exception
{
	public HttpStatusCode StatusCode { get; }
	public HttpRequestException(string message = "no answer from the internet", Exception inner = null, HttpStatusCode code = (HttpStatusCode)0) : base(message, inner) { StatusCode = code; }
}
class DivideByZeroException : ArithmeticException { public DivideByZeroException(string message = "divided by zero") : base(message) { } }

// ---- using (var x = ...) { }: at the end comes x.Dispose()
interface IDisposable { void Dispose(); }
interface IAsyncDisposable { Task DisposeAsync(); }

// ---- more than List and Dictionary
class Stack<T>
{
	public List<T> Items = new List<T>();
	public Stack() { }
	public Stack(IEnumerable<T> all) { foreach (var x in all) Push(x); }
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
	public Queue() { }
	public Queue(IEnumerable<T> all) { foreach (var x in all) Enqueue(x); }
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

static class Enumerable
{
	public static IEnumerable<int> Range(int from, int n) { for (int i = 0; i < n; i++) yield return from + i; }
	public static IEnumerable<T> Repeat<T>(T x, int n) { while (n-- > 0) yield return x; }
	public static IEnumerable<T> Empty<T>() { yield break; }
}

// lock (x) { }: only one at a time goes in. await does not fit into it, for that there is the SemaphoreSlim
class Lock { }
static class Monitor
{
	public static void Enter(object o) { Tasks.Lock(o); }
	public static void Exit(object o) { Tasks.Unlock(o); }
}
static class Interlocked   // nobody comes in between two steps like these here
{
	public static int Increment(ref int n) => ++n;
	public static int Decrement(ref int n) => --n;
	public static int Add(ref int n, int by) => n += by;
	public static int Exchange(ref int n, int to) { int was = n; n = to; return was; }
	public static int CompareExchange(ref int n, int to, int from) { int was = n; if (was == from) n = to; return was; }
	public static long Increment(ref long n) => ++n;
	public static long Decrement(ref long n) => --n;
	public static long Add(ref long n, long by) => n += by;
}

static class HashCode
{
	public static int Combine<A>(A a) => a.GetHashCode();
	public static int Combine<A, B>(A a, B b) => a.GetHashCode() * 31 + b.GetHashCode();
	public static int Combine<A, B, C>(A a, B b, C c) => Combine(a, b) * 31 + c.GetHashCode();
	public static int Combine<A, B, C, D>(A a, B b, C c, D d) => Combine(a, b, c) * 31 + d.GetHashCode();
}

static class Tasks
{
	public static async Task<T[]> WhenAll<T>(params Task<T>[] all) { var o = new List<T>(); foreach (var t in all) o.Add(await t); return o.ToArray(); }
	public static async Task WhenAll(params Task[] all) { foreach (var t in all) await t; }
	public static async Task<Task<T>> WhenAny<T>(params Task<T>[] all) { var c = new TaskCompletionSource<Task<T>>(); foreach (var t in all) First(t, t, c); return await c.Task; }
	public static async Task<Task> WhenAny(params Task[] all) { var c = new TaskCompletionSource<Task>(); foreach (var t in all) First(t, t, c); return await c.Task; }
	static async void First<T>(Task t, T same, TaskCompletionSource<T> c) { try { await t; } catch (Exception) { } c.TrySetResult(same); }
	public static Task<T> FromResult<T>(T x) { var t = Tasks.Open<T>(); Tasks.Give(t, x); return t; }
	public static Task FromException(Exception e) { var t = Tasks.Open<bool>(); Tasks.Fail(t, e); return t; }
	public static Task FromCanceled(CancellationToken stop) => FromException(new TaskCanceledException());
	// Task.Run: it goes on beside the window, a few thousandths of a second at a time. cs.py picks the one that fits
	public static async Task RunAction(Action f, CancellationToken stop = default) { stop.ThrowIfCancellationRequested(); await Tasks.Aside(); f(); }
	public static async Task<T> RunFunc<T>(Func<T> f, CancellationToken stop = default) { stop.ThrowIfCancellationRequested(); await Tasks.Aside(); return f(); }
	public static async Task RunTask(Func<Task> f, CancellationToken stop = default) { stop.ThrowIfCancellationRequested(); await Tasks.Aside(); await f(); }
	public static async Task<T> RunTaskOf<T>(Func<Task<T>> f, CancellationToken stop = default) { stop.ThrowIfCancellationRequested(); await Tasks.Aside(); return await f(); }
	// waits for t, but no longer than until stop says so
	public static async Task<T> Until<T>(Task<T> t, CancellationToken stop)
	{
		if (stop.Source == null || t.IsCompleted) return await t;
		var c = new TaskCompletionSource<T>();
		using var told = stop.Register(() => c.TrySetCanceled());
		Pass(t, c);
		return await c.Task;
	}
	static async void Pass<T>(Task<T> t, TaskCompletionSource<T> c) { try { c.TrySetResult(await t); } catch (Exception e) { c.TrySetException(e); } }
	static async Task<bool> After(double ms) { await Task.Delay(ms); return true; }
	public static async Task Later(double ms, CancellationToken stop) { await Until(After(ms), stop); }   // Task.Delay(ms, token)
}

// ---- calling something off
class CancellationTokenSource : IDisposable
{
	List<Action> told = new List<Action>();
	public bool IsCancellationRequested { get; private set; }
	public CancellationToken Token => new CancellationToken { Source = this };
	public CancellationTokenSource() { }
	public CancellationTokenSource(int ms) { CancelAfter(ms); }
	public CancellationTokenSource(TimeSpan t) { CancelAfter(t); }
	public void Cancel()
	{
		if (IsCancellationRequested) return;
		IsCancellationRequested = true;
		foreach (var f in told.ToList()) f();
		told.Clear();
	}
	int waits;
	public async void CancelAfter(int ms) { int mine = ++waits; if (ms < 0) return; await Task.Delay(ms); if (mine == waits) Cancel(); }
	public void CancelAfter(TimeSpan t) { CancelAfter((int)t.TotalMilliseconds); }
	public void Tell(Action f) { if (IsCancellationRequested) f(); else told.Add(f); }
	public void Forget(Action f) { told.Remove(f); }
	public static CancellationTokenSource CreateLinkedTokenSource(params CancellationToken[] all) { var c = new CancellationTokenSource(); foreach (var t in all) t.Register(() => c.Cancel()); return c; }
	public void Dispose() { waits++; told.Clear(); }
}
struct CancellationToken
{
	public CancellationTokenSource Source;
	public CancellationToken(bool over) { Source = null; if (over) { Source = new CancellationTokenSource(); Source.Cancel(); } }
	public static CancellationToken None => default(CancellationToken);
	public bool IsCancellationRequested => Source != null && Source.IsCancellationRequested;
	public bool CanBeCanceled => Source != null;
	public void ThrowIfCancellationRequested() { if (IsCancellationRequested) throw new OperationCanceledException(); }
	public CancellationTokenRegistration Register(Action f) { if (Source != null) Source.Tell(f); return new CancellationTokenRegistration { Source = Source, F = f }; }
}
struct CancellationTokenRegistration : IDisposable
{
	public CancellationTokenSource Source;
	public Action F;
	public void Dispose() { if (Source != null) Source.Forget(F); }
}

class Stopwatch
{
	double before, since = -1;
	public static Stopwatch StartNew() { var s = new Stopwatch(); s.Start(); return s; }
	public bool IsRunning => since >= 0;
	public void Start() { if (since < 0) since = Seconds(); }
	public void Stop() { if (since >= 0) before += Seconds() - since; since = -1; }
	public void Reset() { before = 0; since = -1; }
	public void Restart() { before = 0; since = Seconds(); }
	public TimeSpan Elapsed => TimeSpan.FromSeconds(before + (since < 0 ? 0 : Seconds() - since));
	public long ElapsedMilliseconds => (long)Elapsed.TotalMilliseconds;
}

// ---- for what waits for its turn
class SemaphoreSlim : IDisposable
{
	int free;
	Queue<TaskCompletionSource<bool>> line = new Queue<TaskCompletionSource<bool>>();
	public SemaphoreSlim(int free, int most = 2147483647) { this.free = free; }
	public int CurrentCount => free;
	public async Task WaitAsync(CancellationToken stop = default)
	{
		stop.ThrowIfCancellationRequested();
		if (free > 0) { free--; return; }
		var c = new TaskCompletionSource<bool>();
		line.Enqueue(c);
		using var told = stop.Register(() => c.TrySetCanceled());
		await c.Task;
	}
	public void Wait() { Tasks.Wait(WaitAsync()); }
	public int Release(int n = 1)
	{
		int was = free;
		while (n-- > 0)
		{
			bool given = false;
			while (!given && line.Count > 0) given = line.Dequeue().TrySetResult(true);
			if (!given) free++;
		}
		return was;
	}
	public void Dispose() { }
}
interface IProgress<T> { void Report(T x); }
class Progress<T> : IProgress<T>
{
	Action<T> f;
	public Progress(Action<T> f) { this.f = f; }
	public void Report(T x) { f(x); }
}
class Thread
{
	Action f;
	Task work;
	public bool IsBackground { get; set; }
	public string Name { get; set; }
	public Thread(Action f) { this.f = f; }
	public void Start() { work = Task.Run(f); }
	public bool IsAlive => work != null && !work.IsCompleted;
	public void Join() { if (work != null) Tasks.Wait(work); }
	public static void Sleep(int ms) { Tasks.Sleep(ms); }
	public static void Sleep(TimeSpan t) { Tasks.Sleep(t.TotalMilliseconds); }
}

// a Task that is done when SetResult is called
class TaskCompletionSource<T>
{
	public Task<T> Task { get; }
	bool over;
	public TaskCompletionSource() { Task = Tasks.Open<T>(); }
	public bool TrySetResult(T x) { if (over) return false; over = true; Tasks.Give(Task, x); return true; }
	public bool TrySetException(Exception e) { if (over) return false; over = true; Tasks.Fail(Task, e); return true; }
	public bool TrySetCanceled() => TrySetException(new TaskCanceledException());
	public void SetResult(T x) { if (!TrySetResult(x)) throw new InvalidOperationException("this Task is done already"); }
	public void SetException(Exception e) { if (!TrySetException(e)) throw new InvalidOperationException("this Task is done already"); }
	public void SetCanceled() { SetException(new TaskCanceledException()); }
}

// ---- a text put together piece by piece: the pieces are joined when somebody asks for it
class StringBuilder
{
	List<string> parts = new List<string>();
	int n;
	public StringBuilder() { }
	public StringBuilder(int room) { }
	public StringBuilder(string s) { Append(s); }
	public StringBuilder(string s, int room) { Append(s); }
	public int Length { get => n; set { string s = ToString(); if (value > n) Append(' ', value - n); else Put(s.Substring(0, value)); } }
	public int Capacity { get => n; set { } }
	public char this[int i]
	{
		get => ToString()[i];
		set { string s = ToString(); if (i < 0 || i >= n) throw new IndexOutOfRangeException($"letter {i} does not exist, there are {n} (counted from 0)"); Put(s.Substring(0, i) + value + s.Substring(i + 1)); }
	}
	StringBuilder Put(string s) { parts.Clear(); parts.Add(s); n = s.Length; return this; }
	public StringBuilder Append(string s) { if (s != null && s != "") { parts.Add(s); n += s.Length; } return this; }
	public StringBuilder Append(char c) { parts.Add(c.ToString()); n++; return this; }
	public StringBuilder Append(char c, int times) { while (times-- > 0) Append(c); return this; }
	public StringBuilder Append(int x) => Append(x.ToString());
	public StringBuilder Append(long x) => Append(x.ToString());
	public StringBuilder Append(ulong x) => Append(x.ToString());
	public StringBuilder Append(float x) => Append(x.ToString());
	public StringBuilder Append(double x) => Append(x.ToString());
	public StringBuilder Append(bool x) => Append(x.ToString());
	public StringBuilder Append(object x) => x == null ? this : Append(x.ToString());
	public StringBuilder AppendLine() => Append("\n");
	public StringBuilder AppendLine(string s) { Append(s); return Append("\n"); }
	public StringBuilder Insert(int at, string s) { string all = ToString(); return Put(all.Substring(0, at) + s + all.Substring(at)); }
	public StringBuilder Insert(int at, char c) => Insert(at, c.ToString());
	public StringBuilder Remove(int at, int letters) { string all = ToString(); return Put(all.Substring(0, at) + all.Substring(at + letters)); }
	public StringBuilder Replace(string a, string b) => Put(ToString().Replace(a, b));
	public StringBuilder Replace(char a, char b) => Put(ToString().Replace(a, b));
	public StringBuilder Clear() { parts.Clear(); n = 0; return this; }
	public override string ToString() { if (parts.Count == 0) return ""; if (parts.Count > 1) { string s = string.Join("", parts); Put(s); } return parts[0]; }
}

// ---- bytes one after another: from a file, from the memory, from the internet
class Stream : IDisposable
{
	public List<byte> All = new List<byte>();   // what is there of it
	public int At;
	public virtual bool CanRead => true;
	public virtual bool CanSeek => true;
	public virtual bool CanWrite => true;
	public virtual long Length => All.Count;
	public virtual long Position { get => At; set { At = (int)value; } }
	public virtual Task<bool> More() => Tasks.FromResult(false);   // waits for the next piece. false: that was all
	public async Task<int> ReadAsync(byte[] into, int from, int n, CancellationToken stop = default)
	{
		while (At >= All.Count) if (!await Tasks.Until(More(), stop)) return 0;
		int i = 0;
		while (i < n && At < All.Count) into[from + i++] = All[At++];
		return i;
	}
	public Task<int> ReadAsync(byte[] into, CancellationToken stop = default) => ReadAsync(into, 0, into.Length, stop);
	public int Read(byte[] into, int from, int n) => Tasks.Wait(ReadAsync(into, from, n));
	public int Read(byte[] into) => Tasks.Wait(ReadAsync(into, 0, into.Length));
	public int ReadByte() { var one = new byte[1]; return Read(one, 0, 1) == 1 ? one[0] : -1; }
	public virtual void Write(byte[] b, int from, int n)
	{
		if (!CanWrite) throw new NotSupportedException("this can only be read");
		while (All.Count < At) All.Add(0);
		for (int i = 0; i < n; i++) { if (At < All.Count) All[At] = b[from + i]; else All.Add(b[from + i]); At++; }
	}
	public void Write(byte[] b) { Write(b, 0, b.Length); }
	public void WriteByte(byte b) { Write(new[] { b }, 0, 1); }
	public async Task WriteAsync(byte[] b, int from, int n, CancellationToken stop = default) { Write(b, from, n); }
	public async Task WriteAsync(byte[] b, CancellationToken stop = default) { Write(b, 0, b.Length); }
	public long Seek(long to, SeekOrigin way) { Position = way == SeekOrigin.Begin ? to : way == SeekOrigin.End ? Length + to : Position + to; return Position; }
	public async Task CopyToAsync(Stream to, CancellationToken stop = default) { var b = new byte[16384]; int n; while ((n = await ReadAsync(b, 0, b.Length, stop)) > 0) to.Write(b, 0, n); }
	public void CopyTo(Stream to) { Tasks.Wait(CopyToAsync(to)); }
	public virtual void Flush() { }
	public async Task FlushAsync() { Flush(); }
	public void Close() { Dispose(); }
	public virtual void Dispose() { Flush(); }
}
enum SeekOrigin { Begin, Current, End }
class MemoryStream : Stream
{
	public MemoryStream() { }
	public MemoryStream(byte[] b) { All.AddRange(b); }
	public byte[] ToArray() => All.ToArray();
}
enum Orientation { Auto, Portrait, Landscape, PortraitReversed, LandscapeReversed, P = 1, L, PR, LR }
enum FileMode { CreateNew = 1, Create, Open, OpenOrCreate, Truncate, Append }
enum FileAccess { Read = 1, Write, ReadWrite }
class FileStream : Stream
{
	string path;
	bool changed;
	public string Name => path;
	public FileStream(string path, FileMode mode, FileAccess way = FileAccess.ReadWrite)
	{
		this.path = path;
		var there = Tasks.FileBytes(path);
		if (there == null && (mode == FileMode.Open || mode == FileMode.Truncate)) throw new FileNotFoundException("there is no file " + path);
		if (there != null && mode == FileMode.CreateNew) throw new IOException("this file is there already: " + path);
		if (there != null && mode != FileMode.Create && mode != FileMode.Truncate) All.AddRange(there); else changed = true;
		if (mode == FileMode.Append) At = All.Count;
	}
	public override void Write(byte[] b, int from, int n) { base.Write(b, from, n); changed = true; }
	public override void Flush() { if (!changed) return; if (!Tasks.FilePut(path, All.ToArray())) throw new IOException(path + " cannot be written"); changed = false; }
}
class TextReader : IDisposable
{
	public Stream BaseStream { get; protected set; }
	bool begun;
	// whether there is something to read, now or after waiting for it
	async Task<bool> There(CancellationToken stop)
	{
		var s = BaseStream;
		while (s.At >= s.All.Count) if (!await Tasks.Until(s.More(), stop)) return false;
		if (!begun && s.All.Count >= s.At + 3 && s.All[s.At] == 0xEF && s.All[s.At + 1] == 0xBB && s.All[s.At + 2] == 0xBF) s.At += 3;   // some files begin with this mark
		begun = true;
		return s.At < s.All.Count || await There(stop);
	}
	public async Task<string> ReadLineAsync(CancellationToken stop = default)
	{
		var line = new List<byte>();
		bool any = false;
		while (await There(stop))
		{
			any = true;
			var s = BaseStream;
			while (s.At < s.All.Count)
			{
				byte b = s.All[s.At++];
				if (b == 10) return Said(line);
				line.Add(b);
			}
		}
		return any ? Said(line) : null;
	}
	static string Said(List<byte> line) { int n = line.Count; if (n > 0 && line[n - 1] == 13) n--; return Tasks.Text(line, 0, n); }
	public async Task<string> ReadToEndAsync(CancellationToken stop = default)
	{
		var all = new List<byte>();
		var s = BaseStream;
		while (await There(stop)) { if (s.At == 0) all.AddRange(s.All); else while (s.At < s.All.Count) all.Add(s.All[s.At++]); s.At = s.All.Count; }
		return Tasks.Text(all, 0, all.Count);
	}
	// one letter, which may be up to four bytes. -1: the end
	async Task<int> Letter()
	{
		var one = new List<byte>();
		int n = 1;
		while (one.Count < n && await There(default))
		{
			byte b = BaseStream.All[BaseStream.At++];
			if (one.Count == 0) n = b < 0xC0 ? 1 : b < 0xE0 ? 2 : b < 0xF0 ? 3 : 4;
			one.Add(b);
		}
		string s = Tasks.Text(one, 0, one.Count);
		return s == "" ? -1 : s[0];
	}
	public async Task<int> ReadAsync(char[] into, int from, int n)
	{
		int i = 0;
		while (i < n && (i == 0 || BaseStream.At < BaseStream.All.Count)) { int c = await Letter(); if (c < 0) break; into[from + i++] = (char)c; }
		return i;
	}
	public int Read(char[] into, int from, int n) => Tasks.Wait(ReadAsync(into, from, n));
	public int Read() => Tasks.Wait(Letter());
	public int Peek() { if (!Tasks.Wait(There(default))) return -1; int at = BaseStream.At, c = Read(); BaseStream.At = at; return c; }
	public string ReadLine() => Tasks.Wait(ReadLineAsync());
	public string ReadToEnd() => Tasks.Wait(ReadToEndAsync());
	public bool EndOfStream => !Tasks.Wait(There(default));
	public void Close() { Dispose(); }
	public void Dispose() { BaseStream.Dispose(); }
}
class StreamReader : TextReader
{
	public StreamReader(Stream s, Encoding letters = null) { BaseStream = s; }
	public StreamReader(string path, Encoding letters = null) { BaseStream = new FileStream(path, FileMode.Open); }
}
class StringReader : TextReader { public StringReader(string s) { BaseStream = new MemoryStream(Tasks.Bytes(s)); } }
class TextWriter : IDisposable
{
	protected StringBuilder text = new StringBuilder();
	public string NewLine { get; set; } = "\n";
	public bool AutoFlush { get; set; }
	public virtual void Flush() { }
	void Put(string s) { text.Append(s); if (AutoFlush) Flush(); }
	public void Write(string s) { Put(s); }
	public void Write(char c) { Put(c.ToString()); }
	public void Write(object x) { if (x != null) Put(x.ToString()); }
	public void WriteLine() { Put(NewLine); }
	public void WriteLine(string s) { Put(s + NewLine); }
	public void WriteLine(object x) { Put((x == null ? "" : x.ToString()) + NewLine); }
	public async Task WriteAsync(string s) { Put(s); }
	public async Task WriteLineAsync(string s = "") { Put(s + NewLine); }
	public async Task FlushAsync() { Flush(); }
	public void Close() { Dispose(); }
	public virtual void Dispose() { Flush(); }
}
class StreamWriter : TextWriter
{
	public Stream BaseStream { get; }
	public StreamWriter(Stream s, Encoding letters = null) { BaseStream = s; }
	public StreamWriter(string path, bool append = false, Encoding letters = null) { BaseStream = new FileStream(path, append ? FileMode.Append : FileMode.Create); }
	public override void Flush() { BaseStream.Write(Tasks.Bytes(text.ToString())); text.Clear(); BaseStream.Flush(); }
	public override void Dispose() { Flush(); BaseStream.Dispose(); }
}
class StringWriter : TextWriter { public override string ToString() => text.ToString(); }
static class Files   // File.ReadAllLines(...) and the like: cs.py looks here
{
	static byte[] Get(string path) => Tasks.FileBytes(path) ?? throw new FileNotFoundException("there is no file " + path);
	public static byte[] ReadAllBytes(string path) => Get(path);
	public static void WriteAllBytes(string path, byte[] b) { if (!Tasks.FilePut(path, b)) throw new IOException(path + " cannot be written"); }
	public static string[] ReadAllLines(string path) => ReadLines(path).ToArray();
	public static IEnumerable<string> ReadLines(string path) { using var r = new StreamReader(path); string s; while ((s = r.ReadLine()) != null) yield return s; }
	public static void WriteAllLines(string path, IEnumerable<string> all) { using var w = new StreamWriter(path); foreach (var s in all) w.WriteLine(s); }
	public static void AppendAllText(string path, string s) { using var w = new StreamWriter(path, true); w.Write(s); }
	public static Stream OpenRead(string path) => new FileStream(path, FileMode.Open);
	public static Stream OpenWrite(string path) => new FileStream(path, FileMode.OpenOrCreate);
	public static Stream Create(string path) => new FileStream(path, FileMode.Create);
	public static StreamReader OpenText(string path) => new StreamReader(path);
	public static StreamWriter CreateText(string path) => new StreamWriter(path);
	public static StreamWriter AppendText(string path) => new StreamWriter(path, true);
}
class Encoding   // every text here is UTF-8
{
	public static Encoding UTF8 = new Encoding();
	public byte[] GetBytes(string s) => Tasks.Bytes(s);
	public string GetString(byte[] b) => Tasks.Text(b, 0, b.Length);
	public string GetString(byte[] b, int from, int n) => Tasks.Text(b, from, n);
	public int GetByteCount(string s) => Tasks.Bytes(s).Length;
}

// ---- the internet, as in .NET. It goes through Studio's own fetch_with()
enum HttpStatusCode
{
	Continue = 100, SwitchingProtocols = 101, OK = 200, Created = 201, Accepted = 202, NoContent = 204, ResetContent = 205, PartialContent = 206,
	MovedPermanently = 301, Found = 302, SeeOther = 303, NotModified = 304, TemporaryRedirect = 307, PermanentRedirect = 308,
	BadRequest = 400, Unauthorized = 401, PaymentRequired = 402, Forbidden = 403, NotFound = 404, MethodNotAllowed = 405, NotAcceptable = 406, RequestTimeout = 408, Conflict = 409, Gone = 410,
	RequestEntityTooLarge = 413, UnsupportedMediaType = 415, UnprocessableEntity = 422, TooManyRequests = 429,
	InternalServerError = 500, NotImplemented = 501, BadGateway = 502, ServiceUnavailable = 503, GatewayTimeout = 504
}
class Uri
{
	public string OriginalString { get; }
	public string AbsoluteUri => OriginalString;
	public Uri(string url) { OriginalString = url; }
	public static string EscapeDataString(string s) => UrlText(s);
	public override string ToString() => OriginalString;
}
class HttpMethod
{
	public static HttpMethod Get = new HttpMethod("GET");
	public static HttpMethod Post = new HttpMethod("POST");
	public static HttpMethod Put = new HttpMethod("PUT");
	public static HttpMethod Patch = new HttpMethod("PATCH");
	public static HttpMethod Delete = new HttpMethod("DELETE");
	public static HttpMethod Head = new HttpMethod("HEAD");
	public static HttpMethod Options = new HttpMethod("OPTIONS");
	public string Method { get; }
	public HttpMethod(string method) { Method = method; }
	public override string ToString() => Method;
}
class AuthenticationHeaderValue
{
	string all;
	public AuthenticationHeaderValue(string scheme, string parameter = null) { all = parameter == null ? scheme : scheme + " " + parameter; }
	public override string ToString() => all;
}
class MediaTypeHeaderValue
{
	public string MediaType { get; set; }
	public string CharSet { get; set; }
	string rest = "";
	public MediaTypeHeaderValue(string type)
	{
		var parts = type.Split(";");
		MediaType = parts[0].Trim();
		for (int i = 1; i < parts.Length; i++)
			if (parts[i].Trim().ToLower().StartsWith("charset=")) CharSet = parts[i].Trim().Substring(8).Trim('"');
			else rest += "; " + parts[i].Trim();
	}
	public override string ToString() => MediaType + rest + (CharSet == null ? "" : "; charset=" + CharSet);
}
class MediaTypeWithQualityHeaderValue : MediaTypeHeaderValue { public MediaTypeWithQualityHeaderValue(string type) : base(type) { } }
class RetryConditionHeaderValue { public TimeSpan? Delta; }
class HttpHeaders
{
	public List<string> Names = new List<string>();
	public List<string> Values = new List<string>();
	public List<MediaTypeHeaderValue> Accept { get; } = new List<MediaTypeHeaderValue>();
	public AuthenticationHeaderValue Authorization { get; set; }
	public MediaTypeHeaderValue ContentType { get; set; }
	// what a server said: one on a line, and some may be there twice. inside: those about the content, or the others
	public void Heard(string lines, bool inside)
	{
		foreach (var l in lines.Split("\n"))
		{
			int i = l.IndexOf(":");
			string name = i > 0 ? l.Substring(0, i).ToLower() : "";
			if (i <= 0 || inside != (name.StartsWith("content-") || name == "expires" || name == "last-modified" || name == "allow")) continue;
			Names.Add(l.Substring(0, i));
			Values.Add(l.Substring(i + 1).Trim());
			if (name == "content-type") ContentType = new MediaTypeHeaderValue(Values[Values.Count - 1]);
		}
	}
	public IEnumerable<string> GetValues(string name)
	{
		if (!Contains(name)) throw new InvalidOperationException("there is no header " + name);
		return Every(name);
	}
	public bool TryGetValues(string name, out IEnumerable<string> all) { bool there = At(name) >= 0; all = there ? Every(name) : null; return there; }
	List<string> Every(string name) { var o = new List<string>(); for (int i = 0; i < Names.Count; i++) if (Names[i].ToLower() == name.ToLower()) o.Add(Values[i]); return o; }
	public IEnumerator<KeyValuePair<string, IEnumerable<string>>> GetEnumerator()
	{
		var d = new Dictionary<string, IEnumerable<string>>();
		foreach (var n in Names) if (!d.Keys.Any(k => k.ToLower() == n.ToLower())) d[n] = Every(n);
		foreach (var p in d) yield return p;
	}
	string One(string name) { int i = At(name); return i < 0 ? null : Values[i]; }
	public long? ContentLength { get { if (long.TryParse(One("Content-Length"), out long n)) return n; return null; } }
	public Uri Location { get { string s = One("Location"); return s == null ? null : new Uri(s); } }
	public RetryConditionHeaderValue RetryAfter { get { if (int.TryParse(One("Retry-After"), out int n)) return new RetryConditionHeaderValue { Delta = TimeSpan.FromSeconds(n) }; return null; } }
	public override string ToString() { string s = ""; for (int i = 0; i < Names.Count; i++) s += Names[i] + ": " + Values[i] + "\n"; return s; }
	int At(string name) { for (int i = 0; i < Names.Count; i++) if (Names[i].ToLower() == name.ToLower()) return i; return -1; }
	public bool Contains(string name) => At(name) >= 0 || name.ToLower() == "authorization" && Authorization != null || name.ToLower() == "content-type" && ContentType != null || name.ToLower() == "accept" && Accept.Count > 0;
	public bool TryAddWithoutValidation(string name, string value)
	{
		if ((name + value).Contains("\n") || (name + value).Contains("\r")) return false;
		int i = At(name);
		if (i >= 0) Values[i] += ", " + value;
		else { Names.Add(name); Values.Add(value); }
		return true;
	}
	public void Add(string name, string value) { if (!TryAddWithoutValidation(name, value)) throw new FormatException("a header is one line: " + name); }
	public bool Remove(string name) { int i = At(name); if (i < 0) return false; Names.RemoveAt(i); Values.RemoveAt(i); return true; }
	public void Clear() { Names.Clear(); Values.Clear(); Accept.Clear(); Authorization = null; ContentType = null; }
	// one on a line, without those that are in the second one
	public string Lines(HttpHeaders over)
	{
		var o = new HttpHeaders();
		for (int i = 0; i < Names.Count; i++) o.Add(Names[i], Values[i]);
		if (Authorization != null) o.Add("Authorization", Authorization.ToString());
		if (ContentType != null) o.Add("Content-Type", ContentType.ToString());
		foreach (var a in Accept) o.Add("Accept", a.ToString());
		string s = "";
		for (int i = 0; i < o.Names.Count; i++) if (over == null || !over.Contains(o.Names[i])) s += o.Names[i] + ": " + o.Values[i] + "\n";
		return s;
	}
}
class HttpContent : IDisposable
{
	public string Text = "";
	public HttpHeaders Headers { get; } = new HttpHeaders();
	public virtual async Task<string> ReadAsStringAsync(CancellationToken stop = default) => Text;
	public virtual async Task<byte[]> ReadAsByteArrayAsync(CancellationToken stop = default) => Tasks.Bytes(Text);
	public virtual async Task<Stream> ReadAsStreamAsync(CancellationToken stop = default) => new MemoryStream(Tasks.Bytes(Text));
	public Stream ReadAsStream() => Tasks.Wait(ReadAsStreamAsync());
	public async Task CopyToAsync(Stream to, CancellationToken stop = default) { await (await ReadAsStreamAsync(stop)).CopyToAsync(to, stop); }
	public virtual void Dispose() { }
}
class StringContent : HttpContent
{
	public StringContent(string s, Encoding letters = null, string type = "text/plain") { Text = s ?? ""; Headers.ContentType = new MediaTypeHeaderValue(type + "; charset=utf-8"); }
}
class FormUrlEncodedContent : HttpContent
{
	public FormUrlEncodedContent(Dictionary<string, string> all)
	{
		foreach (var p in all) Text += (Text == "" ? "" : "&") + UrlText(p.Key) + "=" + UrlText(p.Value ?? "");
		Headers.ContentType = new MediaTypeHeaderValue("application/x-www-form-urlencoded");
	}
}
// what the server sent: all of it, or what comes piece by piece
class HttpAnswerContent : HttpContent
{
	byte[] all;
	Stream from;
	public HttpAnswerContent(byte[] all, Stream from = null) { this.all = all; this.from = from; }
	public override async Task<byte[]> ReadAsByteArrayAsync(CancellationToken stop = default)
	{
		if (all == null) { var m = new MemoryStream(); await from.CopyToAsync(m, stop); all = m.ToArray(); }
		return all;
	}
	public override async Task<string> ReadAsStringAsync(CancellationToken stop = default) { var b = await ReadAsByteArrayAsync(stop); return Tasks.Text(b, 0, b.Length); }
	public override async Task<Stream> ReadAsStreamAsync(CancellationToken stop = default) => all == null ? from : new MemoryStream(all);
	public override void Dispose() { if (from != null) from.Dispose(); }
}
class HttpStream : Stream
{
	int number;
	bool over;
	Exception why;
	TaskCompletionSource<bool> wanted;
	public HttpStream(int number) { this.number = number; }
	public override bool CanSeek => false;
	public override bool CanWrite => false;
	public override long Length => throw new NotSupportedException("nobody knows yet how long this gets");
	void Tell(bool more) { var w = wanted; wanted = null; if (w != null) { if (why != null) w.TrySetException(why); else w.TrySetResult(more); } }
	public void Came(byte[] piece) { if (over) return; if (At >= All.Count) { All.Clear(); At = 0; } All.AddRange(piece); Tell(true); }
	public void End(string wrong) { if (over) return; over = true; if (wrong != "") why = new HttpRequestException(wrong); Tell(false); }
	public override async Task<bool> More()
	{
		if (At < All.Count) return true;
		if (why != null) throw why;
		if (over) return false;
		if (wanted == null) wanted = new TaskCompletionSource<bool>();
		return await wanted.Task;
	}
	public override void Dispose() { if (over) return; over = true; why = new ObjectDisposedException("this stream is closed already"); FetchStop(number); Tell(false); }
}
enum HttpCompletionOption { ResponseContentRead, ResponseHeadersRead }
class HttpRequestMessage : IDisposable
{
	public HttpMethod Method { get; set; } = HttpMethod.Get;
	public Uri RequestUri { get; set; }
	public HttpHeaders Headers { get; } = new HttpHeaders();
	public HttpContent Content { get; set; }
	public HttpRequestMessage() { }
	public HttpRequestMessage(HttpMethod method, string url) { Method = method; RequestUri = new Uri(url); }
	public HttpRequestMessage(HttpMethod method, Uri url) { Method = method; RequestUri = url; }
	public void Dispose() { }
}
class HttpResponseMessage : IDisposable
{
	public HttpStatusCode StatusCode { get; set; }
	public HttpContent Content { get; set; }
	public HttpRequestMessage RequestMessage { get; set; }
	public string ReasonPhrase => StatusCode.ToString();
	public bool IsSuccessStatusCode => (int)StatusCode >= 200 && (int)StatusCode < 300;
	public HttpHeaders Headers { get; } = new HttpHeaders();
	public HttpResponseMessage(HttpStatusCode code = HttpStatusCode.OK) { StatusCode = code; Content = new HttpContent(); }
	public HttpResponseMessage EnsureSuccessStatusCode() { if (!IsSuccessStatusCode) throw new HttpRequestException($"the server answered {(int)StatusCode}", null, StatusCode); return this; }
	public void Dispose() { if (Content != null) Content.Dispose(); }
}
class HttpClient : IDisposable
{
	public TimeSpan Timeout { get; set; } = TimeSpan.FromSeconds(100);
	public Uri BaseAddress { get; set; }
	public HttpHeaders DefaultRequestHeaders { get; } = new HttpHeaders();
	bool closed;
	public void Dispose() { closed = true; }
	public Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken stop) => SendAsync(request, HttpCompletionOption.ResponseContentRead, stop);
	public async Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, HttpCompletionOption how = HttpCompletionOption.ResponseContentRead, CancellationToken stop = default)
	{
		stop.ThrowIfCancellationRequested();
		if (closed) throw new ObjectDisposedException("this HttpClient is closed already");
		string url = request.RequestUri == null ? "" : request.RequestUri.ToString(), type = "", body = null, way = request.Method.Method;
		if (BaseAddress != null && !url.Contains("://"))
		{
			string from = BaseAddress.ToString();
			if (url.StartsWith("/")) { int i = from.Substring(from.IndexOf("://") + 3).IndexOf("/"); if (i >= 0) from = from.Substring(0, from.IndexOf("://") + 3 + i); }
			else from = from.Substring(0, from.LastIndexOf("/") + 1);
			url = from + url;
		}
		if (!url.StartsWith("http://") && !url.StartsWith("https://")) throw new InvalidOperationException("this is no address: " + url);
		if (request.Content != null) { type = request.Content.Headers.Lines(request.Headers); body = request.Content.Text; }
		else if (way == "POST" || way == "PUT" || way == "PATCH") body = "";
		var t = new TaskCompletionSource<HttpResponseMessage>();
		string said = DefaultRequestHeaders.Lines(request.Headers) + request.Headers.Lines(null) + type;
		HttpStream s = null;
		HttpResponseMessage Answer(byte[] all)
		{
			var r = new HttpResponseMessage((HttpStatusCode)FetchStatus()) { Content = new HttpAnswerContent(all, s), RequestMessage = request };
			r.Headers.Heard(FetchHeader("") ?? "", false);
			r.Content.Headers.Heard(FetchHeader("") ?? "", true);
			return r;
		}
		void Wrong(string text)
		{
			if (text == "it took too long") t.TrySetException(new TaskCanceledException(text));
			else t.TrySetException(new HttpRequestException(text));
		}
		FetchTimeout(Timeout.TotalSeconds);
		if (how == HttpCompletionOption.ResponseContentRead) FetchWith(way, url, said, body, (ok, text) => { if (FetchStatus() > 0) t.TrySetResult(Answer(Tasks.Piece())); else Wrong(text); });
		else FetchStream(way, url, said, body, (more, text) =>
		{
			if (more == 2) t.TrySetResult(Answer(null));
			else if (more == 1) s.Came(Tasks.Piece());
			else { Wrong(text); s.End(text); }
		});
		int number = FetchNumber();
		s = how == HttpCompletionOption.ResponseContentRead ? null : new HttpStream(number);
		using var told = stop.Register(() => { FetchStop(number); t.TrySetCanceled(); });
		return await t.Task;
	}
	HttpRequestMessage With(HttpMethod way, string url, HttpContent content) => new HttpRequestMessage(way, url) { Content = content };
	public Task<HttpResponseMessage> GetAsync(string url, CancellationToken stop = default) => SendAsync(With(HttpMethod.Get, url, null), stop);
	public Task<HttpResponseMessage> GetAsync(string url, HttpCompletionOption how, CancellationToken stop = default) => SendAsync(With(HttpMethod.Get, url, null), how, stop);
	public Task<HttpResponseMessage> DeleteAsync(string url, CancellationToken stop = default) => SendAsync(With(HttpMethod.Delete, url, null), stop);
	public Task<HttpResponseMessage> PostAsync(string url, HttpContent content, CancellationToken stop = default) => SendAsync(With(HttpMethod.Post, url, content), stop);
	public Task<HttpResponseMessage> PutAsync(string url, HttpContent content, CancellationToken stop = default) => SendAsync(With(HttpMethod.Put, url, content), stop);
	public Task<HttpResponseMessage> PatchAsync(string url, HttpContent content, CancellationToken stop = default) => SendAsync(With(HttpMethod.Patch, url, content), stop);
	public async Task<Stream> GetStreamAsync(string url, CancellationToken stop = default) { var r = await GetAsync(url, HttpCompletionOption.ResponseHeadersRead, stop); r.EnsureSuccessStatusCode(); return await r.Content.ReadAsStreamAsync(stop); }
	public async Task<byte[]> GetByteArrayAsync(string url, CancellationToken stop = default) { var r = await GetAsync(url, stop); r.EnsureSuccessStatusCode(); return await r.Content.ReadAsByteArrayAsync(); }
	public async Task<string> GetStringAsync(string url, CancellationToken stop = default) { var r = await GetAsync(url, stop); r.EnsureSuccessStatusCode(); return await r.Content.ReadAsStringAsync(); }
}

static class Texts
{
	static string Cut(string s, char[] c, bool left, bool right) { int a = 0, b = s.Length; if (left) while (a < b && c.Contains(s[a])) a++; if (right) while (b > a && c.Contains(s[b - 1])) b--; return s.Substring(a, b - a); }
	public static string Trim(this string s, params char[] c) => Cut(s, c, true, true);
	public static string TrimStart(this string s, params char[] c) => Cut(s, c, true, false);
	public static string TrimEnd(this string s, params char[] c) => Cut(s, c, false, true);
}

// ---- LINQ, and what a List does with a =>
static class Linq
{
	public static IEnumerable<T> Where<T>(this IEnumerable<T> l, Func<T, bool> f) { foreach (var x in l) if (f(x)) yield return x; }
	public static IEnumerable<T> Where<T>(this IEnumerable<T> l, Func<T, int, bool> f) { int i = 0; foreach (var x in l) if (f(x, i++)) yield return x; }
	public static IEnumerable<R> Select<T, R>(this IEnumerable<T> l, Func<T, R> f) { foreach (var x in l) yield return f(x); }
	public static IEnumerable<R> Select<T, R>(this IEnumerable<T> l, Func<T, int, R> f) { int i = 0; foreach (var x in l) yield return f(x, i++); }
	public static IEnumerable<R> SelectMany<T, R>(this IEnumerable<T> l, Func<T, IEnumerable<R>> f) { foreach (var x in l) foreach (var y in f(x)) yield return y; }
	public static IEnumerable<R> SelectMany<T, C, R>(this IEnumerable<T> l, Func<T, IEnumerable<C>> f, Func<T, C, R> with) { foreach (var x in l) foreach (var y in f(x)) yield return with(x, y); }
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
	public static T ElementAt<T>(this IEnumerable<T> l, int at) { foreach (var x in l) if (at-- == 0) return x; throw new ArgumentOutOfRangeException("ElementAt: there are not that many"); }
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
	public static IEnumerable<T> Take<T>(this IEnumerable<T> l, int n) { if (n > 0) foreach (var x in l) { yield return x; if (--n <= 0) break; } }
	public static IEnumerable<T> Skip<T>(this IEnumerable<T> l, int n) { foreach (var x in l) if (n-- <= 0) yield return x; }
	public static IEnumerable<T> TakeWhile<T>(this IEnumerable<T> l, Func<T, bool> f) { foreach (var x in l) { if (!f(x)) break; yield return x; } }
	public static IEnumerable<T> SkipWhile<T>(this IEnumerable<T> l, Func<T, bool> f) { bool on = false; foreach (var x in l) { if (!on && !f(x)) on = true; if (on) yield return x; } }
	public static IEnumerable<T> TakeLast<T>(this IEnumerable<T> l, int n) { var a = l.ToList(); for (int i = Math.Max(0, a.Count - n); i < a.Count; i++) yield return a[i]; }
	public static IEnumerable<T> SkipLast<T>(this IEnumerable<T> l, int n) { var a = l.ToList(); for (int i = 0; i < a.Count - n; i++) yield return a[i]; }
	public static IEnumerable<List<T>> Chunk<T>(this IEnumerable<T> l, int n) { var a = new List<T>(); foreach (var x in l) { a.Add(x); if (a.Count >= n) { yield return a; a = new List<T>(); } } if (a.Count > 0) yield return a; }
	public static IEnumerable<T> Concat<T>(this IEnumerable<T> l, IEnumerable<T> more) { foreach (var x in l) yield return x; foreach (var x in more) yield return x; }
	public static IEnumerable<T> Append<T>(this IEnumerable<T> l, T last) { foreach (var x in l) yield return x; yield return last; }
	public static IEnumerable<T> Prepend<T>(this IEnumerable<T> l, T first) { yield return first; foreach (var x in l) yield return x; }
	public static IEnumerable<T> DefaultIfEmpty<T>(this IEnumerable<T> l, T none = default) { bool any = false; foreach (var x in l) { any = true; yield return x; } if (!any) yield return none; }
	public static IEnumerable<T> Distinct<T>(this IEnumerable<T> l) { var seen = new HashSet<T>(); foreach (var x in l) if (seen.Add(x)) yield return x; }
	public static IEnumerable<T> DistinctBy<T, K>(this IEnumerable<T> l, Func<T, K> f) { var seen = new HashSet<K>(); foreach (var x in l) if (seen.Add(f(x))) yield return x; }
	public static IEnumerable<T> Except<T>(this IEnumerable<T> l, IEnumerable<T> not) { var seen = new HashSet<T>(not); foreach (var x in l) if (seen.Add(x)) yield return x; }
	public static IEnumerable<T> Intersect<T>(this IEnumerable<T> l, IEnumerable<T> with) { var both = new HashSet<T>(with); foreach (var x in l) if (both.Remove(x)) yield return x; }
	public static IEnumerable<T> Union<T>(this IEnumerable<T> l, IEnumerable<T> more) => l.Concat(more).Distinct();
	public static IEnumerable<T> Reverse<T>(this IEnumerable<T> l) { var a = l.ToList(); for (int i = a.Count - 1; i >= 0; i--) yield return a[i]; }
	public static IEnumerable<R> Zip<T, U, R>(this IEnumerable<T> l, IEnumerable<U> with, Func<T, U, R> f) { using var b = with.GetEnumerator(); foreach (var x in l) { if (!b.MoveNext()) break; yield return f(x, b.Current); } }
	public static IEnumerable<(T First, U Second)> Zip<T, U>(this IEnumerable<T> l, IEnumerable<U> with) { using var b = with.GetEnumerator(); foreach (var x in l) { if (!b.MoveNext()) break; yield return (x, b.Current); } }
	public static IEnumerable<R> Join<T, U, K, R>(this IEnumerable<T> l, IEnumerable<U> with, Func<T, K> a, Func<U, K> b, Func<T, U, R> f) { var all = with.ToList(); foreach (var x in l) { K k = a(x); foreach (var y in all) if (Comparer.Same(k, b(y))) yield return f(x, y); } }
	public static IEnumerable<R> GroupJoin<T, U, K, R>(this IEnumerable<T> l, IEnumerable<U> with, Func<T, K> a, Func<U, K> b, Func<T, IEnumerable<U>, R> f) { var all = with.ToList(); foreach (var x in l) { K k = a(x); var its = new List<U>(); foreach (var y in all) if (Comparer.Same(k, b(y))) its.Add(y); yield return f(x, its); } }
	public static bool SequenceEqual<T>(this IEnumerable<T> l, IEnumerable<T> with) { using var b = with.GetEnumerator(); foreach (var x in l) if (!b.MoveNext() || !Comparer.Same(x, b.Current)) return false; return !b.MoveNext(); }
	public static T Aggregate<T>(this IEnumerable<T> l, Func<T, T, T> f) { bool any = false; T o = default; foreach (var x in l) { o = any ? f(o, x) : x; any = true; } if (!any) throw new InvalidOperationException("Aggregate: there is nothing in it"); return o; }
	public static IEnumerable<T> AsEnumerable<T>(this IEnumerable<T> l) { foreach (var x in l) yield return x; }
	public static Dictionary<K, V> ToDictionary<T, K, V>(this IEnumerable<T> l, Func<T, K> k, Func<T, V> v) { var o = new Dictionary<K, V>(); foreach (var x in l) o.Add(k(x), v(x)); return o; }
	public static Dictionary<K, T> ToDictionary<T, K>(this IEnumerable<T> l, Func<T, K> k) { var o = new Dictionary<K, T>(); foreach (var x in l) o.Add(k(x), x); return o; }
	public static HashSet<T> ToHashSet<T>(this IEnumerable<T> l) => new HashSet<T>(l);
	static List<Grouping<K, V>> Groups<T, K, V>(IEnumerable<T> l, Func<T, K> f, Func<T, V> v)
	{
		var o = new List<Grouping<K, V>>();
		foreach (var x in l)
		{
			K k = f(x);
			Grouping<K, V> g = null;
			foreach (var y in o) if (Comparer.Same(y.Key, k)) { g = y; break; }
			if (g == null) { g = new Grouping<K, V>(k); o.Add(g); }
			g.Items.Add(v(x));
		}
		return o;
	}
	public static IEnumerable<Grouping<K, T>> GroupBy<T, K>(this IEnumerable<T> l, Func<T, K> f) { foreach (var g in Groups(l, f, x => x)) yield return g; }
	public static IEnumerable<Grouping<K, V>> GroupBy<T, K, V>(this IEnumerable<T> l, Func<T, K> f, Func<T, V> v) { foreach (var g in Groups(l, f, v)) yield return g; }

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
	public static IEnumerable<T> OrderBy<T, K>(this IEnumerable<T> l, Func<T, K> f) { foreach (var x in Sorted(l, f, 1)) yield return x; }
	public static IEnumerable<T> OrderByDescending<T, K>(this IEnumerable<T> l, Func<T, K> f) { foreach (var x in Sorted(l, f, -1)) yield return x; }
	public static IEnumerable<T> Order<T>(this IEnumerable<T> l) { foreach (var x in Sorted(l, x => x, 1)) yield return x; }
	public static IEnumerable<T> OrderDescending<T>(this IEnumerable<T> l) { foreach (var x in Sorted(l, x => x, -1)) yield return x; }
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
	public static List<T> FindAll<T>(this List<T> l, Func<T, bool> f) => l.Where(f).ToList();
	public static int FindIndex<T>(this List<T> l, Func<T, bool> f) { for (int i = 0; i < l.Count; i++) if (f(l[i])) return i; return -1; }
	public static bool Exists<T>(this List<T> l, Func<T, bool> f) => l.Any(f);
	public static bool TrueForAll<T>(this List<T> l, Func<T, bool> f) => l.All(f);
	public static List<R> ConvertAll<T, R>(this List<T> l, Func<T, R> f) => l.Select(f).ToList();
	public static void ForEach<T>(this List<T> l, Action<T> f) { foreach (var x in l) f(x); }
	public static int RemoveAll<T>(this List<T> l, Func<T, bool> f) { int n = 0; for (int i = 0; i < l.Count; i++) if (f(l[i])) n++; else l[i - n] = l[i]; l.RemoveRange(l.Count - n, n); return n; }
	public static void RemoveRange<T>(this List<T> l, int at, int n) { while (n-- > 0) l.RemoveAt(at + n); }
	public static List<T> GetRange<T>(this List<T> l, int at, int n) => l.Skip(at).Take(n).ToList();
	public static V GetValueOrDefault<K, V>(this Dictionary<K, V> d, K k, V none) { if (d.TryGetValue(k, out var v)) return v; return none; }
	public static List<K> KeysOf<K, V>(this Dictionary<K, V> d) { var o = new List<K>(); foreach (var p in d) o.Add(p.Key); return o; }
	public static Dictionary<K, V> CopyOf<K, V>(this Dictionary<K, V> d) { var o = new Dictionary<K, V>(); foreach (var p in d) o[p.Key] = p.Value; return o; }
	// for what is compared by what is in it: structs, tuples, classes with an Equals
	public static int IndexOf<T>(this IEnumerable<T> l, T x) { int i = 0; foreach (var y in l) { if (Comparer.Same(y, x)) return i; i++; } return -1; }
	public static bool Contains<T>(this IEnumerable<T> l, T x) => l.IndexOf(x) >= 0;
	public static bool Remove<T>(this List<T> l, T x) { int i = l.IndexOf(x); if (i < 0) return false; l.RemoveAt(i); return true; }
	public static bool ContainsValue<K, V>(this Dictionary<K, V> d, V v) => d.Values.Contains(v);
}
