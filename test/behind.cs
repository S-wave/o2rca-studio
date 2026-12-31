int taps, ticks; bool stop; readonly object door = new object(); int both;
int Fib(int n) => n < 2 ? n : Fib(n - 1) + Fib(n - 2);
long Long(int n) { long s = 0; for (int i = 0; i < n; i++) { s += i % 7; if (stop) break; } return s; }
void AddUp(int n) { for (int i = 0; i < n; i++) lock (door) { int was = both; for (int k = 0; k < 20; k++) was += 0; both = was + 1; } }
void Endless(CancellationToken t) { while (true) { t.ThrowIfCancellationRequested(); ticks++; } }
async Task<string> Named(string n, int ms) { await Task.Delay(ms); return n; }
class Worker { public int Done; SemaphoreSlim door = new SemaphoreSlim(2); public int Most, Now; public async Task One(int i) { await door.WaitAsync(); try { Now++; Most = Math.Max(Most, Now); await Task.Delay(10); Done += i; Now--; } finally { door.Release(); } } }
async IAsyncEnumerable<string> Lines(string url, [EnumeratorCancellation] CancellationToken t = default)
{
	using var c = new HttpClient();
	using var q = new HttpRequestMessage(HttpMethod.Post, url) { Content = new StringContent("{}", Encoding.UTF8, "application/json") };
	using var r = await c.SendAsync(q, HttpCompletionOption.ResponseHeadersRead, t);
	r.EnsureSuccessStatusCode();
	using var s = await r.Content.ReadAsStreamAsync(t);
	using var reader = new StreamReader(s);
	while (await reader.ReadLineAsync(t) is string line) if (line.StartsWith("data: ")) yield return line.Substring(6);
}
void button1_click(Control c) { taps++; }
async void form1_load(object sender, EventArgs e)
{
	// ---- beside the window
	int waits = 0; var work = Task.Run(() => Fib(35)); while (!work.IsCompleted) { waits++; await Task.Delay(1); } Console.WriteLine($"{await work} {work.Result} {waits > 1}"); // 9227465 9227465 True
	await Task.Run(() => { for (int i = 0; i < 5; i++) ticks++; }); Console.WriteLine(ticks); // 5
	Console.WriteLine(await Task.Run(async () => { await Task.Delay(5); return "slept"; })); // slept
	await Task.Run(async () => { await Task.Delay(5); ticks = 0; }); Console.WriteLine(ticks); // 0
	try { await Task.Run(() => { int[] a = new int[2]; a[Fib(5)] = 1; }); } catch (IndexOutOfRangeException x) { Console.WriteLine("caught"); } // caught
	var many = Enumerable.Range(1, 4).Select(i => Task.Run(() => Fib(15 + i))).ToArray(); Console.WriteLine(string.Join(" ", await Task.WhenAll(many))); // 987 1597 2584 4181
	await Task.WhenAll(Task.Run(() => AddUp(3000)), Task.Run(() => AddUp(3000)), Task.Run(() => AddUp(3000))); Console.WriteLine(both); // 9000
	Console.WriteLine(Task.Run(() => Fib(20)).Result); // 6765
	var th = new Thread(() => { Thread.Sleep(5); stop = true; }); th.Start(); Console.WriteLine(await Task.Run(() => Long(2000000000)) > 0); th.Join(); // True
	Console.WriteLine(await Task.Run(() => string.Join(",", from i in Enumerable.Range(1, 2000) where Fib(10) == 55 && i % 500 == 0 select i))); // 500,1000,1500,2000
	var bar = new Progress<int>(p => ticks = p); await Task.Run(() => { for (int i = 1; i <= 10; i++) { Fib(12); ((IProgress<int>)bar).Report(i * 10); } }); Console.WriteLine(ticks); // 100
	await Task.Run(() => { this.Invoke((Action)(() => label1.Text = "from behind")); }); Console.WriteLine(label1.Text); // from behind
	// ---- calling off
	var cts = new CancellationTokenSource(); var end = Task.Run(() => Endless(cts.Token), cts.Token); await Task.Delay(20); cts.Cancel();
	try { await end; Console.WriteLine("no"); } catch (OperationCanceledException) { Console.WriteLine($"off {end.IsCanceled} {end.IsFaulted} {ticks > 1000}"); } // off True False True
	var soon = new CancellationTokenSource(15); var from = new Stopwatch(); from.Start(); try { await Task.Delay(5000, soon.Token); } catch (TaskCanceledException) { from.Stop(); Console.WriteLine(from.ElapsedMilliseconds < 500 && from.ElapsedMilliseconds >= 10); } // True
	using (var linked = CancellationTokenSource.CreateLinkedTokenSource(cts.Token, CancellationToken.None)) Console.WriteLine($"{linked.IsCancellationRequested} {CancellationToken.None.CanBeCanceled}"); // True False
	int told = 0; var c3 = new CancellationTokenSource(); using (c3.Token.Register(() => told++)) { } c3.Token.Register(() => told += 10); c3.Cancel(); c3.Cancel(); Console.WriteLine(told); // 10
	Console.WriteLine(await await Task.WhenAny(Named("slow", 300), Named("fast", 5))); // fast
	var w = Named("x", 400); Console.WriteLine(await Task.WhenAny(w, Task.Delay(5)) == w ? "in time" : "too late"); // too late
	var jobs = new Worker(); await Task.WhenAll(Enumerable.Range(1, 6).Select(i => jobs.One(i))); Console.WriteLine($"{jobs.Done} {jobs.Most}"); // 21 2
	// ---- what the server says, and word by word
	var http = new HttpClient(); var r = await http.GetAsync("http://HERE/heads");
	Console.WriteLine($"{r.Content.Headers.ContentType.MediaType} {r.Content.Headers.ContentType.CharSet} {r.Content.Headers.ContentLength} {r.Headers.Contains("x-left")} {r.Headers.GetValues("X-Left").First()} {r.Headers.TryGetValues("nope", out var none)} {r.Headers.RetryAfter.Delta.Value.TotalSeconds}"); // text/plain utf-8 5 True 41 False 7
	if (r.Headers.TryGetValues("Set-Thing", out IEnumerable<string> things)) Console.WriteLine(string.Join("|", things)); // a=1|b=2
	foreach (var h in r.Headers) if (h.Key.StartsWith("X")) Console.WriteLine($"{h.Key}: {string.Join(",", h.Value)}"); // X-Left: 41
	Console.WriteLine($"{(await r.Content.ReadAsByteArrayAsync()).Length} {await r.Content.ReadAsStringAsync()}"); // 5 a🐳
	string all = ""; int pieces = 0; var began = Stopwatch.StartNew(); double first = 0; await foreach (var x in Lines("http://HERE/stream")) { if (x == "[DONE]") break; if (first == 0) first = began.Elapsed.TotalSeconds; pieces++; all += x; } Console.WriteLine($"{all} {pieces} {first < .15} {began.ElapsedMilliseconds > 200}"); // {POST {}} word by wörd 🐳 5 True True
	var call = new CancellationTokenSource(); int got = 0; try { await foreach (var x in Lines("http://HERE/forever", call.Token)) if (++got == 3) call.Cancel(); } catch (OperationCanceledException) { Console.WriteLine($"cut {got}"); } // cut 3
	using (var s = await http.GetStreamAsync("http://HERE/big")) { var b = new byte[4096]; long sum = 0, len = 0; int n; while ((n = await s.ReadAsync(b, 0, b.Length)) > 0) { len += n; for (int i = 0; i < n; i++) sum += b[i]; } Console.WriteLine($"{len} {sum}"); } // 300000 38250000
	using (var rd = new StreamReader(await http.GetStreamAsync("http://HERE/stream"))) { int lines = 0; while (!rd.EndOfStream) { rd.ReadLine(); lines++; } Console.WriteLine(lines); } // 14
	try { using var bad = await http.GetAsync("http://HERE/broken", HttpCompletionOption.ResponseHeadersRead); await bad.Content.ReadAsStringAsync(); } catch (HttpRequestException) { Console.WriteLine("broke off"); } // broke off
	try { await http.GetStringAsync("http://HERE/slow", new CancellationTokenSource(30).Token); } catch (TaskCanceledException) { Console.WriteLine("too slow"); } // too slow
	http.Timeout = TimeSpan.FromMilliseconds(100); try { await http.GetAsync("http://HERE/slow", HttpCompletionOption.ResponseHeadersRead); } catch (TaskCanceledException) { Console.WriteLine("too slow"); } // too slow
	// ---- files and streams
	string at = Environment.GetEnvironmentVariable("TMPDIR") + "/cs-behind.txt"; using (var f = new StreamWriter(at)) { f.WriteLine("one"); f.Write(2); f.WriteLine(" zwö"); f.Write("three"); } using (var f = File.AppendText(at)) f.WriteLine("!");
	Console.WriteLine(string.Join("|", File.ReadAllLines(at)) + " " + File.ReadAllBytes(at).Length); // one|2 zwö|three! 18
	using (var f = new StreamReader(at)) Console.WriteLine($"{(char)f.Read()}{(char)f.Peek()} {f.ReadLine()} {f.ReadToEnd().Length} {f.EndOfStream} {f.ReadLine() == null}"); // on ne 13 True True
	var m = new MemoryStream(); m.Write(new byte[] { 1, 2, 255 }, 0, 3); m.Position = 1; Console.WriteLine($"{m.ReadByte()} {m.Length} {m.ToArray()[2]} {Encoding.UTF8.GetString(new byte[] { 0x68, 0x69 })} {Encoding.UTF8.GetBytes("é").Length}"); // 2 3 255 hi 2
	using (var sr = new StringReader("a\nb")) { string l; while ((l = sr.ReadLine()) != null) Console.Write(l + ";"); } Console.WriteLine(" .xx.".Trim(' ', '.')); // a;b;xx
	try { File.OpenRead("/nowhere/x"); } catch (FileNotFoundException x) { Console.WriteLine(x.Message); } // there is no file /nowhere/x
	Console.WriteLine("end"); // end
}
