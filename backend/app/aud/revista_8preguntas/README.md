# Revista de las 8 preguntas — módulos genéricos

Genera el libro Excel de las 8 preguntas (sección «Reunión de Diagnóstico y Matriz de Riesgos»
de la herramienta de Planificación) a partir de los insumos del cliente, sin intervención manual.
La plantilla v1 y los MD de método viven en SharePoint; aquí vive **solo el código, nunca datos
de cliente** (M35).

## Fase 3 — `m_a_ingesta.py` (M-A · lectura de insumos)

Cargador genérico: toma un **input normalizado** y deja llenas las hojas de carga de la plantilla
por **edición XML directa** (preserva gráficos, fórmulas e hipervínculos; openpyxl y LibreOffice
borran referencias de gráficos y por eso no se usan para escribir).

- **Hojas de período** (balance del cliente, íntegro — M63/M66): llenado **posicional** sobre la
  región de datos (hasta la primera fórmula en la columna C). Maneja cuentas sin código y códigos
  duplicados. **M22**: cuenta sin valor → celda vacía, nunca cero. Fórmulas nunca sobrescritas.
- **Tablas concepto×período** (auditados + anexos): escribe por rótulo de concepto, sin tocar
  fórmulas (totales, cuadres, cruces).
- **Fuera de alcance de M-A** (por decisión del socio): la extracción del informe auditado PDF
  (→ M-D), las referencias por código/nombre (→ M-B) y el mapeo cuenta→naturaleza (→ M-C).
  La bandera «Hoja?» (E) y las etiquetas de mapeo son andamiaje estructural (las fija M-F).

### Entrada
```json
{
  "periodos": [{"hoja","tipo","fecha","prorrateo",
                "cuentas":[{"codigo","cuenta","valor"}]}],
  "tablas":   [{"hoja","periodos":[...],"filas":{"<concepto>":[valores...]}}]
}
```
`cargar(plantilla_xlsx, salida_xlsx, data) -> bitacora` (M70).

### Verificación (M20) — hecha offline contra el libro piloto THB v23
Recálculo **forzado** de LibreOffice (OOXMLRecalcMode=0) del resultado y del oráculo:
- **Modelo financiero completo = 0 diferencias** (balances, ESF/ERI Detalle y Resumido, Datos,
  Datos_1A..P4/P6/P7, Mapeo, dashboards, Cruce Informe, Controles, Láminas y Preguntas 2/3/4/6).
- Residuos, todos esperados: PUCE (Datos_P5/Pregunta_5) y Matriz/narrativa vacías (Pregunta_7/8),
  excluidos del genérico a propósito; auditados del informe y ECL (ECP composición, PPE por clase,
  ECL NIIF 9) que llenan M-D y el motor ECL AUD-ECL-01. Ninguno alimenta el modelo computado.

> Los datos reales de THB y el input derivado para la verificación **no se versionan** (M35).

## Pendiente (fases siguientes)
M-B (referencias por código/nombre) + M-C (mapeo automático) · M-D (auditados del informe) ·
M-E (estado por línea de negocio genérico) · M-F (ensamblador + controles) · skill orquestadora.
