import { useState, useEffect, useCallback, useRef } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import * as api from "./api.js";

/* Renderiza el contenido del asistente como Markdown (tablas, negritas,
   listas, encabezados). Los mensajes del usuario van como texto plano.
   remark-gfm habilita tablas y otras extensiones estilo GitHub. */
function MessageContent({ role, content }) {
  if (role === "user") {
    return <div className="cw-msg-content">{content}</div>;
  }
  return (
    <div className="cw-msg-content cw-markdown">
      <ReactMarkdown remarkPlugins={[remarkGfm]}>{content || ""}</ReactMarkdown>
    </div>
  );
}
import ToolCatalog from "./aud/ToolCatalog.jsx";
import TaxCatalog from "./tax/TaxCatalog.jsx";
import FinCatalog from "./fin/FinCatalog.jsx";
import CentroNIIF from "./aud/niif/CentroNIIF.jsx";

/* ---------------- Theme (Azul medio por defecto + selector de color) ---------------- */
const THEME_KEY = "ab_theme";
const THEMES = [
  { id: "navy",  label: "Azul medio", swatch: "#0a2342" },
  { id: "dark",  label: "Oscuro IA",  swatch: "#04060a" },
  { id: "light", label: "Blanco",     swatch: "#eef1f5" },
  { id: "slate", label: "Gris",       swatch: "#2b3038" },
];
function useTheme() {
  const [theme, setTheme] = useState(
    () => localStorage.getItem(THEME_KEY) || "navy"
  );
  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem(THEME_KEY, theme);
  }, [theme]);
  return [theme, setTheme];
}

/* ---------------- Marca / assets ----------------
   Si existen los archivos reales en frontend/public/assets/ se usan;
   si no, cae a un placeholder vectorial premium (nunca se ve roto). */
function AssetImg({ src, alt, className, fallback }) {
  const [failed, setFailed] = useState(false);
  if (failed || !src) return fallback || null;
  return (
    <img
      src={src}
      alt={alt}
      className={className}
      onError={() => setFailed(true)}
    />
  );
}

function BrandMark({ size = 34 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 40 40" aria-hidden="true">
      <rect x="2" y="2" width="36" height="36" rx="9" fill="none"
        stroke="var(--accent)" strokeWidth="2.5" />
      <path d="M11 28 L20 12 L29 28" fill="none" stroke="var(--accent)"
        strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />
      <line x1="15" y1="22" x2="25" y2="22" stroke="var(--accent)"
        strokeWidth="3" strokeLinecap="round" />
    </svg>
  );
}

function CorporateLogo() {
  return (
    <div className="cc-corp">
      <AssetImg
        src="/assets/logo-auditconsulting-group.png"
        alt="Audit Consulting Group"
        className="cc-corp-img"
        fallback={
          <>
            <BrandMark size={34} />
            <div className="cc-corp-txt">
              <span>AUDIT</span>
              <span>CONSULTING</span>
              <b>GROUP</b>
            </div>
          </>
        }
      />
    </div>
  );
}

