import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Cell, Line, LineChart, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api, download, getToken, login, logout } from "./api";

const COLORS = ["#3b82f6", "#14b8a6", "#8b5cf6", "#f59e0b", "#ec4899", "#64748b"];
const money = (n: number) => "₹" + Number(n).toLocaleString("en-IN", { maximumFractionDigits: 2 });
const iso = (d: Date) => d.toISOString().slice(0, 10);

function range(k: string): [string, string] {
  const t = new Date(), y = t.getFullYear(), m = t.getMonth();
  const f = (a: number, b: number) => [iso(new Date(Date.UTC(y, a, 1))), iso(new Date(Date.UTC(y, b + 1, 0)))] as [string, string];
  if (k === "last") return f(m - 1, m - 1);
  if (k === "3m") return f(m - 2, m);
  if (k === "6m") return f(m - 5, m);
  if (k === "year") return f(0, 11);
  if (k === "prev") return [`${y - 1}-01-01`, `${y - 1}-12-31`];
  return f(m, m);
}

function Login({ onDone }: { onDone: () => void }) {
  const [email, setEmail] = useState(""), [pw, setPw] = useState(""), [msg, setMsg] = useState(""), [busy, setBusy] = useState(false);
  const go = async () => {
    setBusy(true); setMsg("");
    try { await login(email, pw); localStorage.setItem("ios_email", email); onDone(); }
    catch (x: any) { setMsg(x.message); } finally { setBusy(false); }
  };
  return (<main style={{ maxWidth: 380, margin: "10vh auto" }}><div className="card"><h2>INCOME OS</h2>
    <input placeholder="Email" value={email} onChange={e => setEmail(e.target.value)} />
    <input type="password" placeholder="Password" value={pw} onChange={e => setPw(e.target.value)} onKeyDown={e => e.key === "Enter" && go()} />
    <button className="p" disabled={busy} onClick={go}>{busy ? "Signing in…" : "Sign in"}</button>
    <p className="err">{msg}</p></div></main>);
}

function Dashboard() {
  const [k, setK] = useState("year"), [custom, setCustom] = useState<[string, string]>(["", ""]);
  const [d, setD] = useState<any>(null), [err, setErr] = useState(""), [loading, setLoading] = useState(true);
  useEffect(() => {
    const [s, e] = k === "custom" ? custom : range(k);
    if (!s || !e) return;
    setLoading(true); setErr("");
    api(`/api/analytics?start=${s}&end=${e}`).then(setD).catch(x => setErr(x.message)).finally(() => setLoading(false));
  }, [k, custom]);
  const months = (d?.monthly || []).map((m: any) => ({ ...m, total: Number(m.total) }));
  const kpi = (l: string, v: string) => <div className="card kpi"><small>{l}</small><b>{v}</b></div>;
  return (<>
    <div className="row" style={{ marginBottom: 14 }}>
      <select value={k} onChange={e => setK(e.target.value)}>
        <option value="month">This Month</option><option value="last">Last Month</option><option value="3m">Last 3 Months</option>
        <option value="6m">Last 6 Months</option><option value="year">This Year</option><option value="prev">Previous Year</option><option value="custom">Custom Range</option></select>
      {k === "custom" && <><input type="date" onChange={e => setCustom([e.target.value, custom[1]])} /><input type="date" onChange={e => setCustom([custom[0], e.target.value])} /></>}
    </div>
    {loading && <p>Loading…</p>}{err && <p className="err">{err}</p>}
    {d && <><div className="grid">
      {kpi("Total Earnings", money(d.total))}{kpi("Average Monthly (incl. zero months)", money(d.average_monthly))}
      {kpi("Highest Month", d.highest_month ? `${d.highest_month.month} · ${money(d.highest_month.total)}` : "—")}
      {kpi("Lowest Month", d.lowest_month ? `${d.lowest_month.month} · ${money(d.lowest_month.total)}` : "—")}
      {kpi("Top Source", d.top_source ? `${d.top_source.name} (${d.top_source.percentage.toFixed(1)}%)` : "—")}{kpi("Transactions", String(d.count))}</div>
      <div className="card"><h3>Monthly Earnings</h3><ResponsiveContainer width="100%" height={240}><BarChart data={months}><CartesianGrid stroke="#1f3263" /><XAxis dataKey="month" stroke="#8fa3c8" /><YAxis stroke="#8fa3c8" /><Tooltip /><Bar dataKey="total" fill="#3b82f6" radius={[4, 4, 0, 0]} /></BarChart></ResponsiveContainer></div>
      <div className="card"><h3>Monthly Trend</h3><ResponsiveContainer width="100%" height={220}><LineChart data={months}><CartesianGrid stroke="#1f3263" /><XAxis dataKey="month" stroke="#8fa3c8" /><YAxis stroke="#8fa3c8" /><Tooltip /><Line dataKey="total" stroke="#14b8a6" strokeWidth={2} /></LineChart></ResponsiveContainer></div>
      <div className="card"><h3>Source Distribution</h3><ResponsiveContainer width="100%" height={240}><PieChart><Pie data={d.sources.map((s: any) => ({ name: s.name, value: Number(s.total) }))} dataKey="value" nameKey="name" innerRadius={60} outerRadius={95}>{d.sources.map((_: any, i: number) => <Cell key={i} fill={COLORS[i % 6]} />)}</Pie><Tooltip /></PieChart></ResponsiveContainer></div>
      <div className="card"><h3>Yearly Comparison</h3><ResponsiveContainer width="100%" height={220}><BarChart data={d.yearly.map((y: any) => ({ ...y, total: Number(y.total) }))}><XAxis dataKey="year" stroke="#8fa3c8" /><YAxis stroke="#8fa3c8" /><Tooltip /><Bar dataKey="total" fill="#14b8a6" /></BarChart></ResponsiveContainer></div></>}
  </>);
}

