"""Registry de herramientas del portal cliente.

Cada tool declara:
- code: string único (ej. "STUB_ECHO", "ICT_2025", "NIIF_9_ECL")
- label, description, category (para el catálogo)
- slots: dict de nombre → {mimes_allowed, required, multi}
- processor: callable(job_id) -> None que el worker invoca, o None para
  herramientas con flujo propio (caso ICT_2025 que tiene su propio
  router /client/ict/* y frontend dedicado en /tools/ICT_2025).

Nuevas tools se añaden registrando aquí. El resto del pipeline es agnóstico.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional


@dataclass(frozen=True)
class SlotConfig:
    mimes_allowed: frozenset[str]
    required: bool = True
    multi: bool = False  # True permite múltiples archivos en el slot


@dataclass(frozen=True)
class ToolConfig:
    code: str
    label: str
    description: str
    category: str
    slots: dict[str, SlotConfig]
    # Processor opcional: las tools "externas" (con dashboard propio como
    # ICT_2025) no usan el pipeline genérico de jobs y no necesitan
    # processor — el frontend navega a su ruta dedicada y la tool gestiona
    # su propio ciclo de vida.
    processor: Optional[Callable[[int], None]] = None
    enabled: bool = True


# Stub processor para validar pipeline end-to-end sin lógica real
def _stub_echo_processor(job_id: int) -> None:
    """Procesador stub: copia el primer input como output.xlsx, marca done."""
    from backend.app.aud.obligaciones_fiscales import file_storage
    from backend.app.aud.obligaciones_fiscales.models import ToolJob
    from backend.app.db.session import SessionLocal

    db = SessionLocal()
    try:
        job = db.get(ToolJob, job_id)
        if job is None:
            return
        job.status = "processing"
        db.commit()

        job_dir = file_storage.job_dir(job_id)
        all_inputs = file_storage.list_inputs(job_dir)
        if not all_inputs:
            job.status = "error"
            job.error_message = "No se encontraron inputs."
            db.commit()
            return

        # Copia byte-a-byte del primer input como output
        out_path = file_storage.output_path(job_dir)
        out_path.write_bytes(all_inputs[0].read_bytes())

        job.status = "done"
        job.summary_json = {"echo_bytes": len(out_path.read_bytes())}
        db.commit()
    finally:
        db.close()


# Processor de la Herramienta Flujo de Efectivo (pipeline genérico de jobs).
# Import a nivel de módulo: flujo.processor NO importa tool_registry, así que
# no hay ciclo. ToolConfig es frozen → el processor debe pasarse al construir.
from backend.app.client_portal.flujo.processor import (  # noqa: E402
    flujo_efectivo_processor as _flujo_efectivo_processor,
)
from backend.app.client_portal.reels.processor import (  # noqa: E402
    reels_processor as _reels_processor,
)


TOOLS: dict[str, ToolConfig] = {
    # =========================================================
    # TRIBUTARIAS
    # =========================================================
    "ICT_2025": ToolConfig(
        code="ICT_2025",
        label="ICT 2025 · Informe de Cumplimiento Tributario",
        description=(
            "Genera los 10 anexos oficiales del Informe de Cumplimiento "
            "Tributario para el SRI (INDICE + A1 a A9) a partir de F-101, "
            "F-104, ATS y balance mapeado del cliente."
        ),
        category="TRIBUTARIAS",
        slots={},  # vacío — gestiona sus propios uploads vía /client/ict/*
        processor=None,  # flujo propio, no pipeline genérico
        enabled=True,
    ),

    # =========================================================
    # NIIF
    # =========================================================
    "NIIF_18_STUDIO": ToolConfig(
        code="NIIF_18_STUDIO",
        label="NIIF 18 Studio · transición NIC 1 → NIIF 18",
        description=(
            "Expediente interactivo de la implementación de NIIF 18: diagnóstico, "
            "homologación del plan de cuentas y conversión preliminar con Cuadra "
            "(estados NIC 1 y NIIF 18 lado a lado, conciliación de MPM, notas, "
            "consolidación y pista de auditoría), más la Biblioteca Normativa NIIF."
        ),
        category="NIIF",
        slots={},  # vacío — dashboard propio en /tools/NIIF_18_STUDIO vía /client/niif18/*
        processor=None,  # flujo propio, no pipeline genérico
        enabled=True,
    ),

    "VALIDADOR_SRI": ToolConfig(
        code="VALIDADOR_SRI",
        label="Validador de coherencia SRI · chequeo previo al ICT",
        description=(
            "Antes de generar el ICT, sube tus F-101, F-103 y F-104 y revisa el "
            "cruce entre ellos: ventas del Renta vs base del IVA, completitud de "
            "los 12 meses y pagos al exterior que exigen ATS. Es un chequeo "
            "informativo; no genera el ICT."
        ),
        category="TRIBUTARIAS",
        slots={},  # vacío — dashboard propio en /tools/VALIDADOR_SRI vía /client/validador-sri/*
        processor=None,  # flujo propio, no pipeline genérico
        enabled=True,
    ),

    # =========================================================
    # DESARROLLO
    # =========================================================
    "FORGE_CONSOLE": ToolConfig(
        code="FORGE_CONSOLE",
        label="Forge Console · Un cerebro, muchos destinos",
        description=(
            "AuditBrain Forge: define una vez el cerebro de tu proyecto "
            "(reglas, memoria, skills) y compílalo al formato nativo de cada "
            "herramienta de IA de código (Claude Code, Cursor, Copilot, Codex, "
            "Gemini CLI, Windsurf)."
        ),
        category="DESARROLLO",
        slots={},  # dashboard propio en /tools/FORGE_CONSOLE vía /client/forge/*
        processor=None,  # flujo propio, no pipeline genérico
        enabled=True,
    ),

    # =========================================================
    # SOCIETARIAS
    # =========================================================
    "FLUJO_EFECTIVO": ToolConfig(
        code="FLUJO_EFECTIVO",
        label="Flujo de Efectivo · Estados Financieros",
        description=(
            "Genera el Estado de Flujo de Efectivo (método indirecto) y los "
            "estados financieros auditables (ESF, ERI, Evolución del Patrimonio, "
            "Movimiento no Efectivo, Formulario 101 e indicadores) a partir de la "
            "balanza homologada (Código Super Cías/SRI) del año anterior y actual."
        ),
        category="SOCIETARIAS",
        slots={
            "balanza_anterior": SlotConfig(
                mimes_allowed=frozenset({
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    "application/vnd.ms-excel.sheet.macroEnabled.12",
                    "application/vnd.ms-excel",
                }),
                required=True,
                multi=False,
            ),
            "balanza_actual": SlotConfig(
                mimes_allowed=frozenset({
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    "application/vnd.ms-excel.sheet.macroEnabled.12",
                    "application/vnd.ms-excel",
                }),
                required=True,
                multi=False,
            ),
            # Opcional: tabla de mapeo Cuenta → Código Super Cías / SRI. Si el
            # cliente la sube, sirve como referencia/validación de la homologación.
            "plan_cuentas": SlotConfig(
                mimes_allowed=frozenset({
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    "application/vnd.ms-excel.sheet.macroEnabled.12",
                    "application/vnd.ms-excel",
                }),
                required=False,
                multi=False,
            ),
        },
        processor=_flujo_efectivo_processor,
        enabled=True,
    ),

    "SOFTWARE_COSTOS": ToolConfig(
        code="SOFTWARE_COSTOS",
        label="Software de Costos",
        description="AuditSmart Costo Global 2026: produccion, inventarios y conciliaciones.",
        category="SOCIETARIAS",
        slots={},
        processor=None,  # Dashboard propio; motor pendiente de integracion.
        enabled=True,
    ),

    # =========================================================
    # MARKETING
    # =========================================================
    "GENERADOR_REELS": ToolConfig(
        code="GENERADOR_REELS",
        label="Generador de Reels · Avatar + Marca",
        description=(
            "Genera un reel de marca (horizontal 16:9 y vertical 9:16) a partir "
            "de un audio de voz: avatar hablando, pantalla con material de apoyo, "
            "logo, subtítulos, intro y música. Corre en el servidor de IA local."
        ),
        category="MARKETING",
        slots={
            "audio": SlotConfig(
                mimes_allowed=frozenset({
                    "audio/mpeg", "audio/mp4", "audio/x-m4a", "audio/aac",
                    "audio/wav", "audio/x-wav", "audio/ogg",
                    "video/mp4", "application/octet-stream",
                }),
                required=True,
                multi=False,
            ),
        },
        processor=_reels_processor,
        enabled=True,
    ),

    # =========================================================
    # TESTING (oculto del catálogo público)
    # =========================================================
    "STUB_ECHO": ToolConfig(
        code="STUB_ECHO",
        label="Stub Echo (testing)",
        description="Herramienta de prueba: copia el archivo subido como output.",
        category="TESTING",
        slots={
            "input": SlotConfig(
                mimes_allowed=frozenset({"application/pdf", "text/plain"}),
                required=True,
                multi=False,
            ),
        },
        processor=_stub_echo_processor,
        enabled=True,
    ),
}


def get_tool(code: str) -> ToolConfig:
    if code not in TOOLS:
        raise KeyError(f"Tool {code} no está registrada.")
    return TOOLS[code]


def list_enabled_tools() -> list[ToolConfig]:
    return [t for t in TOOLS.values() if t.enabled]


# Categorías visibles del catálogo. Orden = orden de presentación.
# Las herramientas dentro de una categoría aún vacía aparecen como
# "Próximamente" en el portal para señalar la hoja de ruta.
# La categoría TESTING existe pero NO se incluye aquí para que no aparezca
# en el catálogo del cliente final (sólo se usa en suites internas).
CATEGORIES = [
    {
        "id": "TRIBUTARIAS",
        "label": "Herramientas Tributarias",
        "description": "Cumplimiento fiscal, declaraciones SRI, anexos, conciliaciones.",
    },
    {
        "id": "NIIF",
        "label": "Herramientas NIIF",
        "description": "Cuentas por cobrar, inventarios, activos fijos, ingresos.",
    },
    {
        "id": "LABORALES",
        "label": "Herramientas Laborales",
        "description": "Nómina, IESS, décimos, utilidades, contratos.",
    },
    {
        "id": "SOCIETARIAS",
        "label": "Herramientas Societarias",
        "description": "Superintendencia, juntas, actas, distribución de utilidades.",
    },
    {
        "id": "GERENCIALES",
        "label": "Reportes Gerenciales",
        "description": "Reportes financieros y gerenciales, KPIs, análisis CFO, dashboards ejecutivos.",
    },
    {
        "id": "DESARROLLO",
        "label": "Desarrollo con IA",
        "description": "AuditBrain Forge — un cerebro, muchos destinos: compila el contexto del proyecto a las herramientas de IA de código.",
    },
    {
        "id": "MARKETING",
        "label": "Marketing y Contenido",
        "description": "Reels de marca con avatar y voz, contenido para redes.",
    },
]
