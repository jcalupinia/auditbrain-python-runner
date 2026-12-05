import { useEffect, useRef, useState } from "react";
import { toolAssistant } from "../api.js";

/* ============================================================
   Asistente Virtual IA · panel de chat dentro de una herramienta
   Reemplaza el viejo enlace a ChatGPT. Habla con el backend
   (/client/tools/{toolCode}/assistant), que usa el modelo LOCAL
   (Qwen3) por defecto con respaldo a gemini/groq/deepseek.
   Stateless: el historial vive en este componente y se reenvía.
   ============================================================ */

const SALUDO = {
  role: "assistant",
  content:
    "¡Hola! Soy tu Asistente Virtual. Puedo ayudarte a usar esta herramienta: " +
    "qué archivos subir, qué significa cada sección y cómo leer los resultados. " +
    "¿En qué te ayudo?",
};

export default function AssistantDrawer({ toolCode, label = "Asistente Virtual IA" }) {
  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState([]); // turnos reales (sin el saludo)
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const scrollRef = useRef(null);
  const inputRef = useRef(null);

  // Autoscroll al último mensaje.
  useEffect(() => {
    if (scrollRef.current) scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
  }, [messages, loading, open]);

  // Al abrir, enfocar el input.
  useEffect(() => {
    if (open) setTimeout(() => inputRef.current?.focus(), 50);
  }, [open]);

  async function send() {
    const text = input.trim();
    if (!text || loading) return;
    const next = [...messages, { role: "user", content: text }];
    setMessages(next);
    setInput("");
    setLoading(true);
    setError(null);
    try {
      // Acota el historial enviado para no reventar la ventana del modelo.
      const r = await toolAssistant(toolCode, next.slice(-20));
      if (r?.provider_error) {
        setError(r.provider_error);
      } else {
        setMessages([...next, { role: "assistant", content: r.reply }]);
      }
    } catch (e) {
      setError(e?.message || "No se pudo contactar al asistente. Intenta de nuevo.");
    } finally {
      setLoading(false);
    }
  }

  function onKeyDown(e) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      send();
    }
  }

  const shown = [SALUDO, ...messages];

  return (
    <>
      {/* Disparador: mismo estilo que los demás chips de la barra */}
      <button
        type="button"
        className="pc-chip"
        onClick={() => setOpen(true)}
        title="Abre el Asistente Virtual IA de esta herramienta"
      >
        <span>🤖</span>
        <span>{label}</span>
      </button>

      {open && (
        <div
          onClick={() => setOpen(false)}
          style={{
            position: "fixed",
            inset: 0,
            background: "rgba(0,0,0,0.35)",
            zIndex: 1000,
          }}
        >
          <div
            onClick={(e) => e.stopPropagation()}
            style={{
              position: "fixed",
              top: 0,
              right: 0,
              height: "100%",
              width: "min(420px, 94vw)",
              background: "var(--panel)",
              borderLeft: "1px solid var(--line)",
              boxShadow: "-8px 0 30px rgba(0,0,0,0.25)",
              display: "flex",
              flexDirection: "column",
            }}
          >
            {/* Header */}
            <div
              style={{
                display: "flex",
                alignItems: "center",
                gap: 10,
                padding: "14px 16px",
                borderBottom: "1px solid var(--line)",
              }}
            >
              <span style={{ fontSize: 20 }}>🤖</span>
              <div style={{ flex: 1 }}>
                <div style={{ fontWeight: 700, color: "var(--accent)" }}>{label}</div>
                <div style={{ fontSize: 11, color: "var(--text-soft)" }}>
                  Te ayuda a usar la herramienta · no da dictámenes
                </div>
              </div>
              <button
                type="button"
                className="pc-chip"
                onClick={() => setOpen(false)}
                title="Cerrar"
                style={{ padding: "4px 10px" }}
              >
                ✕
              </button>
            </div>

            {/* Mensajes */}
            <div ref={scrollRef} style={{ flex: 1, overflowY: "auto", padding: 14 }}>
              {shown.map((m, i) => {
                const mine = m.role === "user";
                return (
                  <div
                    key={i}
                    style={{
                      display: "flex",
                      justifyContent: mine ? "flex-end" : "flex-start",
                      marginBottom: 10,
                    }}
                  >
                    <div
                      style={{
                        maxWidth: "85%",
                        padding: "9px 12px",
                        borderRadius: 12,
                        fontSize: 13,
                        lineHeight: 1.45,
                        whiteSpace: "pre-wrap",
                        wordBreak: "break-word",
                        background: mine ? "var(--accent-dim)" : "var(--panel-2)",
                        border: "1px solid var(--line)",
                        color: "var(--text)",
                      }}
                    >
                      {m.content}
                    </div>
                  </div>
                );
              })}
              {loading && (
                <div style={{ fontSize: 12, color: "var(--text-soft)", padding: "4px 2px" }}>
                  <span style={{ color: "var(--accent)" }}>▶ Analizando…</span>
                </div>
              )}
              {error && (
                <div
                  style={{
                    marginTop: 8,
                    padding: "10px 12px",
                    background: "rgba(255,93,93,0.08)",
                    border: "1px solid rgba(255,93,93,0.4)",
                    borderRadius: 10,
                    color: "var(--danger)",
                    fontSize: 12,
                  }}
                >
                  {error}
                </div>
              )}
            </div>

            {/* Input */}
            <div style={{ padding: 12, borderTop: "1px solid var(--line)" }}>
              <textarea
                ref={inputRef}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={onKeyDown}
                placeholder="Escribe tu pregunta…  (Enter para enviar)"
                rows={2}
                style={{
                  width: "100%",
                  resize: "none",
                  boxSizing: "border-box",
                  padding: "9px 11px",
                  borderRadius: 10,
                  border: "1px solid var(--line)",
                  background: "var(--panel-2)",
                  color: "var(--text)",
                  fontSize: 13,
                  fontFamily: "inherit",
                }}
              />
              <div style={{ display: "flex", justifyContent: "flex-end", marginTop: 8 }}>
                <button
                  type="button"
                  className="pc-chip accent"
                  onClick={send}
                  disabled={loading || !input.trim()}
                  style={{ fontWeight: 700 }}
                >
                  {loading ? "⏳ Enviando…" : "Enviar"}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