/* ---------------- Login ---------------- */
function Login({ onLogged }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setErr("");
    setBusy(true);
    try {
      await api.login(email, password);
      onLogged();
    } catch (e2) {
      setErr(e2.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="login-wrap">
      <div className="login-aside">
        <div className="login-figure">
          <AssetImg
            src="/assets/ai-girl-figure.png"
            alt=""
            className="login-figure-img"
            fallback={<div className="figure-ph"><span>AUDIT</span><b>IA</b></div>}
          />
        </div>
      </div>
      <AssetImg
        src="/assets/logo-auditconsulting-group.png"
        alt="Audit Consulting Group"
        className="login-logo"
        fallback={null}
      />
      <form className="login-card" onSubmit={submit}>
        <div className="login-brand login-brand--logo">
          <img className="login-audit-ia" src="/assets/logo-audit-ia.png"
            alt="AUDIT-IA · Artificial Intelligence" />
          <div className="btag">Enterprise Intelligence OS</div>
        </div>
        <div className="login-sub">Acceso restringido · sesión con cuenta</div>
        <label>Email corporativo</label>
        <input type="email" value={email}
          onChange={(e) => setEmail(e.target.value)} required autoComplete="username" />
        <label>Contraseña</label>
        <input type="password" value={password}
          onChange={(e) => setPassword(e.target.value)} required autoComplete="current-password" />
        <button className="btn primary block" disabled={busy}>
          {busy ? "Autenticando…" : "Acceder al Command Center"}
        </button>
        {err && <div className="err">{err}</div>}
        <div className="login-foot">JWT · sandbox Tier 0 · API Key no expuesta</div>
      </form>
    </div>
  );
}

/* ---------------- Primitivas ---------------- */
function Panel({ title, meta, children, max }) {
  return (
    <section className="panel" style={max ? { maxWidth: max } : undefined}>
      {(title || meta) && (
        <header className="panel-h">
          <span className="panel-t">{title}</span>
          {meta && <span className="panel-m">{meta}</span>}
        </header>
      )}
      <div className="panel-b">{children}</div>
    </section>
  );
}

function ViewHead({ code, title, sub }) {
  return (
    <div className="view-head">
      <span className="view-code">{code}</span>
      <div>
        <h1>{title}</h1>
        <p>{sub}</p>
      </div>
    </div>
  );
}

function Metric({ label, value, state }) {
  return (
    <div className="metric">
      <div className="metric-l">{label}</div>
      <div className="metric-v">
        {state && <span className={`dot ${state}`} />}
        {value}
      </div>
    </div>
  );
}

/* ---------------- Panel de Tokens IA (sidebar derecho) ----------------
   Muestra el proveedor actual y enlaces directos a las páginas de
   facturación de cada proveedor LLM soportado. */
const LLM_PROVIDER_INFO = {
  local: {
    label: "Servidor IA local",
    free: true,
    rechargeUrl: "",
    note: "Privado · en tu servidor · sin coste por token",
  },
  anthropic: {
    label: "Anthropic · Claude",
    free: false,
    rechargeUrl: "https://console.anthropic.com/settings/billing",
    note: "De pago · top-up desde $5",
  },
  openai: {
    label: "OpenAI · GPT",
    free: false,
    rechargeUrl: "https://platform.openai.com/account/billing",
    note: "De pago · top-up desde $5",
  },
  gemini: {
    label: "Google · Gemini",
    free: true,
    rechargeUrl: "https://aistudio.google.com/apikey",
    note: "Gratis · ~1M tokens/día",
  },
  groq: {
    label: "Groq · Llama 3.3",
    free: true,
    rechargeUrl: "https://console.groq.com/keys",
    note: "Gratis · ~14k req/día",
  },
  openrouter: {
    label: "OpenRouter (multi)",
    free: false,
    rechargeUrl: "https://openrouter.ai/credits",
    note: "Hub · todos los modelos · top-up desde $5",
  },
};

function TokensPanel({ llm }) {
  const primary = llm?.primary;
  const configured = llm?.configured || [];
  const primaryInfo = primary ? LLM_PROVIDER_INFO[primary] : null;
  // Prueba en vivo del servidor de IA local: llama al endpoint autenticado
  // (lleva el JWT de la sesión) y muestra si el gateway local respondió.
  const [probando, setProbando] = useState(false);
  const [probe, setProbe] = useState(null);

  async function probarLocal() {
    setProbando(true);
    setProbe(null);
    try {
      const estado = await api.iaEstado();
      setProbe(estado.local || { ok: false, detalle: "Respuesta sin datos del servidor local." });
    } catch (e) {
      setProbe({ ok: false, detalle: e.message || String(e) });
    } finally {
      setProbando(false);
    }
  }

  return (
    <div className="cc-ctx-card">
      <div className="cc-ctx-h2">💳 Tokens IA</div>
      {primaryInfo ? (
        <ul className="cc-tips">
          <li>
            <b>Proveedor activo</b>
            <span>
              {primaryInfo.label}
              {primaryInfo.free ? " · gratis" : " · de pago"}
            </span>
          </li>
          <li>
            <b>Configurados</b>
            <span>{configured.join(", ") || "ninguno"}</span>
          </li>
        </ul>
      ) : (
        <ul className="cc-tips">
          <li>
            <b>Sin proveedor IA</b>
            <span>Configura una API key en Render.</span>
          </li>
        </ul>
      )}
      {primaryInfo && primaryInfo.rechargeUrl && (
        <a
          href={primaryInfo.rechargeUrl}
          target="_blank"
          rel="noopener noreferrer"
          className="btn primary block"
          style={{ marginTop: 10, textAlign: "center", textDecoration: "none" }}
        >
          {primaryInfo.free ? "Gestionar key" : "💳 Recargar tokens"}
        </a>
      )}
      <div
        style={{
          marginTop: 12,
          paddingTop: 10,
          borderTop: "1px solid var(--border, #334155)",
          fontSize: 12,
          color: "var(--muted, #94a3b8)",
        }}
      >
        <div style={{ marginBottom: 6 }}>Otros proveedores:</div>
        <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
          {Object.entries(LLM_PROVIDER_INFO)
            .filter(([key]) => key !== primary)
            .map(([key, info]) =>
              info.rechargeUrl ? (
                <a
                  key={key}
                  href={info.rechargeUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="link"
                  style={{ fontSize: 12 }}
                  title={info.note}
                >
                  {info.label} {info.free ? "(gratis)" : "↗"}
                </a>
              ) : (
                <span
                  key={key}
                  className="link"
                  style={{ fontSize: 12, cursor: "default" }}
                  title={info.note}
                >
                  {info.label} {info.free ? "(gratis)" : ""}
                </span>
              ),
            )}
        </div>
      </div>
      <div
        style={{
          marginTop: 12,
          paddingTop: 10,
          borderTop: "1px solid var(--border, #334155)",
        }}
      >
        <button
          type="button"
          className="btn block"
          disabled={probando}
          onClick={probarLocal}
          style={{ textAlign: "center" }}
        >
          {probando ? "Probando…" : "🔌 Probar servidor de IA local"}
        </button>
        {probe && (
          <div
            style={{
              marginTop: 8,
              fontSize: 12,
              color: probe.ok ? "#35C15E" : "#EF5A5E",
            }}
          >
            <b>{probe.ok ? "✓ Conectado" : "✕ No responde"}</b>
            {probe.ok && probe.latencia_ms != null && (
              <span style={{ color: "var(--muted, #94a3b8)" }}> · {probe.latencia_ms} ms</span>
            )}
            {probe.detalle && (
              <div style={{ marginTop: 4, color: "var(--muted, #94a3b8)" }}>{probe.detalle}</div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

/* ---------------- Paneles funcionales reales (lógica intacta) ---------------- */
function Dashboard({ user, health }) {
  const hp = health;
  const isAdmin = user.role === "admin";
  const ok = hp.state === "ok";
  return (
    <>
      <ViewHead code="DSH" title="Centro de Operaciones"
        sub="Estado consolidado de la plataforma AUDIT-IA." />
      {!isAdmin && (
        <div className="notice warn">
          Acceso limitado según rol. El rol <b>user</b> no incluye la
          administración de cuentas (crear usuarios de clientes y operadores).
        </div>
      )}
      <Panel title="Telemetría del sistema" meta={ok ? "LIVE" : "—"}>
        <div className="metrics">
          <Metric label="Núcleo backend"
            value={ok ? "Operativo" : hp.state === "bad" ? "No disponible" : "Comprobando…"}
            state={ok ? "ok" : hp.state === "bad" ? "bad" : "idle"} />
          <Metric label="PostgreSQL" value={ok ? "Activo" : "Desconocido"} state={ok ? "ok" : "idle"} />
          <Metric label="Versión API" value={hp.data?.version || "—"} state={ok ? "ok" : "idle"} />
          <Metric label="Capa de auth"
            value={hp.data?.auth_enabled ? "JWT + API Key" : "Abierta"} state="ok" />
          <Metric label="Motor de ejecución"
            value={isAdmin ? "Habilitado" : "Restringido"} state={isAdmin ? "ok" : "idle"} />
          <Metric label="Servicio documental" value="Integrado" state="ok" />
        </div>
      </Panel>
      <Panel title="Identidad de sesión">
        <div className="kv">
          <span className="k">Operador</span><span className="v">{user.email}</span>
          <span className="k">Rol</span><span className="v">{user.role}</span>
          <span className="k">Endpoint API</span><span className="v mono">{api.getApiBase()}</span>
        </div>
      </Panel>
    </>
  );
}

function Runner() {
  const [script, setScript] = useState("result = 2 + 2");
  const [out, setOut] = useState(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  async function run() {
    setErr(""); setOut(null); setBusy(true);
    try { setOut(await api.runPython(script)); }
    catch (e) { setErr(e.message); }
    finally { setBusy(false); }
  }
  return (
    <>
      <ViewHead code="RUN" title="Motor de Ejecución Python"
        sub="Ejecución server-side bajo sandbox Tier 0." />
      <div className="notice warn">
        Nodo restringido al rol <b>admin</b>. La API Key nunca sale al navegador.
      </div>
      <Panel title="Consola de ejecución" meta="PYTHON · TIER 0">
        <label>Script</label>
        <textarea value={script} onChange={(e) => setScript(e.target.value)} />
        <button className="btn primary" onClick={run} disabled={busy}>
          {busy ? "Ejecutando…" : "Ejecutar"}
        </button>
        {err && <div className="err">{err}</div>}
      </Panel>
      {out && (
        <Panel title="Resultado" meta="JSON">
          <pre>{JSON.stringify(out, null, 2)}</pre>
        </Panel>
      )}
    </>
  );
}

function Users() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState("user");
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);

  // Listas de gestión
  const [operators, setOperators] = useState([]);
  const [clients, setClients] = useState([]);
  const [selClient, setSelClient] = useState("");
  const [portalUsers, setPortalUsers] = useState([]);
  const [newPuEmail, setNewPuEmail] = useState("");
  const [reveal, setReveal] = useState(null); // { who, temp }
  const [listErr, setListErr] = useState("");
  // Asignar clave manual al resetear: { who, run } -> modal formulario
  const [pwAssign, setPwAssign] = useState(null);
  const [pwValue, setPwValue] = useState("");
  const [pwConfirm, setPwConfirm] = useState("");
  const [pwErr, setPwErr] = useState("");
  const [pwDone, setPwDone] = useState(null); // { who, pwd } -> modal confirmación

  // Carga masiva de clientes (licencias) + lista global de cuentas de portal
  const [bulkBusy, setBulkBusy] = useState(false);
  const [bulkRes, setBulkRes] = useState(null);
  const [allPortal, setAllPortal] = useState([]);
  const [puFilter, setPuFilter] = useState("");
  // Crear cliente individual (uno a uno)
  const [single, setSingle] = useState({ cliente: "", ruc: "", email: "", new_password: "" });
  const [singleBusy, setSingleBusy] = useState(false);

  // Panel de permisos de herramientas por cuenta
  const [permUser, setPermUser] = useState(null);   // { id, email, cliente }
  const [permCats, setPermCats] = useState([]);      // catálogo completo
  const [permSel, setPermSel] = useState(new Set()); // códigos activos
  const [permBusy, setPermBusy] = useState(false);
  const [permErr, setPermErr] = useState("");

  async function openPerms(u) {
    setPermErr(""); setPermUser(u); setPermSel(new Set()); setPermCats([]);
    try {
      const [cats, ent] = await Promise.all([
        api.getStaffTools(),
        api.getUserEntitlements(u.id),
      ]);
      setPermCats(cats);
      setPermSel(new Set(ent.enabled_tool_codes));
    } catch (e) { setPermErr(e.message); }
  }
  function togglePerm(code) {
    setPermSel((prev) => {
      const next = new Set(prev);
      if (next.has(code)) next.delete(code); else next.add(code);
      return next;
    });
  }
  async function savePerms() {
    setPermBusy(true); setPermErr("");
    try {
      await api.setUserEntitlements(permUser.id, Array.from(permSel));
      setPermUser(null);
    } catch (e) { setPermErr(e.message); }
    finally { setPermBusy(false); }
  }

  async function loadOperators() {
    try { setOperators(await api.listOperators()); } catch (e) { setListErr(e.message); }
  }
  async function loadClients() {
    try { setClients(await api.listClients()); } catch (e) { setListErr(e.message); }
  }
  async function loadPortalUsers(cid) {
    if (!cid) { setPortalUsers([]); return; }
    try { setPortalUsers(await api.listPortalUsers(cid)); } catch (e) { setListErr(e.message); }
  }
  async function loadAllPortal() {
    try { setAllPortal(await api.listAllPortalUsers()); } catch (e) { setListErr(e.message); }
  }
  useEffect(() => { loadOperators(); loadClients(); loadAllPortal(); }, []);
  useEffect(() => { loadPortalUsers(selClient); }, [selClient]);

  async function doBulkUpload(e) {
    e.preventDefault();
    const f = e.target.elements.bulkfile.files[0];
    if (!f) { setListErr("Selecciona el archivo Excel primero."); return; }
    setBulkBusy(true); setBulkRes(null); setListErr("");
    try {
      const res = await api.bulkUploadPortalUsers(f);
      setBulkRes(res);
      loadAllPortal();
    } catch (e2) { setListErr(e2.message); }
    finally { setBulkBusy(false); }
  }
  async function doCreateSingle(e) {
    e.preventDefault(); setListErr("");
    if (!single.email.trim()) { setListErr("El correo es obligatorio."); return; }
    setSingleBusy(true);
    try {
      const r = await api.createSinglePortalClient(single);
      setPwDone({ who: r.email, pwd: r.temp_password });
      setSingle({ cliente: "", ruc: "", email: "", new_password: "" });
      loadAllPortal();
    } catch (e2) { setListErr(e2.message); }
    finally { setSingleBusy(false); }
  }
  function downloadCredsCsv(creados) {
    const headers = ["Email", "Clave temporal", "Empresas", "RUC"];
    const esc = (v) => { const s = String(v ?? ""); return /[",\n;]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s; };
    const lines = [headers.join(",")];
    for (const c of creados) {
      lines.push([c.email, c.temp_password, (c.empresas || []).join(" / "), c.ruc].map(esc).join(","));
    }
    const blob = new Blob(["﻿" + lines.join("\r\n")], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url; a.download = "credenciales_clientes.csv";
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 30000);
  }
  // Abre el modal para que el admin escriba la nueva clave. `run(pwd)` ejecuta
  // el reset contra el endpoint correcto y devuelve { temp_password }.
  function askAssign(who, run) {
    setReveal(null); setListErr("");
    setPwValue(""); setPwConfirm(""); setPwErr("");
    setPwAssign({ who, run });
  }
  async function confirmAssign() {
    if (pwValue.length < 8) { setPwErr("La clave debe tener al menos 8 caracteres."); return; }
    if (pwValue !== pwConfirm) { setPwErr("Las claves no coinciden."); return; }
    try {
      const r = await pwAssign.run(pwValue);
      setPwDone({ who: pwAssign.who, pwd: r.temp_password });
      setPwAssign(null);
    } catch (e) { setPwErr(e.message); }
  }
  function resetGlobal(u) {
    askAssign(u.email, (pwd) => api.resetPortalUserById(u.id, pwd));
  }
  async function toggleGlobal(u) {
    const next = !u.is_active;
    if (!window.confirm(`¿${next ? "Habilitar" : "Deshabilitar"} a ${u.email}?`)) return;
    setListErr("");
    try { await api.setPortalUserActiveById(u.id, next); loadAllPortal(); }
    catch (e) { setListErr(e.message); }
  }
  async function deleteGlobal(u) {
    if (!window.confirm(`¿BORRAR definitivamente a ${u.email}?\nEsta acción es irreversible.`)) return;
    if (!window.confirm(`Confirma de nuevo: se eliminará ${u.email}.`)) return;
    setListErr("");
    try { await api.deletePortalUserById(u.id); loadAllPortal(); }
    catch (e) { setListErr(e.message); }
  }

  async function submit(e) {
    e.preventDefault(); setMsg(""); setErr(""); setBusy(true);
    try {
      const u = await api.createUser(email, password, role);
      setMsg(`Usuario creado: ${u.email} · rol ${u.role}`);
      setEmail(""); setPassword(""); setRole("user");
      loadOperators();
    } catch (e2) { setErr(e2.message); }
    finally { setBusy(false); }
  }

  function resetOperator(u) {
    askAssign(u.email, (pwd) => api.resetOperatorPassword(u.id, pwd));
  }
  function resetPortal(u) {
    askAssign(u.email, (pwd) => api.resetPortalUserPassword(selClient, u.id, pwd));
  }
  async function addPortalUser(e) {
    e.preventDefault(); setReveal(null); setListErr("");
    try {
      const r = await api.createPortalUser(selClient, newPuEmail);
      setReveal({ who: r.email, temp: r.temp_password });
      setNewPuEmail(""); loadPortalUsers(selClient);
    } catch (e2) { setListErr(e2.message); }
  }

  async function delOperator(u) {
    if (!window.confirm(`¿BORRAR definitivamente al operador ${u.email}?\nEsta acción es irreversible.`)) return;
    if (!window.confirm(`Confirma de nuevo: se eliminará ${u.email} y sus datos asociados.`)) return;
    setReveal(null); setListErr("");
    try { await api.deleteOperator(u.id); loadOperators(); }
    catch (e) { setListErr(e.message); }
  }
  async function delPortal(u) {
    if (!window.confirm(`¿BORRAR definitivamente al usuario ${u.email}?\nEsta acción es irreversible.`)) return;
    if (!window.confirm(`Confirma de nuevo: se eliminará ${u.email} y sus datos asociados.`)) return;
    setReveal(null); setListErr("");
    try { await api.deletePortalUser(selClient, u.id); loadPortalUsers(selClient); }
    catch (e) { setListErr(e.message); }
  }
  async function toggleOperator(u) {
    const next = !u.is_active;
    if (!window.confirm(`¿${next ? "Habilitar" : "Deshabilitar"} al operador ${u.email}?`)) return;
    setListErr("");
    try { await api.setOperatorActive(u.id, next); loadOperators(); }
    catch (e) { setListErr(e.message); }
  }
  async function togglePortal(u) {
    const next = !u.is_active;
    if (!window.confirm(`¿${next ? "Habilitar" : "Deshabilitar"} al usuario ${u.email}?`)) return;
    setListErr("");
    try { await api.setPortalUserActive(selClient, u.id, next); loadPortalUsers(selClient); }
    catch (e) { setListErr(e.message); }
  }

  const clientLabel = (c) => c.name ?? c.razon_social ?? c.nombre ?? `Cliente #${c.id}`;

  return (
    <>
      <ViewHead code="USR" title="Administración de Cuentas"
        sub="Operadores y usuarios de portal · alta y reseteo de claves. Solo administradores." />

      {permUser && (
        <Panel title={`🔐 Permisos · ${permUser.email}`} max={680}>
          <p className="muted" style={{ marginTop: 0 }}>
            Empresa: <b>{permUser.cliente}</b>. Marca las herramientas a las que
            esta cuenta puede acceder.
          </p>
          {permErr && <p style={{ color: "var(--danger)" }}>{permErr}</p>}
          {permCats.length === 0 && !permErr && <p className="muted">Cargando…</p>}
          {permCats.map((cat) => (
            <div key={cat.id} style={{ marginBottom: 14 }}>
              <div style={{ fontWeight: 600, margin: "8px 0 4px" }}>{cat.label}</div>
              {cat.tools.length === 0 ? (
                <p className="muted" style={{ margin: "2px 0 0 8px" }}>Sin herramientas aún.</p>
              ) : (
                cat.tools.map((t) => (
                  <label key={t.code} style={{ display: "flex", alignItems: "center",
                    gap: 8, padding: "4px 0 4px 8px" }}>
                    <input
                      type="checkbox"
                      checked={permSel.has(t.code)}
                      onChange={() => togglePerm(t.code)}
                    />
                    <span>{t.label}</span>
                  </label>
                ))
              )}
            </div>
          ))}
          <div style={{ display: "flex", gap: 8, marginTop: 12 }}>
            <button className="btn primary" onClick={savePerms} disabled={permBusy}>
              {permBusy ? "Guardando…" : "Guardar permisos"}
            </button>
            <button className="btn" onClick={() => setPermUser(null)} disabled={permBusy}>
              Cerrar
            </button>
          </div>
        </Panel>
      )}

      {reveal && (
        <Panel title="🔑 Clave temporal generada" meta="copiar" max={680}>
          <p className="muted">
            Clave temporal para <b>{reveal.who}</b>. Cópiala y compártela por canal
            seguro — <b>no se vuelve a mostrar</b>.
          </p>
          <pre style={{ fontSize: 16, userSelect: "all" }}>{reveal.temp}</pre>
          <button className="btn" onClick={() => setReveal(null)}>Entendido</button>
        </Panel>
      )}
      {pwAssign && (
        <div onClick={() => setPwAssign(null)}
          style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,.6)",
            display: "flex", alignItems: "center", justifyContent: "center", zIndex: 1000 }}>
          <div onClick={(e) => e.stopPropagation()}
            style={{ background: "var(--panel, #0a2342)", color: "var(--text, #e8eef6)",
              border: "1px solid var(--border, #21456e)", borderRadius: 12, padding: 24,
              width: 440, maxWidth: "92vw", boxShadow: "0 20px 60px rgba(0,0,0,.5)" }}>
            <h3 style={{ marginTop: 0 }}>🔑 Asignar nueva clave</h3>
            <p className="muted">
              Cuenta: <b>{pwAssign.who}</b>. Escribe la clave que tendrá esta cuenta
              (mín. 8 caracteres). El usuario entrará directo con ella.
            </p>
            <label>Nueva clave</label>
            <input type="text" value={pwValue} autoFocus
              onChange={(e) => setPwValue(e.target.value)} />
            <label>Confirmar clave</label>
            <input type="text" value={pwConfirm}
              onChange={(e) => setPwConfirm(e.target.value)}
              onKeyDown={(e) => { if (e.key === "Enter") confirmAssign(); }} />
            {pwErr && <div className="err" style={{ marginTop: 8 }}>{pwErr}</div>}
            <div style={{ display: "flex", gap: 8, marginTop: 16 }}>
              <button className="btn" onClick={confirmAssign}>Asignar clave</button>
              <button className="btn ghost" onClick={() => setPwAssign(null)}>Cancelar</button>
            </div>
          </div>
        </div>
      )}
      {pwDone && (
        <div onClick={() => setPwDone(null)}
          style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,.6)",
            display: "flex", alignItems: "center", justifyContent: "center", zIndex: 1000 }}>
          <div onClick={(e) => e.stopPropagation()}
            style={{ background: "var(--panel, #0a2342)", color: "var(--text, #e8eef6)",
              border: "1px solid var(--border, #21456e)", borderRadius: 12, padding: 24,
              width: 440, maxWidth: "92vw", boxShadow: "0 20px 60px rgba(0,0,0,.5)" }}>
            <h3 style={{ marginTop: 0 }}>✅ Clave asignada</h3>
            <p className="muted">
              Cuenta: <b>{pwDone.who}</b>. Esta es la clave asignada — compártela por
              un canal seguro:
            </p>
            <pre style={{ fontSize: 18, userSelect: "all" }}>{pwDone.pwd}</pre>
            <button className="btn" onClick={() => setPwDone(null)}>Entendido</button>
          </div>
        </div>
      )}
      {listErr && <div className="err" style={{ marginBottom: 12 }}>{listErr}</div>}

      <Panel title="Alta de operador" max={520}>
        <form onSubmit={submit}>
          <label>Email</label>
          <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          <label>Contraseña (mín. 8)</label>
          <input type="password" value={password}
            onChange={(e) => setPassword(e.target.value)} minLength={8} required />
          <label>Rol</label>
          <select value={role} onChange={(e) => setRole(e.target.value)}>
            <option value="user">user</option>
            <option value="admin">admin</option>
          </select>
          <button className="btn primary" disabled={busy}>
            {busy ? "Creando…" : "Crear operador"}
          </button>
          {msg && <div className="ok-msg">{msg}</div>}
          {err && <div className="err">{err}</div>}
        </form>
      </Panel>

      {/* Operadores existentes + reset */}
      <Panel title={`Operadores (${operators.length})`} max={680}>
        {operators.length === 0 ? (
          <p className="muted">Sin operadores que mostrar.</p>
        ) : (
          <div className="kv">
            {operators.map((o) => (
              <div key={o.id} style={{ display: "flex", alignItems: "center",
                justifyContent: "space-between", gap: 12, padding: "8px 0",
                borderBottom: "1px solid var(--line)" }}>
                <span>
                  {o.email} <span className="muted">· {o.role}{o.is_active ? "" : " · inactivo"}</span>
                </span>
                <span style={{ display: "flex", gap: 8 }}>
                  <button className="btn" onClick={() => resetOperator(o)}>Resetear clave</button>
                  <button className="btn" onClick={() => toggleOperator(o)}>
                    {o.is_active ? "Deshabilitar" : "Habilitar"}
                  </button>
                  <button className="btn" style={{ color: "var(--danger)", borderColor: "var(--danger)" }}
                    onClick={() => delOperator(o)}>Borrar</button>
                </span>
              </div>
            ))}
          </div>
        )}
      </Panel>

      {/* Crear cliente individual (uno a uno) */}
      <Panel title="➕ Crear cliente individual" max={680}>
        <p className="muted">
          Crea un cliente uno a uno. La <b>clave es opcional</b>: si la dejas
          vacía se genera con la regla dominio del correo + 4 dígitos del RUC.
        </p>
        <form onSubmit={doCreateSingle}>
          <label>Empresa</label>
          <input value={single.cliente}
            onChange={(e) => setSingle({ ...single, cliente: e.target.value })}
            placeholder="Razón social del cliente" required />
          <label>RUC</label>
          <input value={single.ruc}
            onChange={(e) => setSingle({ ...single, ruc: e.target.value })}
            placeholder="13 dígitos" />
          <label>Correo del contador</label>
          <input type="email" value={single.email}
            onChange={(e) => setSingle({ ...single, email: e.target.value })}
            placeholder="contador@empresa.com" required />
          <label>Clave (opcional)</label>
          <input type="text" value={single.new_password}
            onChange={(e) => setSingle({ ...single, new_password: e.target.value })}
            placeholder="vacío = dominio + 4 dígitos del RUC" />
          <button className="btn primary" disabled={singleBusy} style={{ marginTop: 10 }}>
            {singleBusy ? "Creando…" : "Crear cliente"}
          </button>
        </form>
      </Panel>

      {/* Carga masiva de clientes (licencias) */}
      <Panel title="📋 Carga masiva de clientes (licencias)" max={680}>
        <p className="muted">
          Sube el Excel con columnas <b>CLIENTE · RUC · Email Contador</b>. Se
          crea <b>una cuenta por correo</b> (si un contador lleva varios
          clientes, una sola cuenta). Los correos inválidos se omiten y se
          reportan; los ya existentes no se duplican.
        </p>
        <form onSubmit={doBulkUpload}>
          <input type="file" name="bulkfile" accept=".xlsx,.xls" />
          <button className="btn primary" disabled={bulkBusy} style={{ marginTop: 10 }}>
            {bulkBusy ? "Procesando…" : "Crear cuentas en bloque"}
          </button>
        </form>
        {bulkRes && (
          <div style={{ marginTop: 14 }}>
            <div className="ok-msg">
              Creadas: <b>{bulkRes.resumen.creados}</b> · Omitidas:{" "}
              <b>{bulkRes.resumen.omitidos}</b> · Ya existían:{" "}
              <b>{bulkRes.resumen.existentes}</b>
            </div>
            {bulkRes.creados.length > 0 && (
              <>
                <button className="btn" style={{ margin: "10px 0" }}
                  onClick={() => downloadCredsCsv(bulkRes.creados)}>
                  ⇩ Descargar credenciales (CSV)
                </button>
                <div className="kv">
                  {bulkRes.creados.map((c) => (
                    <div key={c.email} style={{ display: "flex", justifyContent: "space-between",
                      gap: 12, padding: "6px 0", borderBottom: "1px solid var(--line)" }}>
                      <span>{c.email}<span className="muted"> · {(c.empresas || []).join(", ")}</span></span>
                      <code style={{ userSelect: "all" }}>{c.temp_password}</code>
                    </div>
                  ))}
                </div>
                <p className="muted" style={{ fontSize: 12, marginTop: 6 }}>
                  Comparte cada clave con su cliente por canal seguro — no se vuelven a mostrar.
                </p>
              </>
            )}
            {bulkRes.omitidos.length > 0 && (
              <details style={{ marginTop: 10 }}>
                <summary className="muted">{bulkRes.omitidos.length} omitidos (sin correo válido)</summary>
                {bulkRes.omitidos.map((o, i) => (
                  <div key={i} className="muted" style={{ fontSize: 13 }}>{o.cliente} — {o.motivo}</div>
                ))}
              </details>
            )}
          </div>
        )}
      </Panel>

      {/* Todas las cuentas de cliente — gestión global */}
      <Panel title={`Todas las cuentas de cliente (${allPortal.length})`} max={680}>
        <input placeholder="Filtrar por correo o empresa…" value={puFilter}
          onChange={(e) => setPuFilter(e.target.value)} style={{ marginBottom: 10 }} />
        {allPortal.length === 0 ? (
          <p className="muted">Aún no hay cuentas de cliente.</p>
        ) : (
          <div className="kv">
            {allPortal
              .filter((u) => {
                const t = puFilter.trim().toLowerCase();
                return !t || `${u.email} ${u.cliente}`.toLowerCase().includes(t);
              })
              .map((u) => (
                <div key={u.id} style={{ display: "flex", alignItems: "center",
                  justifyContent: "space-between", gap: 12, padding: "8px 0",
                  borderBottom: "1px solid var(--line)" }}>
                  <span>{u.email}
                    <span className="muted"> · {u.cliente}{u.is_active ? "" : " · inactivo"}</span>
                  </span>
                  <span style={{ display: "flex", gap: 8 }}>
                    <button className="btn" onClick={() => openPerms(u)}>Permisos</button>
                    <button className="btn" onClick={() => resetGlobal(u)}>Resetear</button>
                    <button className="btn" onClick={() => toggleGlobal(u)}>
                      {u.is_active ? "Deshabilitar" : "Habilitar"}
                    </button>
                    <button className="btn" style={{ color: "var(--danger)", borderColor: "var(--danger)" }}
                      onClick={() => deleteGlobal(u)}>Borrar</button>
                  </span>
                </div>
              ))}
          </div>
        )}
      </Panel>

      {/* Clientes del portal + reset */}
      <Panel title="Usuarios de portal (clientes) · por cliente" max={680}>
        <label>Cliente</label>
        <select value={selClient} onChange={(e) => setSelClient(e.target.value)}>
          <option value="">— Selecciona un cliente —</option>
          {clients.map((c) => (
            <option key={c.id} value={c.id}>{clientLabel(c)}</option>
          ))}
        </select>

        {selClient && (
          <>
            <div style={{ marginTop: 16 }}>
              {portalUsers.length === 0 ? (
                <p className="muted">Este cliente no tiene usuarios de portal.</p>
              ) : (
                portalUsers.map((u) => (
                  <div key={u.id} style={{ display: "flex", alignItems: "center",
                    justifyContent: "space-between", gap: 12, padding: "8px 0",
                    borderBottom: "1px solid var(--line)" }}>
                    <span>
                      {u.email}
                      <span className="muted">{u.is_active ? "" : " · inactivo"}
                        {u.password_reset_required ? " · clave temporal" : ""}</span>
                    </span>
                    <span style={{ display: "flex", gap: 8 }}>
                      <button className="btn" onClick={() => resetPortal(u)}>Resetear clave</button>
                      <button className="btn" onClick={() => togglePortal(u)}>
                        {u.is_active ? "Deshabilitar" : "Habilitar"}
                      </button>
                      <button className="btn" style={{ color: "var(--danger)", borderColor: "var(--danger)" }}
                        onClick={() => delPortal(u)}>Borrar</button>
                    </span>
                  </div>
                ))
              )}
            </div>

            <form onSubmit={addPortalUser} style={{ marginTop: 16 }}>
              <label>Crear usuario de portal para este cliente</label>
              <input type="email" value={newPuEmail}
                onChange={(e) => setNewPuEmail(e.target.value)}
                placeholder="cliente@empresa.com" required />
              <button className="btn primary" style={{ marginTop: 8 }}>Crear usuario de portal</button>
            </form>
          </>
        )}
      </Panel>
    </>
  );
}

function Security({ user }) {
  const rows = [
    ["Sesión JWT", "Activa (Bearer en localStorage)"],
    ["API Key en el navegador", "NO expuesta — el frontend solo usa JWT"],
    ["Motor de ejecución", "Restringido al rol admin"],
    ["Sandbox de ejecución", "Tier 0 (hardening server-side)"],
    ["GPTs / ChatGPT", "X-API-Key server-to-server (fuera del navegador)"],
    ["Endpoint backend", api.getApiBase()],
    ["Rol de sesión", user.role],
  ];
  return (
    <>
      <ViewHead code="SEC" title="Postura de Seguridad"
        sub="Modelo de seguridad vigente de AUDIT-IA." />
      <Panel title="Controles activos" max={680}>
        <div className="kv">
          {rows.map(([k, v]) => (
            <div key={k} style={{ display: "contents" }}>
              <span className="k">{k}</span><span className="v">{v}</span>
            </div>
          ))}
        </div>
      </Panel>
    </>
  );
}

/* ---------------- Mi Perfil (admin) ----------------
   Muestra la identidad del operador y la clave de protección de los Excel
   SRI del ICT. La clave solo la sirve el backend a usuarios con rol admin
   (GET /auth/sri-protection-key), y esta vista solo aparece en el menú para
   admins. Se muestra oculta por defecto con un botón "Mostrar". */
function Profile({ user }) {
  const [creds, setCreds] = useState(null);
  const [err, setErr] = useState("");
  const [reveal, setReveal] = useState(false);

  useEffect(() => {
    api.getSriProtectionKey().then(setCreds).catch((e) => setErr(e.message));
  }, []);

  return (
    <>
      <ViewHead code="PRF" title="Mi Perfil"
        sub="Cuenta del operador y credenciales de la firma." />
      <Panel title="Identidad" max={680}>
        <div className="kv">
          <span className="k">Operador</span><span className="v">{user.email}</span>
          <span className="k">Rol</span><span className="v">{user.role}</span>
          <span className="k">Endpoint API</span>
          <span className="v mono">{api.getApiBase()}</span>
        </div>
      </Panel>
      <Panel title="🔒 Clave de protección · Excel SRI (ICT)" max={680}>
        <p className="muted">
          Contraseña que bloquea la estructura de los Excel «para el SRI» del
          ICT: impide que el cliente des-oculte las hojas DATOS/internas. Solo
          AuditConsulting debe conocerla. Para des-proteger un archivo en
          Excel: <b>Revisar → Proteger libro</b> → escribir esta clave.
        </p>
        {err && <div className="err">{err}</div>}
        {creds ? (
          <>
            {reveal ? (
              <pre style={{ fontSize: 18, userSelect: "all" }}>{creds.password}</pre>
            ) : (
              <pre style={{ fontSize: 18, letterSpacing: 2 }}>••••••••••••</pre>
            )}
            <button className="btn" onClick={() => setReveal((r) => !r)}>
              {reveal ? "Ocultar clave" : "Mostrar clave"}
            </button>
          </>
        ) : (
          !err && <p className="muted">Cargando…</p>
        )}
      </Panel>
    </>
  );
}

const DOC_FORMATS = [
  { value: "pdf", label: "PDF" },
  { value: "word", label: "Word (.docx)" },
  { value: "excel", label: "Excel (.xlsx)" },
  { value: "ppt", label: "PowerPoint (.pptx)" },
];

// Estudio de medios: genera imágenes (Flux/SDXL) y video (LTX-Video) con el
// puente ComfyUI del servidor local (time-sharing de la GPU).
function MediaPanel() {
  const [kind, setKind] = useState("imagen"); // "imagen" | "video"
  const [prompt, setPrompt] = useState("");
  const [model, setModel] = useState("flux");
  const [size, setSize] = useState("1024x1024");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null); // {kind, src, seconds, model}
  const [confirming, setConfirming] = useState(false);
  const isVideo = kind === "video";

  async function doGenerate() {
    setConfirming(false);
    const p = prompt.trim();
    if (!p || busy) return;
    setBusy(true); setError(""); setResult(null);
    try {
      if (isVideo) {
        const r = await api.generateVideo({ prompt: p });
        setResult({ kind: "video", src: `data:${r.mime};base64,${r.video_base64}`, seconds: r.seconds, model: r.model });
      } else {
        const [w, h] = size.split("x").map(Number);
        const r = await api.generateImage({ prompt: p, model, width: w, height: h });
        setResult({ kind: "imagen", src: `data:${r.mime};base64,${r.image_base64}`, seconds: r.seconds, model: r.model });
      }
    } catch (e) {
      setError(e.message || "No se pudo generar.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="cw-img">
      <div className="cw-img-note">
        🎬 Genera <b>imágenes</b> (Flux/SDXL) y <b>video</b> (LTX-Video) con tu servidor local.
        Mientras genera, el motor local se ocupa y el chat responde con el respaldo gratis
        (Gemini/Groq); al terminar vuelve solo a local.
      </div>
      <div className="cw-media-kind">
        <button type="button" className={!isVideo ? "on" : ""} disabled={busy}
          onClick={() => setKind("imagen")}>🖼️ Imagen</button>
        <button type="button" className={isVideo ? "on" : ""} disabled={busy}
          onClick={() => setKind("video")}>🎬 Video</button>
      </div>
      <textarea
        className="cw-img-prompt"
        value={prompt}
        disabled={busy}
        onChange={(e) => setPrompt(e.target.value)}
        placeholder={isVideo
          ? "Describe el video… (ej: cámara volando sobre un distrito financiero al atardecer)"
          : "Describe la imagen… (ej: póster corporativo navy y gold con el texto AUDITCONSULTING)"}
      />
      <div className="cw-img-controls">
        {!isVideo && (
          <>
            <label>Modelo
              <select value={model} disabled={busy} onChange={(e) => setModel(e.target.value)}>
                <option value="flux">Flux (premium · texto legible)</option>
                <option value="sdxl">SDXL (rápido)</option>
              </select>
            </label>
            <label>Tamaño
              <select value={size} disabled={busy} onChange={(e) => setSize(e.target.value)}>
                <option value="1024x1024">1024×1024 (cuadrado)</option>
                <option value="1216x832">1216×832 (horizontal)</option>
                <option value="832x1216">832×1216 (vertical)</option>
              </select>
            </label>
          </>
        )}
        {isVideo && (
          <span className="cw-media-hint">Clip corto (~2–3 s, 704×480). LTX-Video.</span>
        )}
        <button
          type="button"
          className="btn primary sm"
          disabled={!prompt.trim() || busy}
          onClick={() => setConfirming(true)}
        >
          {busy ? "Generando…" : isVideo ? "Generar video" : "Generar imagen"}
        </button>
      </div>
      {confirming && (
        <div className="cw-img-confirm">
          <p>Generar {isVideo ? "un video" : "una imagen"} ocupa el motor local ~1 min. El chat
          seguirá funcionando con el respaldo gratis (Gemini/Groq) mientras tanto. ¿Continuar?</p>
          <div className="cw-img-confirm-actions">
            <button type="button" className="btn sm" onClick={() => setConfirming(false)}>Cancelar</button>
            <button type="button" className="btn primary sm" onClick={doGenerate}>Sí, generar</button>
          </div>
        </div>
      )}
      {busy && (
        <div className="cw-thinking">
          Generando {isVideo ? "video" : "imagen"}<span className="cw-dots"><i>.</i><i>.</i><i>.</i></span>
        </div>
      )}
      {error && <div className="notice warn cw-notice">{error}</div>}
      {result && (
        <div className="cw-img-result">
          {result.kind === "video" ? (
            <video src={result.src} controls autoPlay loop muted />
          ) : (
            <img src={result.src} alt="imagen generada" />
          )}
          <div className="cw-img-meta">
            <span>{result.model.toUpperCase()} · {result.seconds}s</span>
            <a className="btn sm" href={result.src}
              download={result.kind === "video" ? "auditia-video.mp4" : "auditia-imagen.png"}>Descargar</a>
          </div>
        </div>
      )}
    </div>
  );
}

function Documents({ embedded }) {
  const [format, setFormat] = useState("pdf");
  const [title, setTitle] = useState("");
  const [content, setContent] = useState("");
  const [busy, setBusy] = useState(false);
  const [res, setRes] = useState(null);
  const [err, setErr] = useState("");
  async function submit(e) {
    e.preventDefault(); setErr(""); setRes(null); setBusy(true);
    try {
      const out = await api.generateDocument({ format, title, content });
      if (out && out.status === "error") setErr(out.error || "El servicio documental devolvió un error.");
      else setRes(out);
    } catch (e2) { setErr(e2.message); }
    finally { setBusy(false); }
  }
  const url = res ? api.findDownloadUrl(res) : null;
  return (
    <>
      {!embedded && (
        <ViewHead code="DOC" title="Generación Documental"
          sub="PDF, Word, Excel y PowerPoint vía el servicio documental." />
      )}
      <div className="notice">
        Procesado server-side con tu sesión JWT. Disponible para cualquier operador autenticado.
      </div>
      <Panel title="Nueva generación" max={680}>
        <form onSubmit={submit}>
          <label>Tipo de documento</label>
          <select value={format} onChange={(e) => setFormat(e.target.value)}>
            {DOC_FORMATS.map((f) => (
              <option key={f.value} value={f.value}>{f.label}</option>
            ))}
          </select>
          <label>Título</label>
          <input value={title} onChange={(e) => setTitle(e.target.value)}
            placeholder="Informe trimestral" required />
          <label>Contenido principal</label>
          <textarea value={content} onChange={(e) => setContent(e.target.value)}
            placeholder="Texto principal del documento…" style={{ minHeight: 160 }} required />
          <button className="btn primary" disabled={busy}>
            {busy ? "Generando…" : "Generar documento"}
          </button>
          {err && <div className="err">{err}</div>}
        </form>
      </Panel>
      {res && (
        <Panel title="Documento generado" meta="OK" max={680}>
          {url ? (
            <p><a href={url} target="_blank" rel="noopener noreferrer">⇩ Descargar documento</a></p>
          ) : (
            <div className="notice warn">
              Documento generado pero sin URL de descarga directa. Respuesta cruda abajo.
            </div>
          )}
          <pre>{JSON.stringify(res.response ?? res, null, 2)}</pre>
        </Panel>
      )}
    </>
  );
}

// Lee un File como base64 (sin el prefijo data:).
function fileToB64(file) {
  return new Promise((resolve, reject) => {
    const r = new FileReader();
    r.onload = () => resolve(String(r.result).split(",")[1]);
    r.onerror = reject;
    r.readAsDataURL(file);
  });
}

// Creative Studio: hub con dos secciones (Realismo = MediaPanel; Marketing-Tools).
function CreativeStudio() {
  const [sec, setSec] = useState("realismo");
  return (
    <div>
      <div className="cw-tabs">
        <button className={sec === "realismo" ? "on" : ""} onClick={() => setSec("realismo")}>🎬 Estudio-Realismo</button>
        <button className={sec === "marketing" ? "on" : ""} onClick={() => setSec("marketing")}>🚀 Marketing-Tools</button>
      </div>
      {sec === "realismo" ? <MediaPanel /> : <MarketingTools />}
    </div>
  );
}

function MarketingTools() {
  const [t, setT] = useState("reel");
  return (
    <div>
      <div className="cw-media-kind">
        <button className={t === "reel" ? "on" : ""} onClick={() => setT("reel")}>🎥 Reel</button>
        <button className={t === "rembg" ? "on" : ""} onClick={() => setT("rembg")}>✂️ Quitar fondo</button>
        <button className={t === "tts" ? "on" : ""} onClick={() => setT("tts")}>🎙️ Voz (TTS)</button>
        <button className={t === "sub" ? "on" : ""} onClick={() => setT("sub")}>💬 Subtítulos</button>
      </div>
      {t === "reel" && <ReelPanel />}
      {t === "rembg" && <RemoveBgPanel />}
      {t === "tts" && <TtsPanel />}
      {t === "sub" && <SubtitlePanel />}
    </div>
  );
}

function ReelPanel() {
  const [file, setFile] = useState(null);
  const [job, setJob] = useState(null);
  const [error, setError] = useState("");
  const [links, setLinks] = useState(null);
  const busy = job && ["queued", "running"].includes(job.status);
  async function poll(jid) {
    try {
      const s = await api.reelStatus(jid);
      setJob(s);
      if (s.status === "done") {
        const [h, v] = await Promise.all([api.reelOutput(jid, "horizontal"), api.reelOutput(jid, "vertical")]);
        setLinks({ h, v });
        return;
      }
      if (s.status === "error") { setError(s.error || "La generación falló."); return; }
      setTimeout(() => poll(jid), 8000);
    } catch (e) { setError(e.message || "Error consultando el estado."); }
  }
  async function start() {
    if (!file || busy) return;
    setError(""); setLinks(null); setJob({ status: "queued", step: "subiendo…" });
    try { const j = await api.reelStart(file); setJob(j); poll(j.job_id); }
    catch (e) { setError(e.message || "No se pudo iniciar."); setJob(null); }
  }
  return (
    <div className="cw-img">
      <div className="cw-img-note">🎥 Sube un <b>audio de voz</b> (mp3/mp4/m4a/wav). Genera el reel de marca
        (horizontal 16:9 y vertical 9:16) con tu avatar. Ocupa la GPU ~5 min y el chat responde con el respaldo mientras tanto.</div>
      <input type="file" accept="audio/*,video/mp4" disabled={busy} onChange={(e) => setFile(e.target.files[0] || null)} />
      <div className="cw-img-controls">
        <button type="button" className="btn primary sm" disabled={!file || busy} onClick={start}>
          {busy ? "Generando…" : "Generar reel"}</button>
      </div>
      {busy && <div className="cw-thinking">{job.step || "procesando"}<span className="cw-dots"><i>.</i><i>.</i><i>.</i></span></div>}
      {error && <div className="notice warn">{error}</div>}
      {links && (
        <div className="cw-img-result">
          <p>✅ Reel listo:</p>
          <a className="btn sm" href={links.h} download="reel_horizontal.mp4">⬇️ Horizontal 16:9</a>{" "}
          <a className="btn sm" href={links.v} download="reel_vertical.mp4">⬇️ Vertical 9:16</a>
          <video src={links.v} controls style={{ maxWidth: "320px", display: "block", marginTop: "10px" }} />
        </div>
      )}
    </div>
  );
}

function RemoveBgPanel() {
  const [busy, setBusy] = useState(false), [err, setErr] = useState(""), [out, setOut] = useState(null);
  async function run(file) {
    if (!file) return;
    setBusy(true); setErr(""); setOut(null);
    try { const b = await fileToB64(file); const r = await api.removeBg(b); setOut(`data:${r.mime};base64,${r.image_base64}`); }
    catch (e) { setErr(e.message || "Falló."); } finally { setBusy(false); }
  }
  return (
    <div className="cw-img">
      <div className="cw-img-note">✂️ Sube una imagen y te la devuelvo con el <b>fondo quitado</b> (PNG transparente).</div>
      <input type="file" accept="image/*" disabled={busy} onChange={(e) => run(e.target.files[0])} />
      {busy && <div className="cw-thinking">Quitando fondo<span className="cw-dots"><i>.</i><i>.</i><i>.</i></span></div>}
      {err && <div className="notice warn">{err}</div>}
      {out && <div className="cw-img-result"><img src={out} alt="sin fondo" style={{ maxWidth: "320px" }} /><br /><a className="btn sm" href={out} download="sin_fondo.png">⬇️ Descargar PNG</a></div>}
    </div>
  );
}

function TtsPanel() {
  const [text, setText] = useState(""), [busy, setBusy] = useState(false), [err, setErr] = useState(""), [src, setSrc] = useState(null);
  async function run() {
    if (!text.trim() || busy) return;
    setBusy(true); setErr(""); setSrc(null);
    try { const r = await api.ttsGenerate(text.trim()); setSrc(`data:${r.mime};base64,${r.audio_base64}`); }
    catch (e) { setErr(e.message || "Falló."); } finally { setBusy(false); }
  }
  return (
    <div className="cw-img">
      <div className="cw-img-note">🎙️ Escribe un texto y lo convierto en <b>voz en off</b> (es-MX).</div>
      <textarea className="cw-img-prompt" value={text} disabled={busy} onChange={(e) => setText(e.target.value)} placeholder="Texto a locutar…" />
      <div className="cw-img-controls"><button type="button" className="btn primary sm" disabled={!text.trim() || busy} onClick={run}>{busy ? "Generando…" : "Generar voz"}</button></div>
      {err && <div className="notice warn">{err}</div>}
      {src && <div className="cw-img-result"><audio src={src} controls /><br /><a className="btn sm" href={src} download="voz.mp3">⬇️ Descargar</a></div>}
    </div>
  );
}

function SubtitlePanel() {
  const [busy, setBusy] = useState(false), [err, setErr] = useState(""), [srt, setSrt] = useState(null);
  async function run(file) {
    if (!file) return;
    setBusy(true); setErr(""); setSrt(null);
    try { const b = await fileToB64(file); const r = await api.subtitleGenerate(b); setSrt(r.srt); }
    catch (e) { setErr(e.message || "Falló."); } finally { setBusy(false); }
  }
  const dl = srt ? URL.createObjectURL(new Blob([srt], { type: "text/plain" })) : null;
  return (
    <div className="cw-img">
      <div className="cw-img-note">💬 Sube un audio/video y te devuelvo los <b>subtítulos .srt</b> (español).</div>
      <input type="file" accept="audio/*,video/*" disabled={busy} onChange={(e) => run(e.target.files[0])} />
      {busy && <div className="cw-thinking">Transcribiendo<span className="cw-dots"><i>.</i><i>.</i><i>.</i></span></div>}
      {err && <div className="notice warn">{err}</div>}
      {srt && <div className="cw-img-result"><textarea className="cw-img-prompt" readOnly value={srt} style={{ height: "140px" }} /><br /><a className="btn sm" href={dl} download="subtitulos.srt">⬇️ Descargar .srt</a></div>}
    </div>
  );
}

/* ---------------- Módulos sectoriales (nodos reales · capa cognitiva en Fase 2) ---------------- */
const MODULES = [
  { id: "ADV", label: "Executive Advisory" },
  { id: "AUD", label: "External Audit" },
  { id: "TAX", label: "Tax Structuring" },
  { id: "LEG", label: "Legal Intelligence" },
  { id: "FIN", label: "CFO Intelligence" },
  { id: "CYB", label: "Cybersecurity & IT Audit" },
  { id: "DATA", label: "Data & BI Intelligence" },
  { id: "AUT", label: "Automation Core" },
  { id: "GOV", label: "Governance Layer" },
  { id: "MKT", label: "Marketing Intelligence" },
  { id: "CRE", label: "Creative Studio" },
];

const AI_LINKS = [
  { name: "ChatGPT", href: "https://chatgpt.com", logo: "/assets/ai/chatgpt.svg" },
  { name: "Claude", href: "https://claude.ai", logo: "/assets/ai/claude.svg" },
  { name: "Gemini", href: "https://gemini.google.com", logo: "/assets/ai/gemini.svg" },
];

// Pestañas del workspace. Antes el rótulo se capitalizaba a partir del id
// (`t.charAt(0).toUpperCase()`), que con un nombre largo como "Generación de
// herramientas NIIF" no da un rótulo presentable: el id queda para el estado
// y la etiqueta se declara aquí. `soloAud` deja la pestaña fuera de los
// módulos donde no tendría página que abrir.
// Las pestañas del workspace. `visible` decide cuáles se muestran: Estudio solo
// en CRE y con el puente de medios activo; la generación de herramientas NIIF,
// solo en auditoría externa.
const CW_TABS = [
  { id: "chat", label: "Chat" },
  { id: "análisis", label: "Análisis" },
  { id: "documentos", label: "Documentos" },
  { id: "notas", label: "Notas" },
  { id: "estudio", label: "Estudio", visible: (m, media) => media && m === "CRE" },
  { id: "niif", label: "Generación de herramientas NIIF", visible: (m) => m === "AUD" },
];
const pestañasVisibles = (moduleId, media) =>
  CW_TABS.filter((t) => !t.visible || t.visible(moduleId, media));

function CognitiveWorkspace({ user, module, ctx, goDocs, goRunner, isAdmin, isStaff }) {
  const [tab, setTab] = useState("chat");
  const [chatText, setChatText] = useState("");
  const [chatNotice, setChatNotice] = useState("");
  const [conv, setConv] = useState(null);          // conversación activa
  const [messages, setMessages] = useState([]);
  const [sending, setSending] = useState(false);
  const [streamingText, setStreamingText] = useState(""); // respuesta en vivo (SSE)
  const [thinking, setThinking] = useState(false); // el modelo está razonando
  const [listening, setListening] = useState(false); // micrófono (voz→texto) activo
  const recognitionRef = useRef(null); // instancia de SpeechRecognition
  const [attachments, setAttachments] = useState([]); // docs adjuntos [{name,kind,chars,truncated,text}]
  const [extracting, setExtracting] = useState(false); // extrayendo texto de un adjunto
  const fileInputRef = useRef(null); // input file oculto
  const [mediaEnabled, setMediaEnabled] = useState(false); // ¿puente de imagen/video activo?
  const first = (user.email || "Operador").split("@")[0].split(/[._-]/)[0];
  const name = first.charAt(0).toUpperCase() + first.slice(1);

  // ¿El backend tiene configurado el puente de imagen/video? Si no, se oculta
  // la pestaña "Estudio" (degradación limpia). Se consulta una vez.
  useEffect(() => {
    let alive = true;
    api.mediaStatus().then((ok) => { if (alive) setMediaEnabled(ok); });
    return () => { alive = false; };
  }, []);

  // Reset chat al cambiar de módulo (cada módulo arranca su conversación).
  useEffect(() => {
    setConv(null);
    setMessages([]);
    setChatNotice("");
    setChatText("");
    setStreamingText("");
    setThinking(false);
    setAttachments([]);
    // Al cambiar de módulo no puede quedar seleccionada una pestaña que ya no se ve.
    setTab((t) => (CW_TABS.find((x) => x.id === t)?.visible ? "chat" : t));
  }, [module.id]);

  // --- Adjuntar documentos (voz→texto server-side) -----------------------
  // Sube cada archivo, extrae su texto en el backend (PDF/Word/Excel/CSV/txt)
  // y lo guarda como adjunto pendiente. El texto se envía junto al mensaje.
  async function handleAttachFiles(fileList) {
    const files = Array.from(fileList || []);
    if (!files.length) return;
    setChatNotice("");
    setExtracting(true);
    for (const file of files) {
      if (attachments.length >= 6) {
        setChatNotice("Máximo 6 documentos por mensaje.");
        break;
      }
      try {
        const doc = await api.extractAttachment(file);
        setAttachments((prev) => [...prev, doc]);
      } catch (err) {
        setChatNotice(err.message || `No se pudo leer «${file.name}».`);
      }
    }
    setExtracting(false);
    if (fileInputRef.current) fileInputRef.current.value = "";
  }

  function removeAttachment(idx) {
    setAttachments((prev) => prev.filter((_, i) => i !== idx));
  }

  // --- Micrófono (dictado voz→texto) -------------------------------------
  // Usa la Web Speech API del navegador (Chrome/Edge). Requiere HTTPS —
  // el Command Center corre en Render con candado, así que funciona.
  // Nota de privacidad: en Chrome el reconocimiento se procesa en la nube de
  // Google. Para dictar datos sensibles de cliente, mejor escribir. A futuro
  // se puede migrar a Whisper local (audio → servidor propio).
  const SpeechRec =
    typeof window !== "undefined"
      ? window.SpeechRecognition || window.webkitSpeechRecognition
      : null;
  const micSupported = Boolean(SpeechRec);

  function stopMic() {
    const rec = recognitionRef.current;
    if (rec) {
      try { rec.stop(); } catch { /* ya detenido */ }
    }
    recognitionRef.current = null;
    setListening(false);
  }

  function toggleMic() {
    if (listening) { stopMic(); return; }
    if (!SpeechRec) {
      setChatNotice(
        "Tu navegador no soporta dictado por voz. Usa Chrome o Edge actualizado."
      );
      return;
    }
    const rec = new SpeechRec();
    rec.lang = "es-EC";
    rec.continuous = true;
    rec.interimResults = true;
    let finalChunk = "";
    rec.onresult = (event) => {
      let interim = "";
      finalChunk = "";
      for (let i = event.resultIndex; i < event.results.length; i++) {
        const t = event.results[i][0].transcript;
        if (event.results[i].isFinal) finalChunk += t;
        else interim += t;
      }
      if (finalChunk) {
        setChatText((prev) => {
          const sep = prev && !prev.endsWith(" ") ? " " : "";
          return prev + sep + finalChunk.trim();
        });
      }
    };
    rec.onerror = (event) => {
      if (event.error === "not-allowed" || event.error === "service-not-allowed") {
        setChatNotice(
          "Permiso de micrófono denegado. Habilítalo en el candado del navegador."
        );
      } else if (event.error !== "aborted" && event.error !== "no-speech") {
        setChatNotice("No se pudo capturar el audio (" + event.error + ").");
      }
      stopMic();
    };
    rec.onend = () => { setListening(false); recognitionRef.current = null; };
    recognitionRef.current = rec;
    setChatNotice("");
    setListening(true);
    try {
      rec.start();
    } catch {
      stopMic();
    }
  }

  // Detener el micrófono si se cambia de módulo o se desmonta.
  useEffect(() => {
    return () => {
      const rec = recognitionRef.current;
      if (rec) { try { rec.stop(); } catch { /* noop */ } }
    };
  }, [module.id]);

  // Envío clásico (no-streaming) — se usa como respaldo si el stream falla.
  async function submitChatClassic(activeConv, content, attachs = []) {
    const turn = await api.sendChatMessage(activeConv.id, content, attachs);
    setMessages((prev) => [
      ...prev,
      turn.user_message,
      ...(turn.assistant_message ? [turn.assistant_message] : []),
    ]);
    if (turn.provider_error) setChatNotice(turn.provider_error);
  }

  async function submitChat(e) {
    e.preventDefault();
    if (listening) stopMic();
    const content = chatText.trim();
    if ((!content && attachments.length === 0) || sending || extracting) return;
    // El backend exige texto: si solo hay adjuntos, usar una instrucción por defecto.
    const finalContent = content || "Analiza el/los documento(s) adjunto(s).";
    // payload de adjuntos para el modelo (solo nombre + texto extraído).
    const attachPayload = attachments.map((a) => ({ name: a.name, text: a.text }));
    setSending(true);
    setChatNotice("");
    setStreamingText("");
    setThinking(false);
    try {
      let activeConv = conv;
      if (!activeConv) {
        activeConv = await api.createConversation({
          project_id: ctx?.active_project?.id ?? null,
          module_code: module.id,
        });
        setConv(activeConv);
      }
      setChatText("");
      setAttachments([]);
      try {
        // Camino preferido: streaming token por token (SSE).
        await api.streamChatMessage(activeConv.id, finalContent, {
          attachments: attachPayload,
          onUser: (um) => setMessages((prev) => [...prev, um]),
          onReasoning: () => setThinking(true),
          onToken: (t) => {
            setThinking(false);
            setStreamingText((s) => s + t);
          },
          onAssistant: (am) => {
            setMessages((prev) => [...prev, am]);
            setStreamingText("");
            setThinking(false);
          },
          onError: (detail) => setChatNotice(detail),
        });
      } catch (streamErr) {
        // Si el stream no pudo ni abrir, caer al envío clásico para no perder
        // el turno. (El user_message se re-crea; el backend lo maneja.)
        setStreamingText("");
        setThinking(false);
        await submitChatClassic(activeConv, finalContent, attachPayload);
      }
    } catch (err) {
      setChatNotice(err.message || "Error enviando el mensaje.");
    } finally {
      setSending(false);
      setStreamingText("");
      setThinking(false);
    }
  }

  function newConversation() {
    setConv(null);
    setMessages([]);
    setChatNotice("");
    setChatText("");
  }

  return (
    <div className="cw">
      <div className="hero">
        <div className="hero-txt">
          <h1>Hola <span>{name}</span>,</h1>
          <h1>bienvenido a <span>AUDIT-IA</span></h1>
          <p>Plataforma operativa de inteligencia empresarial · módulo {module.id} · {module.label}.</p>
        </div>
        <div className="hero-wave" aria-hidden="true" />
      </div>

      <Panel
        title="Workspace cognitivo"
        meta={`${module.id} · ${ctx?.active_project?.name || "sin proyecto"}`}
      >
        <div className="cw-tabs">
          {pestañasVisibles(module.id, mediaEnabled).map((t) => (
            <button key={t.id} data-tab={t.id} className={tab === t.id ? "on" : ""} onClick={() => setTab(t.id)}>
              {t.label}
            </button>
          ))}
        </div>

        {tab === "niif" && module.id === "AUD" ? (
          <div className="cw-tool">
            <CentroNIIF proyecto={ctx?.active_project} cliente={ctx?.active_client} />
          </div>
        ) : tab === "estudio" ? (
          <div className="cw-tool">
            <CreativeStudio />
          </div>
        ) : tab === "análisis" && module.id === "AUD" ? (
          <div className="cw-tool">
            <ToolCatalog projectId={ctx?.active_project?.id} />
          </div>
        ) : tab === "análisis" && module.id === "TAX" ? (
          <div className="cw-tool">
            <TaxCatalog projectId={ctx?.active_project?.id} />
          </div>
        ) : tab === "análisis" && module.id === "FIN" ? (
          <div className="cw-tool">
            <FinCatalog projectId={ctx?.active_project?.id} />
          </div>
        ) : tab === "documentos" ? (
          <div className="cw-docs">
            <Documents embedded />
          </div>
        ) : (
          <div className="cw-stage">
            <div className="cw-stage-girl" aria-hidden="true">
              <AssetImg
                src="/assets/ai-girl-holding.png"
                alt=""
                className="cw-stage-girl-img"
                fallback={<div className="figure-ph lg"><span>AUDIT</span><b>IA</b></div>}
              />
            </div>
            <div className="cw-stage-content">
              {(messages.length > 0 || sending) && (
                <div className="cw-thread">
                  {messages.map((m) => (
                    <div key={m.id} className={`cw-msg ${m.role}`}>
                      <div className="cw-msg-role">{m.role === "user" ? name : "AUDIT-IA"}</div>
                      <MessageContent role={m.role} content={m.content} />
                    </div>
                  ))}
                  {/* Respuesta en vivo: mientras llegan tokens la mostramos
                      renderizada como Markdown; si aún no llegó el primero,
                      "Pensando…". Al terminar, el mensaje pasa a `messages`. */}
                  {sending && streamingText && (
                    <div className="cw-msg assistant">
                      <div className="cw-msg-role">AUDIT-IA</div>
                      <MessageContent role="assistant" content={streamingText} />
                    </div>
                  )}
                  {sending && !streamingText && (
                    <div className="cw-msg assistant pending">
                      <div className="cw-msg-role">AUDIT-IA</div>
                      <div className="cw-msg-content muted cw-thinking">
                        <span>{thinking ? "Analizando" : "Pensando"}</span>
                        <span className="cw-dots"><i>.</i><i>.</i><i>.</i></span>
                      </div>
                    </div>
                  )}
                </div>
              )}
              <form className="cw-prompt" onSubmit={submitChat}>
                <div className="cw-prompt-q">
                  {messages.length === 0 ? "¿En qué podemos ayudarte hoy?" : "Continúa la conversación…"}
                </div>
                <textarea
                  value={chatText}
                  onChange={(e) => { setChatText(e.target.value); }}
                  placeholder={
                    tab === "chat"
                      ? "Escribe tu consulta…"
                      : `Modo ${tab} — todavía sin capa especializada (Fase 2 avanzada).`
                  }
                />
                {(attachments.length > 0 || extracting) && (
                  <div className="cw-attach-list">
                    {attachments.map((a, i) => (
                      <span className="cw-chip" key={`${a.name}-${i}`} title={`${a.chars} caracteres${a.truncated ? " · truncado" : ""}`}>
                        <span className="cw-chip-ico" aria-hidden="true">📄</span>
                        <span className="cw-chip-name">{a.name}</span>
                        {a.truncated && <span className="cw-chip-trunc">truncado</span>}
                        <button
                          type="button"
                          className="cw-chip-x"
                          onClick={() => removeAttachment(i)}
                          aria-label={`Quitar ${a.name}`}
                        >×</button>
                      </span>
                    ))}
                    {extracting && (
                      <span className="cw-chip cw-chip-loading">
                        <span className="cw-mini-spin" aria-hidden="true" />
                        Leyendo documento…
                      </span>
                    )}
                  </div>
                )}
                <input
                  ref={fileInputRef}
                  type="file"
                  multiple
                  accept=".pdf,.docx,.xlsx,.xlsm,.csv,.tsv,.txt,.md,.json,.xml"
                  style={{ display: "none" }}
                  onChange={(e) => handleAttachFiles(e.target.files)}
                />
                <div className="cw-prompt-bar">
                  <div className="cw-prompt-left">
                    <button
                      type="button"
                      className="cw-attach-btn"
                      onClick={() => fileInputRef.current?.click()}
                      disabled={extracting || attachments.length >= 6}
                      title="Adjuntar documento (PDF, Word, Excel, CSV, texto)"
                    >
                      <span aria-hidden="true">📎</span> Adjuntar documento
                    </button>
                    <button type="button" className="link" onClick={goDocs}>
                      ⌯ Generar documento
                    </button>
                  </div>
                  <div className="cw-prompt-actions">
                    {messages.length > 0 && (
                      <button type="button" className="link" onClick={newConversation}>
                        Nueva conversación
                      </button>
                    )}
                    {micSupported && (
                      <button
                        type="button"
                        className={"cw-mic" + (listening ? " rec" : "")}
                        onClick={toggleMic}
                        title={listening ? "Detener dictado" : "Dictar por voz"}
                        aria-label={listening ? "Detener dictado" : "Dictar por voz"}
                        aria-pressed={listening}
                      >
                        <span className="cw-mic-ico" aria-hidden="true">🎙</span>
                        {listening ? "Escuchando…" : "Voz"}
                      </button>
                    )}
                    <button
                      type="submit"
                      className="btn primary sm"
                      disabled={(!chatText.trim() && attachments.length === 0) || sending || extracting}
                    >
                      {sending ? "Enviando…" : "Enviar"}
                    </button>
                  </div>
                </div>
                {chatNotice && (
                  <div className="notice warn cw-notice">
                    {chatNotice}
                    {/(quota|429|exceeded|billing|credit|saldo)/i.test(chatNotice) && (
                      <div style={{ marginTop: 8 }}>
                        <a
                          href="https://console.anthropic.com/settings/billing"
                          target="_blank"
                          rel="noopener noreferrer"
                          className="btn primary sm"
                          style={{ textDecoration: "none" }}
                        >
                          💳 Recargar tokens ahora
                        </a>
                      </div>
                    )}
                  </div>
                )}
              </form>
              <div className="cw-ext">
                <div className="cw-ext-l">O continúa la conversación en:</div>
                <div className="cw-ext-grid">
                  {AI_LINKS.map((a) => (
                    <a key={a.name} className="cw-ext-card" href={a.href}
                      target="_blank" rel="noopener noreferrer">
                      <img className="cw-ext-logo" src={a.logo} alt="" aria-hidden="true" />
                      <b>{a.name}</b>
                      <span>Abrir {a.name} →</span>
                    </a>
                  ))}
                </div>
              </div>
            </div>
          </div>
        )}
      </Panel>

      <Panel title="Accesos rápidos">
        <div className="qa">
          <button className="qa-item" onClick={goDocs}>
            <b>Subir / generar documento</b><span>PDF · Word · Excel · PPT</span>
          </button>
          {isStaff ? (
            <button className="qa-item" onClick={goRunner}>
              <b>Ejecutar proceso</b><span>Motor Python · Tier 0</span>
            </button>
          ) : (
            <button className="qa-item off" disabled>
              <b>Ejecutar proceso</b><span>Solo operadores</span>
            </button>
          )}
        </div>
      </Panel>
    </div>
  );
}

/* ---------------- Workspaces (admin) — Fase 2 · M1 ---------------- */
function Workspaces({ onContextChanged }) {
  const [clients, setClients] = useState([]);
  const [projects, setProjects] = useState([]);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [msg, setMsg] = useState("");
  const [cName, setCName] = useState("");
  const [cTax, setCTax] = useState("");
  const [cSector, setCSector] = useState("");
  const [pClient, setPClient] = useState("");
  const [pName, setPName] = useState("");
  const [pModule, setPModule] = useState("ADV");
  const [pPeriod, setPPeriod] = useState("");

  const reload = useCallback(async () => {
    try {
      setClients(await api.listClients());
      setProjects(await api.listProjects());
    } catch (e) { setErr(e.message); }
  }, []);
  useEffect(() => { reload(); }, [reload]);

  async function submitClient(e) {
    e.preventDefault(); setErr(""); setMsg(""); setBusy(true);
    try {
      const c = await api.createClient({
        name: cName, tax_id: cTax || null, sector: cSector || null,
      });
      setMsg(`Cliente creado: ${c.name}`);
      setCName(""); setCTax(""); setCSector("");
      await reload();
    } catch (e) { setErr(e.message); }
    finally { setBusy(false); }
  }
  async function submitProject(e) {
    e.preventDefault(); setErr(""); setMsg(""); setBusy(true);
    try {
      const p = await api.createProject({
        client_id: Number(pClient),
        name: pName,
        module_code: pModule || null,
        period_label: pPeriod || null,
      });
      setMsg(`Proyecto creado: ${p.name}`);
      setPName(""); setPPeriod("");
      await reload();
      onContextChanged && onContextChanged();
    } catch (e) { setErr(e.message); }
    finally { setBusy(false); }
  }

  return (
    <>
      <ViewHead code="WKS" title="Workspaces"
        sub="Gestión de clientes y proyectos de la organización." />
      <Panel title="Clientes" meta={`${clients.length} registro(s)`}>
        <form onSubmit={submitClient} className="row-form">
          <input placeholder="Nombre del cliente" value={cName}
            onChange={(e) => setCName(e.target.value)} required />
          <input placeholder="ID fiscal (opcional)" value={cTax}
            onChange={(e) => setCTax(e.target.value)} />
          <input placeholder="Sector (opcional)" value={cSector}
            onChange={(e) => setCSector(e.target.value)} />
          <button className="btn primary" disabled={busy}>Añadir cliente</button>
        </form>
        {clients.length > 0 && (
          <div className="table">
            <div className="tr th"><span>Cliente</span><span>ID fiscal</span><span>Sector</span></div>
            {clients.map((c) => (
              <div className="tr" key={c.id}>
                <span>{c.name}</span>
                <span className="muted">{c.tax_id || "—"}</span>
                <span className="muted">{c.sector || "—"}</span>
              </div>
            ))}
          </div>
        )}
      </Panel>
      <Panel title="Proyectos" meta={`${projects.length} registro(s)`}>
        <form onSubmit={submitProject} className="row-form">
          <select value={pClient} onChange={(e) => setPClient(e.target.value)} required>
            <option value="">— cliente —</option>
            {clients.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
          <input placeholder="Nombre del proyecto" value={pName}
            onChange={(e) => setPName(e.target.value)} required />
          <select value={pModule} onChange={(e) => setPModule(e.target.value)}>
            {MODULES.map((m) => <option key={m.id} value={m.id}>{m.id} · {m.label}</option>)}
          </select>
          <input placeholder="Período (ej. Q1 2026)" value={pPeriod}
            onChange={(e) => setPPeriod(e.target.value)} />
          <button className="btn primary" disabled={busy || !clients.length}>
            Añadir proyecto
          </button>
        </form>
        {projects.length > 0 && (
          <div className="table">
            <div className="tr th">
              <span>Proyecto</span><span>Cliente</span>
              <span>Módulo</span><span>Período</span>
            </div>
            {projects.map((p) => {
              const c = clients.find((x) => x.id === p.client_id);
              return (
                <div className="tr" key={p.id}>
                  <span>{p.name}</span>
                  <span className="muted">{c?.name || "—"}</span>
                  <span className="muted">{p.module_code || "—"}</span>
                  <span className="muted">{p.period_label || "—"}</span>
                </div>
              );
            })}
          </div>
        )}
        {msg && <div className="ok-msg">{msg}</div>}
        {err && <div className="err">{err}</div>}
      </Panel>
    </>
  );
}

/* ---------------- Inscripciones a charlas (admin) ---------------- */
const CHARLA_SLUG = "charla-anexos-2026-06";
const INS_COLS = {
  gridTemplateColumns: "1.4fr 1.7fr 1fr 1.1fr 1.4fr 1fr 0.7fr",
};

function _insFecha(r, campo = "created_at") {
  return (r[campo] || "").slice(0, 16).replace("T", " ");
}

// Escapa una celda CSV y neutraliza fórmulas (CSV injection): los datos vienen de formularios públicos.
export function _csvEsc(v) {
  let s = String(v ?? "");
  if (/^[=+\-@\t\r]/.test(s)) s = "'" + s;
  return /[",\n\r;]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
}

// Descarga filas como CSV (UTF-8 con BOM para que Excel lea los acentos).
function _descargarCsv(archivo, headers, filas) {
  const lines = [headers.join(","), ...filas.map((f) => f.map(_csvEsc).join(","))];
  const blob = new Blob(["﻿" + lines.join("\r\n")], {
    type: "text/csv;charset=utf-8;",
  });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = archivo;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 30000);
}

function descargarInscritosCsv(rows) {
  _descargarCsv(
    "inscritos_charla_anexos.csv",
    ["Nombre", "Email", "Celular", "Cedula/RUC", "Empresa", "Fecha", "Email enviado", "Aviso enviado"],
    rows.map((r) => [
      r.nombre, r.email, r.telefono_e164, r.documento, r.empresa,
      _insFecha(r),
      r.email_enviado ? "si" : "no",
      r.aviso_interno_enviado ? "si" : "no",
    ])
  );
}

function Inscripciones() {
  const [rows, setRows] = useState([]);
  const [busy, setBusy] = useState(true);
  const [err, setErr] = useState("");
  const [q, setQ] = useState("");

  const reload = useCallback(async () => {
    setBusy(true);
    setErr("");
    try {
      setRows(await api.listEventRegistrations(CHARLA_SLUG));
    } catch (e) {
      setErr(e.message);
    } finally {
      setBusy(false);
    }
  }, []);
  useEffect(() => {
    reload();
  }, [reload]);

  const term = q.trim().toLowerCase();
  const filtered = term
    ? rows.filter((r) =>
        `${r.nombre} ${r.email} ${r.empresa} ${r.documento}`
          .toLowerCase()
          .includes(term)
      )
    : rows;

  const meta = term
    ? `${filtered.length} de ${rows.length}`
    : `${rows.length} registro(s)`;

  return (
    <>
      <ViewHead code="INS" title="Inscripciones a charlas"
        sub="Inscritos a la charla de Anexos Tributarios." />
      <Panel title="Inscritos" meta={meta}>
        <div className="row-form" style={{ marginBottom: 12 }}>
          <input
            placeholder="Buscar por nombre, email, empresa o RUC…"
            value={q}
            onChange={(e) => setQ(e.target.value)}
          />
          <button className="btn ghost" onClick={reload} disabled={busy}>
            {busy ? "Cargando…" : "Actualizar"}
          </button>
          <button
            className="btn primary"
            onClick={() => descargarInscritosCsv(filtered)}
            disabled={busy || filtered.length === 0}
            title="Descargar la lista (se abre en Excel)"
          >
            ⇩ Descargar Excel/CSV
          </button>
        </div>
        {err && <div className="err">{err}</div>}
        {filtered.length > 0 ? (
          <div style={{ overflowX: "auto" }}>
            <div className="table" style={{ minWidth: 920 }}>
              <div className="tr th" style={INS_COLS}>
                <span>Nombre</span>
                <span>Email</span>
                <span>Celular</span>
                <span>Cédula/RUC</span>
                <span>Empresa</span>
                <span>Fecha</span>
                <span>Envíos</span>
              </div>
              {filtered.map((r) => (
                <div className="tr" key={r.id} style={INS_COLS}>
                  <span>{r.nombre}</span>
                  <span className="muted">{r.email}</span>
                  <span className="muted">{r.telefono_e164}</span>
                  <span className="muted">{r.documento}</span>
                  <span className="muted">{r.empresa}</span>
                  <span className="muted">{_insFecha(r)}</span>
                  <span className="muted">
                    {r.email_enviado ? "✉️" : "—"}
                    {r.aviso_interno_enviado ? " 🔔" : ""}
                  </span>
                </div>
              ))}
            </div>
          </div>
        ) : (
          !busy && (
            <div className="notice">
              {rows.length === 0
                ? "Aún no hay inscritos."
                : "Sin resultados para la búsqueda."}
            </div>
          )
        )}
      </Panel>
    </>
  );
}

/* ---------------- Cuentas de recursos gratuitos (staff lee; admin modifica) ---------------- */
export const RECURSOS_CATALOGO = [
  { slug: "ir-personas-naturales-2026", label: "IR Personas Naturales", corto: "IR PN" },
  { slug: "anticipo-ir-2026", label: "Anticipo IR", corto: "Anticipo" },
];
const [, RECURSO_ANTICIPO] = RECURSOS_CATALOGO;
const REC_COLS = {
  gridTemplateColumns: "1.3fr 1.2fr 1.7fr 1fr 1fr 0.8fr 0.8fr 0.9fr 1.9fr",
};
const SOLO_ADMIN = "Solo administradores";

export const RECURSO_CSV_HEADERS = [
  "Nombre", "Empresa", "Email", "Fecha registro", "Último ingreso",
  ...RECURSOS_CATALOGO.map((c) => `Acceso ${c.corto}`), "Estado", "Consentimiento",
];
export function recursoCuentaCsvFila(r) {
  const acc = r.accesos || [];
  return [
    r.nombre, r.empresa, r.email, _insFecha(r), _insFecha(r, "ultimo_ingreso_at"),
    ...RECURSOS_CATALOGO.map((c) => (acc.includes(c.slug) ? "si" : "no")),
    r.activo ? "Activa" : "Desactivada",
    _insFecha(r, "consentimiento_at"),
  ];
}

function RecursosCuentas({ isAdmin }) {
  const [rows, setRows] = useState([]);
  const [busy, setBusy] = useState(true);
  const [err, setErr] = useState("");
  const [q, setQ] = useState("");
  // Acciones en curso por control: "id:slug" | "id:activo" | "id:reset"
  const [pending, setPending] = useState(() => new Set());
  const marcar = (k, on) =>
    setPending((prev) => {
      const next = new Set(prev);
      if (on) next.add(k); else next.delete(k);
      return next;
    });
  // Resetear clave: mismo patrón que Cuentas (askAssign / pwDone)
  const [pwAssign, setPwAssign] = useState(null); // cuenta a resetear
  const [pwValue, setPwValue] = useState("");
  const [pwConfirm, setPwConfirm] = useState("");
  const [pwMail, setPwMail] = useState(false);
  const [pwErr, setPwErr] = useState("");
  const [pwBusy, setPwBusy] = useState(false);
  const [pwDone, setPwDone] = useState(null); // { email, temp_password, note }

  const reload = useCallback(async () => {
    setBusy(true);
    setErr("");
    try {
      setRows(await api.listRecursoCuentas());
    } catch (e) {
      setErr(e.message);
    } finally {
      setBusy(false);
    }
  }, []);
  useEffect(() => {
    reload();
  }, [reload]);

  const patch = (id, cambios) =>
    setRows((rs) => rs.map((r) => (r.id === id ? { ...r, ...cambios } : r)));

  async function toggleAcceso(r, slug) {
    const k = `${r.id}:${slug}`;
    if (pending.has(k)) return;
    const on = !(r.accesos || []).includes(slug);
    setErr(""); marcar(k, true);
    try {
      const res = await api.setRecursoAcceso(r.id, slug, on);
      patch(r.id, { accesos: res.accesos });
    } catch (e) { setErr(e.message); }
    finally { marcar(k, false); }
  }
  async function toggleActivo(r) {
    const k = `${r.id}:activo`;
    if (pending.has(k)) return;
    const next = !r.activo;
    if (!window.confirm(`¿${next ? "Activar" : "Desactivar"} la cuenta de ${r.email}?`)) return;
    setErr(""); marcar(k, true);
    try {
      const res = await api.setRecursoActivo(r.id, next);
      patch(r.id, { activo: res.activo });
    } catch (e) { setErr(e.message); }
    finally { marcar(k, false); }
  }
  function closeReset() {
    setPwValue(""); setPwConfirm(""); setPwMail(false); setPwErr("");
    setPwAssign(null);
  }
  function askReset(r) {
    setErr(""); setPwDone(null);
    setPwValue(""); setPwConfirm(""); setPwMail(false); setPwErr("");
    setPwAssign(r);
  }
  async function confirmReset() {
    if (pwBusy) return;
    if (pwValue || pwConfirm) {
      if (pwValue.length < 8) { setPwErr("La clave debe tener al menos 8 caracteres."); return; }
      if (pwValue !== pwConfirm) { setPwErr("Las claves no coinciden."); return; }
    }
    const k = `${pwAssign.id}:reset`;
    setPwBusy(true); setPwErr(""); marcar(k, true);
    try {
      setPwDone(await api.resetRecursoClave(pwAssign.id, pwValue || null, pwMail));
      closeReset();
    } catch (e) { setPwErr(e.message); }
    finally { setPwBusy(false); marcar(k, false); }
  }

  const term = q.trim().toLowerCase();
  const filtered = term
    ? rows.filter((r) => `${r.nombre} ${r.email} ${r.empresa}`.toLowerCase().includes(term))
    : rows;
  const conAnticipo = rows.filter((r) => (r.accesos || []).includes(RECURSO_ANTICIPO.slug)).length;
  const meta = term
    ? `${filtered.length} de ${rows.length}`
    : `${rows.length} cuenta(s) · ${conAnticipo} con acceso al ${RECURSO_ANTICIPO.corto}`;

  const descargar = () =>
    _descargarCsv("cuentas_recursos.csv", RECURSO_CSV_HEADERS, filtered.map(recursoCuentaCsvFila));

  return (
    <>
      <ViewHead code="REC" title="Cuentas de recursos gratuitos"
        sub="Personas con cuenta en recursos.audit-ia.ec · accesos por recurso y claves." />

      {pwAssign && (
        <div onClick={() => !pwBusy && closeReset()}
          style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,.6)",
            display: "flex", alignItems: "center", justifyContent: "center", zIndex: 1000 }}>
          <div onClick={(e) => e.stopPropagation()}
            style={{ background: "var(--panel, #0a2342)", color: "var(--text, #e8eef6)",
              border: "1px solid var(--border, #21456e)", borderRadius: 12, padding: 24,
              width: 440, maxWidth: "92vw", boxShadow: "0 20px 60px rgba(0,0,0,.5)" }}>
            <h3 style={{ marginTop: 0 }}>🔑 Resetear clave</h3>
            <p className="muted">
              Cuenta: <b>{pwAssign.email}</b>. Escriba la clave que tendrá esta cuenta
              (mín. 8 caracteres) o deje ambos campos vacíos para generar una automáticamente.
            </p>
            <label>Nueva clave</label>
            <input type="text" value={pwValue} autoFocus disabled={pwBusy}
              onChange={(e) => setPwValue(e.target.value)} />
            <label>Confirmar clave</label>
            <input type="text" value={pwConfirm} disabled={pwBusy}
              onChange={(e) => setPwConfirm(e.target.value)}
              onKeyDown={(e) => { if (e.key === "Enter") confirmReset(); }} />
            <label style={{ display: "flex", alignItems: "center", gap: 8, marginTop: 10 }}>
              <input type="checkbox" checked={pwMail} disabled={pwBusy}
                onChange={(e) => setPwMail(e.target.checked)} />
              <span>Enviar la clave por correo a la persona</span>
            </label>
            {pwErr && <div className="err" style={{ marginTop: 8 }}>{pwErr}</div>}
            <div style={{ display: "flex", gap: 8, marginTop: 16 }}>
              <button className="btn" onClick={confirmReset} disabled={pwBusy}>
                {pwBusy ? "Reseteando…" : "Resetear clave"}
              </button>
              <button className="btn ghost" onClick={closeReset} disabled={pwBusy}>
                Cancelar
              </button>
            </div>
          </div>
        </div>
      )}
      {pwDone && (
        <div onClick={() => setPwDone(null)}
          style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,.6)",
            display: "flex", alignItems: "center", justifyContent: "center", zIndex: 1000 }}>
          <div onClick={(e) => e.stopPropagation()}
            style={{ background: "var(--panel, #0a2342)", color: "var(--text, #e8eef6)",
              border: "1px solid var(--border, #21456e)", borderRadius: 12, padding: 24,
              width: 440, maxWidth: "92vw", boxShadow: "0 20px 60px rgba(0,0,0,.5)" }}>
            <h3 style={{ marginTop: 0 }}>✅ Clave asignada</h3>
            <p className="muted">
              Cuenta: <b>{pwDone.email}</b>. {pwDone.note}
            </p>
            <pre style={{ fontSize: 18, userSelect: "all" }}>{pwDone.temp_password}</pre>
            <button className="btn" onClick={() => setPwDone(null)}>Entendido</button>
          </div>
        </div>
      )}

      <Panel title="Cuentas" meta={meta}>
        <div className="row-form" style={{ marginBottom: 12 }}>
          <input
            placeholder="Buscar por nombre, email o empresa…"
            value={q}
            onChange={(e) => setQ(e.target.value)}
          />
          <button className="btn ghost" onClick={reload} disabled={busy}>
            {busy ? "Cargando…" : "Actualizar"}
          </button>
          <button
            className="btn primary"
            onClick={descargar}
            disabled={busy || filtered.length === 0}
            title="Descarga lo que se ve en la lista (se abre en Excel)"
          >
            ⇩ Descargar Excel/CSV
          </button>
        </div>
        {err && <div className="err">{err}</div>}
        {filtered.length > 0 ? (
          <div style={{ overflowX: "auto" }}>
            <div className="table" style={{ minWidth: 1180 }}>
              <div className="tr th" style={REC_COLS}>
                <span>Nombre</span>
                <span>Empresa</span>
                <span>Correo</span>
                <span>Registro</span>
                <span>Último ingreso</span>
                {RECURSOS_CATALOGO.map((c) => <span key={c.slug}>{c.label}</span>)}
                <span>Estado</span>
                <span>Acciones</span>
              </div>
              {filtered.map((r) => (
                <div className="tr" key={r.id} style={REC_COLS}>
                  <span>{r.nombre}</span>
                  <span className="muted">{r.empresa}</span>
                  <span className="muted">{r.email}</span>
                  <span className="muted">{_insFecha(r)}</span>
                  <span className="muted">{_insFecha(r, "ultimo_ingreso_at") || "—"}</span>
                  {RECURSOS_CATALOGO.map((c) => (
                    <span key={c.slug}>
                      <input
                        type="checkbox"
                        aria-label={`${c.label} · ${r.email}`}
                        title={isAdmin ? c.label : SOLO_ADMIN}
                        checked={(r.accesos || []).includes(c.slug)}
                        disabled={!isAdmin || pending.has(`${r.id}:${c.slug}`)}
                        onChange={() => toggleAcceso(r, c.slug)}
                      />
                    </span>
                  ))}
                  <span style={r.activo ? undefined : { color: "var(--danger)" }}>
                    {r.activo ? "Activa" : "Desactivada"}
                  </span>
                  <span style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                    <button className="btn ghost" onClick={() => askReset(r)}
                      disabled={!isAdmin || pending.has(`${r.id}:reset`)}
                      title={isAdmin ? undefined : SOLO_ADMIN}>
                      Resetear clave
                    </button>
                    <button className="btn ghost" onClick={() => toggleActivo(r)}
                      disabled={!isAdmin || pending.has(`${r.id}:activo`)}
                      title={isAdmin ? undefined : SOLO_ADMIN}>
                      {r.activo ? "Desactivar" : "Activar"}
                    </button>
                  </span>
                </div>
              ))}
            </div>
          </div>
        ) : (
          !busy && !err && (
            <div className="notice">
              {rows.length === 0 ? "Aún no hay cuentas." : "Sin resultados para la búsqueda."}
            </div>
          )
        )}
      </Panel>
    </>
  );
}

