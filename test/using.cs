global using System;
using System.Net.Http;
using System.Text;
using static System.Math;
using static Paint;
using Row = System.Collections.Generic.List<string>;
using Web = System.Net.Http;

enum Paint { Matt, Shiny }
class Door : IDisposable
{
	string n;
	public Door(string name, bool stuck = false) { if (stuck) throw new Exception(name + " is stuck"); n = name; Console.WriteLine("open " + n); }
	public string Look() => "through " + n;
	public void Dispose() { Console.WriteLine("shut " + n); }
}
class Slow : IAsyncDisposable { public async Task DisposeAsync() { await Task.Delay(20); Console.WriteLine("shut slowly"); } }
class Loose { public void Dispose() { Console.WriteLine("loose shut"); } }

int Early(int n) { using (var d = new Door("e")) { if (n > 0) return n * 2; } return 0; }
string Late() { using var a = new Door("a"); using Door b = new Door("b"); return a.Look() + b.Look(); }

void form1_load(Form form)
{
	using (Door d = new Door("one")) Console.WriteLine(d.Look()); // open one
	Console.WriteLine("-"); // through one
	Console.WriteLine("-"); // shut one
	Console.WriteLine("-"); // -
}
async void button1_click(Control sender)
{
	Console.WriteLine(Early(4) + " " + Early(0));
	Console.WriteLine(Late());
	using (Door x = new Door("x"), y = new Door("y")) { }
	using (new Door("nameless")) using (var z = new Door("inner")) Console.WriteLine("both");
	using (Door none = null) Console.WriteLine("null is fine");
	foreach (var w in new[] { "l1", "l2", "l3" }) { using var d = new Door(w); if (w == "l1") continue; if (w == "l2") break; }
	try { using (var d = new Door("t")) { using var s = new Door("s", true); Console.WriteLine("never"); } } catch (Exception e) { Console.WriteLine(e.Message); }
	Action later = null;
	using (var d = new Door("kept")) { later = () => Console.WriteLine("later " + d.Look()); await Task.Delay(30); }
	later();
	await using (var s = new Slow()) Console.WriteLine("in slow");
	{ using var l = new Loose(); }
	switch (Early(1)) { case 2: { using var d = new Door("case"); break; } }
	Row r = new Row { "p", "q" };
	r.Add("r");
	Console.WriteLine(string.Join("", r) + Max(3, 4) + " " + Round(PI, 2) + " " + Shiny);
	var sb = new System.Text.StringBuilder("ab");
	sb.Append(1).Append('c').Append(2.5).Append(true).AppendLine("!").Append('-', 3).Insert(0, ">").Replace("ab", "AB");
	Console.WriteLine(sb + "|" + sb.Length); sb.Length = 3; sb.Remove(0, 1); Console.WriteLine($"{sb}{sb.Clear().Length}");
	Console.WriteLine($"{int.Parse("1F", System.Globalization.NumberStyles.HexNumber)} {int.TryParse("xyz", System.Globalization.NumberStyles.HexNumber, null, out int no)} {(1.5).ToString("F2", System.Globalization.CultureInfo.InvariantCulture)}");
	Console.WriteLine("HeLLo".StartsWith("hell", StringComparison.OrdinalIgnoreCase) + " " + "Ab".Equals("aB", StringComparison.OrdinalIgnoreCase) + " " + "Ab".Contains("b", StringComparison.Ordinal) + " " + string.Equals("a", "A") + " " + "\f\v".Length);
	string hi = "\ud83d", lo = "\udc33"; Console.WriteLine(hi + lo + (hi + lo).Length + Environment.NewLine.Length);

	var client = new Web.HttpClient { BaseAddress = new Uri("http://HERE/api/"), Timeout = TimeSpan.FromSeconds(1.2) };
	client.DefaultRequestHeaders.Add("X-One", "1"); client.DefaultRequestHeaders.Add("X-Two", "default"); client.DefaultRequestHeaders.Accept.Add(new MediaTypeWithQualityHeaderValue("application/json"));
	Console.WriteLine(await client.GetStringAsync("get"));
	using (var req = new HttpRequestMessage(new HttpMethod("PROPFIND"), "/root") { Content = new StringContent("héy", Encoding.UTF8, "text/x") })
	{
		req.Headers.Add("X-Two", "mine");
		using HttpResponseMessage res = await client.SendAsync(req);
		Console.WriteLine(await res.Content.ReadAsStringAsync());
	}
	var f = await client.PostAsync("form", new FormUrlEncodedContent(new Dictionary<string, string> { { "a b", "1&2" }, { "c", "" } })); Console.WriteLine(await f.Content.ReadAsStringAsync());
	Console.WriteLine(await (await client.PostAsync("nothing", null)).Content.ReadAsStringAsync());
	var missing = await client.GetAsync("404"); Console.WriteLine($"{(int)missing.StatusCode} {missing.StatusCode} {missing.IsSuccessStatusCode} {missing.ReasonPhrase} {missing.StatusCode == HttpStatusCode.NotFound}");
	try { missing.EnsureSuccessStatusCode(); } catch (HttpRequestException e) { Console.WriteLine(e.Message + " " + (int)e.StatusCode); }
	try { await client.GetStringAsync("slow"); } catch (TaskCanceledException e) { Console.WriteLine("late: " + e.Message); }
	try { await client.GetAsync("http://127.0.0.1:9/"); } catch (HttpRequestException e) { Console.WriteLine("not there: " + (e.Message.Length > 5)); }
	try { client.DefaultRequestHeaders.Add("X", "a\nEvil: 1"); } catch (FormatException) { Console.WriteLine("one line only"); }
	var t = new TaskCompletionSource<int>(); After(t); Console.WriteLine(await t.Task + " " + t.TrySetResult(8));
	client.Dispose(); try { await client.GetAsync("get"); } catch (ObjectDisposedException) { Console.WriteLine("closed"); }
	Console.WriteLine("end");
}
async void After(TaskCompletionSource<int> t) { await Task.Delay(20); t.SetResult(7); }
