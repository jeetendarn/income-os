const BASE = import.meta.env.VITE_API_URL ?? (import.meta.env.DEV ? "http://localhost:8000" : "");
export const getToken = () => localStorage.getItem("ios_token");
export const logout = () => localStorage.removeItem("ios_token");

export async function login(email: string, password: string) {
  const r = await fetch(BASE + "/api/login", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ email, password }) });
  if (!r.ok) throw new Error(r.status === 401 ? "Wrong email or password" : `Server error (${r.status}) — is the backend running?`);
  localStorage.setItem("ios_token", (await r.json()).token);
}

export async function api<T = any>(path: string, init: RequestInit = {}): Promise<T> {
  const res = await fetch(BASE + path, { ...init, headers: { "Content-Type": "application/json", Authorization: `Bearer ${getToken()}`, ...(init.headers || {}) } });
  if (res.status === 401) { logout(); location.reload(); }
  if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail?.toString() || `Request failed (${res.status})`);
  return res.status === 204 ? (undefined as T) : res.json();
}

export async function download(fmt: "csv" | "json") {
  const res = await fetch(`${BASE}/api/export/${fmt}`, { headers: { Authorization: `Bearer ${getToken()}` } });
  const url = URL.createObjectURL(await res.blob());
  Object.assign(document.createElement("a"), { href: url, download: `income-os.${fmt}` }).click();
  URL.revokeObjectURL(url);
}