/* ---------------- Cuentas de Aplicaciones AUDIT-IA (admin) ---------------- */
function AppAccounts() {
  const [apps, setApps] = useState([]);       // catálogo de apps
  const [rows, setRows] = useState([]);
  const [busy, setBusy] = useState(true);
  const [err, setErr] = useState("");
  const [q, setQ] = useState("");
  const [pending, setPending] = useState(() => new Set());
  const marcar = (k, on) =>
    setPending((p) => { const n = new Set(p); if (on) n.add(k); else n.delete(k); return n; });
  // Alta
  const [nEmail, setNEmail] = useState("");
  const [nName, setNName] = useState("");
  const [nClient, setNClient] = useState("");
  const [nApps, setNApps] = useState(() => new Set());
  const [nPass, setNPass] = useState("");
  const [nSendEmail, setNSendEmail] = useState(true);
  const [creating, setCreating] = useState(false);
  const [done, setDone] = useState(null); // { email, temp_password, email_sent, manual }
  // Modal de reset de clave (cuenta existente): permite fijar una clave elegida
  const [rst, setRst] = useState(null); // { row, pass, sendEmail, busy }

  const reload = useCallback(async () => {
    setBusy(true); setErr("");
    try {
      const [cat, list] = await Promise.all([api.appsCatalog(), api.listAppAccounts()]);
      setApps(cat); setRows(list);
    } catch (e) { setErr(e.message); } finally { setBusy(false); }
  }, []);
  useEffect(() => { reload(); }, [reload]);

  const patch = (id, cambios) => setRows((rs) => rs.map((r) => (r.id === id ? { ...r, ...cambios } : r)));

  async function toggleApp(r, key) {
    const k = `${r.id}:${key}`; if (pending.has(k)) return;
    const has = (r.apps || []).includes(key);
    const apps2 = has ? (r.apps || []).filter((a) => a !== key) : [...(r.apps || []), key];
    setErr(""); marcar(k, true);
    try { const res = await api.updateAppAccount(r.id, { apps: apps2 }); patch(r.id, { apps: res.apps }); }
    catch (e) { setErr(e.message); } finally { marcar(k, false); }
  }
  async function toggleActivo(r) {
    const k = `${r.id}:activo`; if (pending.has(k)) return;
    const next = !r.is_active;
    if (!window.confirm(`¿${next ? "Activar" : "Desactivar"} la cuenta ${r.email}?`)) return;
    setErr(""); marcar(k, true);
    try { const res = await api.updateAppAccount(r.id, { is_active: next }); patch(r.id, { is_active: res.is_active }); }
    catch (e) { setErr(e.message); } finally { marcar(k, false); }
  }
  function abrirReset(r) {
    if (pending.has(`${r.id}:reset`)) return;
    setErr("");
    setRst({ row: r, pass: "", sendEmail: true, busy: false });
  }
  async function confirmarReset() {
    if (!rst || rst.busy) return;
    const manual = rst.pass.trim();
    if (manual && manual.length < 8) { setErr("La clave debe tener al menos 8 caracteres (o déjala vacía para generar una automática)."); return; }
    const r = rst.row; const k = `${r.id}:reset`;
    setErr(""); setRst({ ...rst, busy: true }); marcar(k, true);
    try {
      const res = await api.resetAppAccountPassword(r.id, manual || undefined, rst.sendEmail);
      setRst(null);
      setDone({ email: r.email, temp_password: res.temp_password, email_sent: res.email_sent, manual: !!res.manual });
    } catch (e) { setErr(e.message); setRst((s) => (s ? { ...s, busy: false } : s)); }
    finally { marcar(k, false); }
  }
  async function borrar(r) {
    const k = `${r.id}:del`; if (pending.has(k)) return;
    if (!window.confirm(`¿Eliminar la cuenta ${r.email}? No se puede deshacer.`)) return;
    setErr(""); marcar(k, true);
    try { await api.deleteAppAccount(r.id); setRows((rs) => rs.filter((x) => x.id !== r.id)); }
    catch (e) { setErr(e.message); } finally { marcar(k, false); }
  }
  async function crear() {
    if (creating) return;
    if (!nEmail.trim() || !nEmail.includes("@")) { setErr("Escribe un correo válido."); return; }
    const manual = nPass.trim();
    if (manual && manual.length < 8) { setErr("La clave debe tener al menos 8 caracteres (o déjala vacía para generarla)."); return; }
    setErr(""); setCreating(true);
    try {
      const res = await api.createAppAccount({
        email: nEmail.trim(), display_name: nName.trim(), client_label: nClient.trim(), apps: [...nApps],
        send_email: nSendEmail, password: manual || undefined,
      });
      setDone({ email: res.account.email, temp_password: res.temp_password, email_sent: res.email_sent, manual: !!manual });
      setNEmail(""); setNName(""); setNClient(""); setNApps(new Set()); setNPass("");
      reload();
    } catch (e) { setErr(e.message); } finally { setCreating(false); }
  }
  const toggleNApp = (key) =>
    setNApps((s) => { const n = new Set(s); if (n.has(key)) n.delete(key); else n.add(key); return n; });

  const term = q.trim().toLowerCase();
  const filtered = term
    ? rows.filter((r) => `${r.email} ${r.display_name || ""} ${r.client_label || ""}`.toLowerCase().includes(term))
    : rows;
  const meta = `${filtered.length}${term ? ` de ${rows.length}` : ""} cuenta(s) · ${apps.length} app(s) en el catálogo`;

  return (
    <>
      <ViewHead code="APP" title="Cuentas de Aplicaciones AUDIT-IA"
        sub="Cuentas de login de las apps (AUDIT SOUND y futuras), independientes del portal de auditoría. Marca a qué app puede entrar cada cuenta." />

      {done && (
        <div onClick={() => setDone(null)}
          style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,.6)",
            display: "flex", alignItems: "center", justifyContent: "center", zIndex: 1000 }}>
          <div onClick={(e) => e.stopPropagation()}
            style={{ background: "var(--panel, #0a2342)", color: "var(--text, #e8eef6)",
              border: "1px solid var(--border, #21456e)", borderRadius: 12, padding: 24,
              width: 440, maxWidth: "92vw", boxShadow: "0 20px 60px rgba(0,0,0,.5)" }}>
            <h3 style={{ marginTop: 0 }}>✅ Clave de la cuenta</h3>
            <p className="muted">
              Cuenta: <b>{done.email}</b>. {done.manual ? "Es la clave que definiste; puede cambiarla luego si quiere." : "Deberá cambiarla al entrar a AUDIT SOUND."}
            </p>
            <pre style={{ fontSize: 18, userSelect: "all" }}>{done.temp_password}</pre>
            <p className="muted" style={{ fontSize: 13 }}>
              {done.email_sent === true
                ? "📧 Enviado por correo a la persona con su usuario y clave."
                : done.email_sent === false
                ? "⚠️ No se pudo enviar el correo (revisa RESEND_API_KEY en el backend). Entrega la clave manualmente."
                : "El correo no se envió (clave fija o envío desactivado). Entrega la clave manualmente."}
            </p>
            <button className="btn" onClick={() => setDone(null)}>Entendido</button>
          </div>
        </div>
      )}

      {rst && (
        <div onClick={() => !rst.busy && setRst(null)}
          style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,.6)",
            display: "flex", alignItems: "center", justifyContent: "center", zIndex: 1000 }}>
          <div onClick={(e) => e.stopPropagation()}
            style={{ background: "var(--panel, #0a2342)", color: "var(--text, #e8eef6)",
              border: "1px solid var(--border, #21456e)", borderRadius: 12, padding: 24,
              width: 460, maxWidth: "92vw", boxShadow: "0 20px 60px rgba(0,0,0,.5)" }}>
            <h3 style={{ marginTop: 0 }}>🔑 Resetear / cambiar clave</h3>
            <p className="muted">
              Cuenta: <b>{rst.row.email}</b>. Escribe la clave que quieras asignar
              (mín. 8 caracteres) o déjala vacía para generar una automática.
            </p>
            <input type="text" autoComplete="off" placeholder="Nueva clave (vacío = se genera)"
              value={rst.pass} onChange={(e) => setRst({ ...rst, pass: e.target.value })}
              onKeyDown={(e) => { if (e.key === "Enter") confirmarReset(); }}
              style={{ width: "100%", boxSizing: "border-box", marginBottom: 10 }} autoFocus />
            <label style={{ display: "flex", alignItems: "center", gap: 6, margin: "2px 0 14px" }}>
              <input type="checkbox" checked={rst.sendEmail}
                onChange={(e) => setRst({ ...rst, sendEmail: e.target.checked })} />
              <span>Enviar la clave por correo a la persona</span>
            </label>
            <div style={{ display: "flex", gap: 8 }}>
              <button className="btn primary" onClick={confirmarReset} disabled={rst.busy}>
                {rst.busy ? "Guardando…" : (rst.pass.trim() ? "Asignar clave" : "Generar clave")}
              </button>
              <button className="btn ghost" onClick={() => setRst(null)} disabled={rst.busy}>Cancelar</button>
            </div>
            {err && <div className="err" style={{ marginTop: 8 }}>{err}</div>}
          </div>
        </div>
      )}

      <Panel title="Crear cuenta de aplicación" max={720}>
        <div className="row-form" style={{ gap: 8, flexWrap: "wrap" }}>
          <input placeholder="correo@cliente.com" value={nEmail} onChange={(e) => setNEmail(e.target.value)} />
          <input placeholder="Nombre (opcional)" value={nName} onChange={(e) => setNName(e.target.value)} />
          <input placeholder="Cliente/empresa (opcional)" value={nClient} onChange={(e) => setNClient(e.target.value)} />
          <input type="text" autoComplete="off" placeholder="Clave (opcional · mín. 8 · vacío = se genera)"
            value={nPass} onChange={(e) => setNPass(e.target.value)}
            title="Si la escribes, esa será la clave y no se forzará el cambio al entrar. Si la dejas vacía, el sistema genera una temporal." />
        </div>
        <div style={{ display: "flex", gap: 14, flexWrap: "wrap", margin: "10px 0" }}>
          {apps.map((a) => (
            <label key={a.key} style={{ display: "flex", alignItems: "center", gap: 6 }} title={a.description}>
              <input type="checkbox" checked={nApps.has(a.key)} onChange={() => toggleNApp(a.key)} />
              <span>{a.label}</span>
            </label>
          ))}
        </div>
        <label style={{ display: "flex", alignItems: "center", gap: 6, margin: "2px 0 12px" }}
          title="Envía al cliente, por correo, su usuario y la clave temporal (mismo mecanismo que Recursos).">
          <input type="checkbox" checked={nSendEmail} onChange={(e) => setNSendEmail(e.target.checked)} />
          <span>Enviar acceso por correo a la persona</span>
        </label>
        <button className="btn primary" onClick={crear} disabled={creating}>
          {creating ? "Creando…" : "Crear cuenta y generar clave"}
        </button>
        {err && <div className="err" style={{ marginTop: 8 }}>{err}</div>}
      </Panel>

      <Panel title="Cuentas" meta={meta}>
        <div className="row-form" style={{ marginBottom: 12 }}>
          <input placeholder="Buscar por correo, nombre o cliente…" value={q} onChange={(e) => setQ(e.target.value)} />
          <button className="btn ghost" onClick={reload} disabled={busy}>{busy ? "Cargando…" : "Actualizar"}</button>
        </div>
        {filtered.length > 0 ? (
          <div style={{ overflowX: "auto" }}>
            <table className="tbl">
              <thead>
                <tr>
                  <th>Cuenta</th><th>Cliente</th>
                  {apps.map((a) => <th key={a.key} style={{ textAlign: "center" }}>{a.label}</th>)}
                  <th style={{ textAlign: "center" }}>Activa</th><th>Acciones</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((r) => (
                  <tr key={r.id} style={{ opacity: r.is_active ? 1 : 0.55 }}>
                    <td>
                      <div><b>{r.email}</b></div>
                      {r.display_name && <div className="muted">{r.display_name}</div>}
                    </td>
                    <td className="muted">{r.client_label || "—"}</td>
                    {apps.map((a) => (
                      <td key={a.key} style={{ textAlign: "center" }}>
                        <input type="checkbox" checked={(r.apps || []).includes(a.key)}
                          disabled={pending.has(`${r.id}:${a.key}`)} onChange={() => toggleApp(r, a.key)} />
                      </td>
                    ))}
                    <td style={{ textAlign: "center" }}>
                      <input type="checkbox" checked={r.is_active}
                        disabled={pending.has(`${r.id}:activo`)} onChange={() => toggleActivo(r)} />
                    </td>
                    <td>
                      <button className="btn sm" onClick={() => abrirReset(r)} disabled={pending.has(`${r.id}:reset`)}>Reset clave</button>{" "}
                      <button className="btn sm ghost" onClick={() => borrar(r)} disabled={pending.has(`${r.id}:del`)}>Eliminar</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="muted">{busy ? "Cargando…" : "Aún no hay cuentas de aplicación. Crea la primera arriba."}</div>
        )}
        {err && <div className="err" style={{ marginTop: 8 }}>{err}</div>}
      </Panel>
    </>
  );
}

