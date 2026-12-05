"""Asistente del portal de clientes: ruteo a Qwen3 (local) con exclude de Claude.

Prueba la lógica de ruteo que habilita "Qwen3 por defecto + cadena
local → gemini → groq → deepseek" sin levantar la app ni la BD.
"""

from backend.app.chat import ruteo
from backend.app.chat.providers import LLMResponse


def test_local_no_fuerza_modelo_de_otro_proveedor(monkeypatch):
    # Con proveedor local NO se debe forzar un ID de otro proveedor: el gateway
    # usa su propio LOCAL_LLM_MODEL. (Antes se mandaba "deepseek-flash" al local.)
    monkeypatch.setenv("AGENTE_PROVEEDOR_CONSULTA", "local")
    prov, modelo = ruteo._proveedor_y_modelo(ruteo.CONSULTA)
    assert prov == "local"
    assert modelo is None


def test_modelo_vacio_se_vuelve_none(monkeypatch):
    monkeypatch.setenv("AGENTE_PROVEEDOR_CONSULTA", "deepseek")
    monkeypatch.setenv("AGENTE_MODELO_CONSULTA", "")
    prov, modelo = ruteo._proveedor_y_modelo(ruteo.CONSULTA)
    assert prov == "deepseek"
    assert modelo is None


def test_responder_agente_pasa_exclude_y_preferir(monkeypatch):
    capturado = {}

    def fake_chat_complete(messages, system=None, *, temperature=None,
                           preferir=None, modelo=None, exclude=()):
        capturado["preferir"] = preferir
        capturado["modelo"] = modelo
        capturado["exclude"] = exclude
        return LLMResponse(content="ok", model="auditia-rutina",
                           tokens_in=1, tokens_out=1)

    monkeypatch.setattr(ruteo, "chat_complete", fake_chat_complete)
    monkeypatch.setenv("AGENTE_PROVEEDOR_CONSULTA", "local")

    r = ruteo.responder_agente(
        [{"role": "user", "content": "¿qué archivo subo?"}],
        system="sys",
        exclude=("anthropic", "openai", "openrouter"),
    )

    assert capturado["preferir"] == "local"       # Qwen3 por defecto
    assert capturado["modelo"] is None            # el local usa su propio modelo
    assert capturado["exclude"] == ("anthropic", "openai", "openrouter")
    assert r.contenido == "ok"
    assert r.modelo_usado == "auditia-rutina"
