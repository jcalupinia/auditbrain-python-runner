// Resolución de la URL base del backend (ver frontend/src/api.js). FALLA
// CERRADO: ante un hostname no reconocido, NO asume producción (null).
//  1) Preview de Render (auditbrain-{frontend,clientes}-pr-<n>): deriva el
//     backend del MISMO preview.
//  2) Host de PRODUCCIÓN/DEV conocido (lista blanca): VITE_API_BASE o prod.
//  3) Otro host (p. ej. preview con patrón cambiado): null => se bloquean las
//     llamadas y se avisa; NUNCA se cae a producción.
const PROD_DEV_HOSTS = [
  "consola.audit-ia.ec",
  "clientes.audit-ia.ec",
  "auditbrain-frontend.onrender.com",
  "auditbrain-clientes.onrender.com",
  "localhost",
  "127.0.0.1",
  "",
];

function resolveApiBase() {
  const host =
    typeof window !== "undefined" && window.location
      ? window.location.hostname
      : "";
  const m = host.match(
    /^auditbrain-(?:frontend|clientes)-pr-(\d+)\.onrender\.com$/
  );
  if (m) return `https://auditbrain-python-runner-pr-${m[1]}.onrender.com`;
  if (PROD_DEV_HOSTS.includes(host)) {
    return (
      import.meta.env.VITE_API_BASE ||
      "https://auditbrain-python-runner.onrender.com"
    );
  }
  if (typeof console !== "undefined") {
    console.error(
      `AUDIT-IA: entorno no reconocido (host "${host}"). Por seguridad no se ` +
        `contactará ningún backend. Verifique la URL del preview o VITE_API_BASE.`
    );
  }
  return null;
}

const _resolved = resolveApiBase();
export const API_UNRESOLVED = _resolved === null;
// En fail-closed queda "" (mismo origen, sin backend), nunca producción.
const BASE = _resolved || "";
export const API_BASE = BASE;

// Lanza un error claro en fail-closed (no contacta ningún backend).
function _assertResolved() {
  if (API_UNRESOLVED) {
    throw new Error(
      "Entorno no reconocido: por seguridad no se contactará ningún backend " +
        "(fail-closed). Verifique la URL o VITE_API_BASE."
    );
  }
}

let _token = localStorage.getItem("ab_client_token") || null;

export function setToken(t) {
  _token = t;
  if (t) localStorage.setItem("ab_client_token", t);
  else localStorage.removeItem("ab_client_token");
}

export function getToken() {
  return _token;
}

async function request(path, opts = {}) {
  _assertResolved();
  const headers = { ...(opts.headers || {}) };
  if (_token) headers["Authorization"] = `Bearer ${_token}`;
  const resp = await fetch(`${BASE}/api/v1${path}`, {
    ...opts,
    headers,
    credentials: "include", // crítico para cookie device_id
  });
  let body = null;
  try { body = await resp.json(); } catch { /* ignore */ }
  if (!resp.ok) {
    const err = new Error(body?.detail?.message || body?.detail || `HTTP ${resp.status}`);
    err.status = resp.status;
    err.code = body?.detail?.code;
    err.body = body;
    throw err;
  }
  return body;
}

export async function login(email, password) {
  // ATENCIÓN: usamos URLSearchParams (NO FormData) para que los caracteres
  // especiales del email (en particular ``+`` en aliases tipo
  // ``jcalupinia+cliente@dominio.ec``) se codifiquen como ``%2B`` y no
  // como espacio. OAuth2PasswordRequestForm de FastAPI espera
  // ``application/x-www-form-urlencoded`` y aplica decodificación URL
  // estricta: el ``+`` literal se decodifica como espacio, lo que rompe
  // el login para emails con alias y devuelve 401 "Credenciales incorrectas".
  _assertResolved();
  const body = new URLSearchParams();
  body.append("username", email);
  body.append("password", password);
  const r = await fetch(`${BASE}/api/v1/client/auth/login`, {
    method: "POST",
    body,
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    credentials: "include",
  });
  const respBody = await r.json();
  if (!r.ok) {
    const err = new Error(respBody?.detail?.message || respBody?.detail || `HTTP ${r.status}`);
    err.status = r.status; err.code = respBody?.detail?.code; throw err;
  }
  setToken(respBody.access_token);
  return respBody;
}

export async function logout() {
  try { await request("/client/auth/logout", { method: "POST" }); }
  finally { setToken(null); }
}

export const me = () => request("/client/auth/me");
export const changePassword = (old_password, new_password) =>
  request("/client/auth/change-password", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ old_password, new_password }),
  });