/* ---------------- Command Center Shell ---------------- */
export default function App() {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [section, setSection] = useState("ADV");
  const [navOpen, setNavOpen] = useState(false);
  const [theme, setTheme] = useTheme();
  const [hp, setHp] = useState({ state: "idle", data: null });
  const [headerSearch, setHeaderSearch] = useState("");
  const [ctx, setCtx] = useState(null);
  const [wsOpen, setWsOpen] = useState(false);

  const loadMe = useCallback(async () => {
    if (!api.getToken()) { setUser(null); setLoading(false); return; }
    try { setUser(await api.me()); }
    catch { api.clearSession(); setUser(null); }
    finally { setLoading(false); }
  }, []);

  const loadContext = useCallback(async () => {
    try { setCtx(await api.getMyContext()); }
    catch { setCtx(null); }
  }, []);

  useEffect(() => { loadMe(); }, [loadMe]);

  useEffect(() => {
    if (!user) { setCtx(null); return; }
    let alive = true;
    api.health()
      .then((d) => alive && setHp({ state: "ok", data: d }))
      .catch(() => alive && setHp({ state: "bad", data: null }));
    loadContext();
    return () => { alive = false; };
  }, [user, loadContext]);

  async function pickProject(pid) {
    setWsOpen(false);
    try {
      const next = await api.setActiveProject(pid);
      setCtx(next);
      if (pid && next.active_project?.module_code) {
        setSection(next.active_project.module_code);
      }
    } catch (e) { /* silencioso, ya vendrá un refresh */ }
  }

  if (loading)
    return <div className="login-wrap"><span className="muted">Inicializando Command Center…</span></div>;
  if (!user) return <Login onLogged={loadMe} />;

  const isAdmin = user.role === "admin";
  // Operadores del Command Center (admin o user). Tienen las mismas capacidades
  // de trabajo que el admin; la excepción admin-only es la gestión de cuentas.
  const isStaff = user.role === "admin" || user.role === "user";

  const OPS = [
    { id: "dashboard", code: "DSH", label: "Centro de Operaciones" },
    { id: "documents", code: "DOC", label: "Documentos" },
    { id: "runner", code: "RUN", label: "Motor de Ejecución", staff: true },
    { id: "workspaces", code: "WKS", label: "Workspaces", staff: true },
    { id: "inscripciones", code: "INS", label: "Inscripciones", staff: true },
    { id: "recursos", code: "REC", label: "Recursos", staff: true },
    { id: "users", code: "USR", label: "Cuentas", admin: true },
    { id: "app_accounts", code: "APP", label: "Cuentas AUDIT-IA", admin: true },
    { id: "profile", code: "PRF", label: "Mi Perfil", staff: true },
    { id: "security", code: "SEC", label: "Seguridad" },
  ].filter((n) => (!n.admin || isAdmin) && (!n.staff || isStaff));

  const moduleActive = MODULES.find((m) => m.id === section);
  const opActive = OPS.find((o) => o.id === section);
  const crumb = moduleActive
    ? { code: moduleActive.id, label: moduleActive.label }
    : { code: opActive?.code, label: opActive?.label };

  function go(id) { setSection(id); setNavOpen(false); }

  function render() {
    if (moduleActive)
      return (
        <CognitiveWorkspace
          user={user}
          module={moduleActive}
          ctx={ctx}
          isAdmin={isAdmin}
          isStaff={isStaff}
          goDocs={() => go("documents")}
          goRunner={() => go("runner")}
        />
      );
    switch (section) {
      case "runner": return isStaff ? <Runner /> : <Dashboard user={user} health={hp} />;
      case "users": return isAdmin ? <Users /> : <Dashboard user={user} health={hp} />;
      case "app_accounts": return isAdmin ? <AppAccounts /> : <Dashboard user={user} health={hp} />;
      case "workspaces":
        return isStaff
          ? <Workspaces onContextChanged={loadContext} />
          : <Dashboard user={user} health={hp} />;
      case "inscripciones":
        return isStaff ? <Inscripciones /> : <Dashboard user={user} health={hp} />;
      case "recursos":
        return isStaff ? <RecursosCuentas isAdmin={isAdmin} /> : <Dashboard user={user} health={hp} />;
      case "profile":
        return isStaff ? <Profile user={user} /> : <Dashboard user={user} health={hp} />;
      case "security": return <Security user={user} />;
      case "documents": return (
        <><ViewHead code="DOC" title="Generación Documental"
          sub="PDF, Word, Excel y PowerPoint vía el servicio documental." />
        <Documents /></>
      );
      default: return <Dashboard user={user} health={hp} />;
    }
  }

  const ok = hp.state === "ok";

  return (
    <div className="cc">
      {navOpen && <div className="scrim" onClick={() => setNavOpen(false)} />}

      <div className="cc-brand-cell"><CorporateLogo /></div>

      <aside className={`cc-side${navOpen ? " open" : ""}`}>
        <nav className="cc-nav">
          <div className="cc-group-l">Módulos</div>
          {MODULES.map((m) => (
            <button key={m.id}
              className={`cc-node${section === m.id ? " on" : ""}`}
              onClick={() => go(m.id)}>
              <span className="cc-code">{m.id}</span>
              <span className="cc-label">{m.label}</span>
              <span className="cc-chev">›</span>
            </button>
          ))}
          <div className="cc-group-l" style={{ marginTop: 18 }}>Operación</div>
          {OPS.map((o) => (
            <button key={o.id}
              className={`cc-node${section === o.id ? " on" : ""}`}
              onClick={() => go(o.id)}>
              <span className="cc-code">{o.code}</span>
              <span className="cc-label">{o.label}</span>
              <span className="cc-chev">›</span>
            </button>
          ))}
        </nav>
        <div className="cc-side-foot">
          <div className="cc-group-l">Estado del sistema</div>
          <div className="cc-status">
            <span className={`dot ${ok ? "ok" : hp.state === "bad" ? "bad" : "idle"}`} />
            {ok ? "Óptimo" : hp.state === "bad" ? "Backend no disponible" : "Comprobando…"}
          </div>
          <div className="cc-status-sub">
            {ok ? "Servicios operativos" : "—"}
          </div>
        </div>
      </aside>

      <header className="cc-head">
        <button className="cc-burger" onClick={() => setNavOpen((o) => !o)} aria-label="Menú">≡</button>
        <div className="cc-head-title">
          <b>COMMAND CENTER</b>
          <span>Centro de Inteligencia Empresarial</span>
        </div>
        <div className={`cc-ws${wsOpen ? " open" : ""}`}>
          <button
            type="button"
            className="cc-ws-btn"
            onClick={() => setWsOpen((o) => !o)}
            aria-haspopup="listbox"
            aria-expanded={wsOpen}
          >
            <span className="cc-ws-l">Workspace</span>
            <span className="cc-ws-v">
              {ctx?.active_project
                ? `${ctx.active_project.module_code || "—"} · ${ctx.active_project.name}`
                : "Sin proyecto activo"}
            </span>
            <span className="cc-ws-chev">▾</span>
          </button>
          {wsOpen && (
            <div className="cc-ws-pop" role="listbox">
              <button
                className={`cc-ws-opt${!ctx?.active_project ? " on" : ""}`}
                onClick={() => pickProject(null)}
              >
                <b>Sin proyecto activo</b>
                <span>Trabajar fuera de un proyecto</span>
              </button>
              {(ctx?.projects || []).map((p) => (
                <button key={p.id}
                  className={`cc-ws-opt${ctx?.active_project?.id === p.id ? " on" : ""}`}
                  onClick={() => pickProject(p.id)}>
                  <b>{p.name}</b>
                  <span>{p.module_code || "—"} · {p.period_label || "sin período"}</span>
                </button>
              ))}
              {(!ctx?.projects || ctx.projects.length === 0) && (
                <div className="cc-ws-empty">
                  No hay proyectos asignados.{" "}
                  {isStaff && (
                    <button type="button" className="link"
                      onClick={() => { setWsOpen(false); go("workspaces"); }}>
                      Crear uno
                    </button>
                  )}
                </div>
              )}
            </div>
          )}
        </div>
        <div className="cc-search">
          <input
            type="text"
            value={headerSearch}
            onChange={(e) => setHeaderSearch(e.target.value)}
            placeholder="Buscar en AUDIT-IA… (indexación en Fase 2)"
            aria-label="Buscar en AUDIT-IA"
          />
          <kbd>⌘K</kbd>
        </div>
        <div className="cc-head-r">
          <div className="cc-theme-sel" title="Tema de color">
            {THEMES.map((t) => (
              <button
                key={t.id}
                type="button"
                className={`cc-theme-dot${theme === t.id ? " on" : ""}`}
                style={{ background: t.swatch }}
                onClick={() => setTheme(t.id)}
                title={t.label}
                aria-label={`Tema ${t.label}`}
              />
            ))}
          </div>
          <div className="cc-user">
            <span className="cc-user-n">{user.email}</span>
            <span className={`cc-role ${user.role}`}>{user.role}</span>
          </div>
          <button className="btn ghost"
            onClick={() => { api.clearSession(); setUser(null); }}>
            Salir
          </button>
        </div>
      </header>

      <main className="cc-main">
        <div className="cc-work">{render()}</div>
        <aside className="cc-ctx">
          <div className="cc-ctx-h">Contexto activo</div>
          <div className="cc-ctx-card">
            <div className="cc-ctx-k">Operador</div>
            <div className="cc-ctx-v">{user.email}</div>
            <div className="cc-ctx-k">Privilegio</div>
            <div className="cc-ctx-v"><span className={`cc-role ${user.role}`}>{user.role}</span></div>
            <div className="cc-ctx-k">Organización</div>
            <div className="cc-ctx-v">
              {ctx?.organization?.name || <span className="dim">—</span>}
            </div>
            <div className="cc-ctx-k">Nodo activo</div>
            <div className="cc-ctx-v">{crumb.code} · {crumb.label}</div>
            <div className="cc-ctx-k">Cliente</div>
            <div className="cc-ctx-v">
              {ctx?.active_client?.name
                || <span className="dim">Sin cliente asignado</span>}
            </div>
            <div className="cc-ctx-k">Proyecto</div>
            <div className="cc-ctx-v">
              {ctx?.active_project?.name
                || <span className="dim">Sin proyecto activo</span>}
            </div>
            <div className="cc-ctx-k">Período</div>
            <div className="cc-ctx-v">
              {ctx?.active_project?.period_label
                || <span className="dim">—</span>}
            </div>
          </div>
          <TokensPanel llm={hp.data?.llm} />
          <div className="cc-ctx-card">
            <div className="cc-ctx-h2">Tips &amp; acciones</div>
            <ul className="cc-tips">
              <li><b>Sube documentos</b><span>Genera PDF/Word/Excel/PPT server-side.</span></li>
              <li><b>Ejecuta procesos</b><span>Motor Python sandbox (rol admin).</span></li>
              <li><b>Revisa seguridad</b><span>Postura JWT y controles activos.</span></li>
            </ul>
          </div>
          <div className="cc-ctx-card">
            <div className="cc-ctx-h2">Atenciones prioritarias</div>
            <div className="cc-ok-row">
              <span className="dot ok" />
              <div>
                <b>{ok ? "Sin elementos críticos" : "Verificar backend"}</b>
                <span>{ok ? "Todo en orden" : "Salud del API no confirmada"}</span>
              </div>
            </div>
          </div>
        </aside>
      </main>

      <footer className="cc-foot">
        <span><b>AUDIT-IA</b> · v{hp.data?.version || "—"}</span>
        <span className="cc-foot-r">
          <span><span className={`dot ${ok ? "ok" : "idle"}`} /> {ok ? "Operativo" : "—"}</span>
          <span>Auth JWT</span>
          <span>Sandbox Tier 0</span>
          <span className="mono">{new Date().toISOString().slice(0, 16).replace("T", " ")}</span>
        </span>
      </footer>
    </div>
  );
}