function AddIncome({ sources, done }: { sources: any[]; done: () => void }) {
  const [f, setF] = useState({ income_source_id: "", amount: "", transaction_date: iso(new Date()), description: "", notes: "" });
  const [msg, setMsg] = useState(""), [err, setErr] = useState(""), [busy, setBusy] = useState(false);
  const set = (k: string) => (e: any) => setF({ ...f, [k]: e.target.value });
  const submit = async () => {
    setMsg(""); setErr("");
    if (!f.income_source_id) return setErr("Choose a source");
    if (!(Number(f.amount) > 0)) return setErr("Amount must be positive");
    if (!f.description.trim()) return setErr("Description is required");
    setBusy(true);
    try { await api("/api/transactions", { method: "POST", body: JSON.stringify({ ...f, notes: f.notes || null }) }); setMsg("Saved ✓"); setF({ ...f, amount: "", description: "", notes: "" }); done(); }
    catch (x: any) { setErr(x.message); } finally { setBusy(false); }
  };
  return (<div className="card" style={{ maxWidth: 520 }}><h3>Add Income</h3>
    <label>Source<select value={f.income_source_id} onChange={set("income_source_id")}><option value="">Select…</option>{sources.filter(s => s.is_active).map(s => <option key={s.id} value={s.id}>{s.name}</option>)}</select></label>
    <label>Amount<input type="number" step="0.01" min="0" value={f.amount} onChange={set("amount")} /></label>
    <label>Date<input type="date" value={f.transaction_date} onChange={set("transaction_date")} /></label>
    <label>Description<input value={f.description} onChange={set("description")} /></label>
    <label>Notes<textarea value={f.notes} onChange={set("notes")} /></label>
    <button className="p" disabled={busy} onClick={submit}>{busy ? "Saving…" : "Save"}</button>
    <p className="ok">{msg}</p><p className="err">{err}</p></div>);
}

function Sources({ sources, reload }: { sources: any[]; reload: () => void }) {
  const [name, setName] = useState(""), [desc, setDesc] = useState("");
  const add = async () => { if (!name.trim()) return; await api("/api/sources", { method: "POST", body: JSON.stringify({ name, description: desc || null }) }); setName(""); setDesc(""); reload(); };
  const upd = (s: any, patch: any) => api(`/api/sources/${s.id}`, { method: "PUT", body: JSON.stringify({ name: s.name, description: s.description, is_active: s.is_active, ...patch }) }).then(reload);
  return (<div className="card"><h3>Income Sources</h3>
    <div className="row"><input placeholder="Name" value={name} onChange={e => setName(e.target.value)} /><input placeholder="Description" value={desc} onChange={e => setDesc(e.target.value)} /><button className="p" onClick={add}>Add</button></div>
    <table><tbody>{sources.map(s => <tr key={s.id}><td><input defaultValue={s.name} onBlur={e => e.target.value !== s.name && upd(s, { name: e.target.value })} /></td>
      <td>{s.description}</td><td><button className="p" onClick={() => upd(s, { is_active: !s.is_active })}>{s.is_active ? "Deactivate" : "Activate"}</button></td></tr>)}</tbody></table>
    <p style={{ color: "var(--mut)" }}>Deactivating a source never deletes its transactions.</p></div>);
}