export const getCatalog = () => request("/client/catalog");
export const listJobs = (status = null, limit = 20) => {
  const qs = new URLSearchParams();
  if (status) qs.set("status", status);
  qs.set("limit", limit);
  return request(`/client/tools/jobs?${qs}`);
};
export const getJob = (jobId) => request(`/client/tools/jobs/${jobId}`);
export const createJob = async (toolCode, fileMap) => {
  // fileMap: { slotName: File or [File, ...] }
  const fd = new FormData();
  for (const [slot, val] of Object.entries(fileMap)) {
    const arr = Array.isArray(val) ? val : [val];
    for (const f of arr) fd.append(slot, f);
  }
  return request(`/client/tools/${toolCode}/jobs`, { method: "POST", body: fd });
};
export async function downloadJob(jobId, filename = null) {
  const resp = await fetch(`${BASE}/api/v1/client/tools/jobs/${jobId}/download`, {
    headers: _token ? { Authorization: `Bearer ${_token}` } : {},
    credentials: "include",
  });
  if (!resp.ok) {
    let detail = null;
    try { detail = (await resp.json())?.detail; } catch {}
    const msg = typeof detail === "string" ? detail
              : detail?.message || `HTTP ${resp.status}`;
    const err = new Error(msg);
    err.status = resp.status;
    err.code = detail?.code;
    throw err;
  }
  const blob = await resp.blob();
  // Try to read filename from Content-Disposition
  const cd = resp.headers.get("content-disposition") || "";
  const m = cd.match(/filename="?([^"]+)"?/);
  const finalName = filename || (m ? m[1] : `job-${jobId}.bin`);
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = finalName;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export async function downloadJobArtifact(jobId, name) {
  const resp = await fetch(
    `${BASE}/api/v1/client/tools/jobs/${jobId}/artifacts/${encodeURIComponent(name)}`,
    { headers: _token ? { Authorization: `Bearer ${_token}` } : {}, credentials: "include" }
  );
  if (!resp.ok) {
    let detail = null;
    try { detail = (await resp.json())?.detail; } catch {}
    const msg = typeof detail === "string" ? detail : detail?.message || `HTTP ${resp.status}`;
    const err = new Error(msg); err.status = resp.status; throw err;
  }
  const blob = await resp.blob();
  const cd = resp.headers.get("content-disposition") || "";
  const m = cd.match(/filename="?([^"]+)"?/);
  const finalName = m ? m[1] : name;
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url; a.download = finalName;
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export async function getJobArtifactJson(jobId, name) {
  const resp = await fetch(
    `${BASE}/api/v1/client/tools/jobs/${jobId}/artifacts/${encodeURIComponent(name)}`,
    { headers: _token ? { Authorization: `Bearer ${_token}` } : {}, credentials: "include" }
  );
  if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
  return resp.json();
}

// Validador de coherencia SRI (chequeo previo al ICT). Sube F-101 (1) y los
// F-103/F-104 mensuales; devuelve el reporte de cruces (no genera el ICT).
export const validarCoherenciaSri = (f101, f103List = [], f104List = []) => {
  const fd = new FormData();
  fd.append("f101", f101);
  for (const f of f103List) fd.append("f103", f);
  for (const f of f104List) fd.append("f104", f);
  return request(`/client/validador-sri/coherencia`, { method: "POST", body: fd });
};

// Asistente Virtual IA de una herramienta (chat). Stateless: el frontend manda
// el historial completo cada turno. messages = [{role:"user"|"assistant", content}].
export const toolAssistant = (toolCode, messages) =>
  request(`/client/tools/${toolCode}/assistant`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ messages }),
  });

// Plan de cuentas oficial (Super Cías + SRI) para los selectores del editor.
export const getFlujoCatalogos = () => request(`/client/tools/flujo/catalogos`);

// Recalcula toda la Herramienta Flujo de Efectivo con balanzas editadas.
// Devuelve los previews frescos (todas las secciones) — reusa los motores
// validados del backend (no duplica lógica en el navegador).
export const recalcularFlujo = (jobId, balAnt, balAct) =>
  request(`/client/tools/jobs/${jobId}/flujo/recalcular`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ bal_ant: balAnt, bal_act: balAct }),
  });

// --- Inscripción pública a eventos (charlas). Endpoint sin auth. ---
export async function registrarCharla(slug, payload) {
  const resp = await fetch(`${BASE}/api/v1/events/${slug}/registrations`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  let body = null;
  try { body = await resp.json(); } catch { /* ignore */ }
  if (!resp.ok) {
    const detail = body?.detail;
    const msg = typeof detail === "string" ? detail
      : detail?.message || "No se pudo completar la inscripción. Revisa los datos.";
    const err = new Error(msg);
    err.status = resp.status;
    throw err;
  }
  return body;
}
