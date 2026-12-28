class Player
{
	public string Name = "p"; List<string> log = new List<string>();
	public Func<string, string> Look = s => "<" + s + ">";
	public async Task<string> Load(string what)
	{
		string kept = "kept " + what; var parts = new List<string> { what };
		for (int i = 0; i < 5; i++) { await Task.Delay(5); parts.Add(kept + i); for (int k = 0; k < 200; k++) log.Add("noise" + k); log.Clear(); }
		return Look(string.Join("|", parts.Skip(4))) + Name;
	}
	public void Say(Action<string> to) { to(Name + log.Count); }
	public Action Later() { int n = 0; return () => { n++; Name = "later" + n; }; }
}
int score = 3;
int Best(int a) => a + score;
string Title2 { get; set; } = "start";
void form1_load(Form form) { form2.Hello("from 1"); Console.WriteLine(form2.count); form2.count = 9; Console.WriteLine(form2.count + form2.Twice(4)); }
async void button1_click(Control sender)
{
	var p = new Player(); var many = new List<Task<string>>();
	for (int i = 0; i < 20; i++) many.Add(p.Load("t" + i));
	var got = await Task.WhenAll(many.ToArray());
	Console.WriteLine(got.Length + got[19]);
	var a = p.Later(); a(); a(); p.Say(s => Console.WriteLine(s)); p.Say(Console.WriteLine);
	RunCommand("echo x", (ok, text) => Console.WriteLine(p.Name + text.Trim() + ok));
	await Task.Delay(100); Title2 += "ed"; Console.WriteLine(Title2);
	try { await Deep(30); } catch (Exception e) when (e is InvalidOperationException) { Console.WriteLine("deep " + e.Message); }
	int zero = 0;
	Console.WriteLine("now it falls");
	await Task.Delay(10);
	Fall(zero);
}
async Task Deep(int n) { if (n == 0) throw new InvalidOperationException("bottom"); await Task.Yield(); await Deep(n - 1); }
void Fall(int z)
{
	if (z == 0)
		throw new ArgumentException("nobody wants me");
}