function History({ sources, tick }: { sources: any[]; tick: number }) {
  const [q, setQ] = useState(""), [src, setSrc] = useState(""), [sort, setSort] = useState("date_desc"), [page, setPage] = useState(1), [data, setData] = useState<any>({ items: [], total: 0 }), [err, setErr] = useState("");
  const load = () => api(`/api/transactions?q=${encodeURIComponent(q)}&sort=${sort}&page=${page}&size=15${src ? `&source_id=${src}` : ""}`).then(setData).catch(x => setErr(x.message));
  useEffect(() => { load(); }, [q, src, sort, page, tick]);
  const name = (id: string) => sources.find(s => s.id === id)?.name || "";
  const del = async (t: any) => { if (confirm(`Permanently delete ${money(t.amount)} "${t.description}"? This cannot be undone.`)) { await api(`/api/transactions/${t.id}?confirm=true`, { method: "DELETE" }); load(); } };
  const edit = async (t: any) => { const v = prompt("New amount", t.amount); if (v && Number(v) > 0) { await api(`/api/transactions/${t.id}`, { method: "PUT", body: JSON.stringify({ ...t, amount: v }) }); load(); } };
  return (<div className="card"><h3>Transactions ({data.total})</h3>
    <div className="row"><input placeholder="Search…" value={q} onChange={e => { setQ(e.target.value); setPage(1); }} />
      <select value={src} onChange={e => { setSrc(e.target.value); setPage(1); }}><option value="">All sources</option>{sources.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}</select>
      <select value={sort} onChange={e => setSort(e.target.value)}><option value="date_desc">Newest</option><option value="date_asc">Oldest</option><option value="amount_desc">Amount ↓</option><option value="amount_asc">Amount ↑</option></select></div>
    {err && <p className="err">{err}</p>}
    <table><thead><tr><th>Date</th><th>Source</th><th>Description</th><th>Amount</th><th /></tr></thead><tbody>
      {data.items.map((t: any) => <tr key={t.id}><td>{t.transaction_date}</td><td>{name(t.income_source_id)}</td><td>{t.description}</td><td>{money(t.amount)}</td>
        <td><button onClick={() => edit(t)}>Edit</button> <button onClick={() => del(t)}>Delete</button></td></tr>)}</tbody></table>
    <div className="row" style={{ marginTop: 10 }}><button disabled={page < 2} onClick={() => setPage(page - 1)}>Prev</button><span>Page {page}</span><button disabled={page * 15 >= data.total} onClick={() => setPage(page + 1)}>Next</button></div></div>);
}

function Settings({ email }: { email: string }) {
  return (<div className="card"><h3>Backup & Settings</h3><p>Signed in as {email}</p>
    <div className="row"><button className="p" onClick={() => download("csv")}>Export CSV (Excel-compatible)</button><button className="p" onClick={() => download("json")}>Export JSON</button></div>
    <p style={{ color: "var(--mut)" }}>Export regularly. Free Supabase has no automatic backups — see docs/backup-recovery.md.</p></div>);
}

export default function App() {
  const [authed, setAuthed] = useState(!!getToken()), [tab, setTab] = useState("Dashboard"), [sources, setSources] = useState<any[]>([]), [tick, setTick] = useState(0);
  const loadSources = () => api("/api/sources").then(setSources).catch(() => {});
  useEffect(() => { if (authed) loadSources(); }, [authed]);
  if (!authed) return <Login onDone={() => setAuthed(true)} />;
  return (<div className="layout"><aside><h1>INCOME OS</h1>
    {["Dashboard", "Add Income", "Sources", "History", "Settings"].map(t => <button key={t} className={tab === t ? "on" : ""} onClick={() => setTab(t)}>{t}</button>)}
    <button onClick={() => { logout(); setAuthed(false); }}>Log out</button></aside>
    <main>{tab === "Dashboard" && <Dashboard key={tick} />}{tab === "Add Income" && <AddIncome sources={sources} done={() => setTick(tick + 1)} />}
      {tab === "Sources" && <Sources sources={sources} reload={loadSources} />}{tab === "History" && <History sources={sources} tick={tick} />}{tab === "Settings" && <Settings email={localStorage.getItem("ios_email") || ""} />}</main></div>);
}
