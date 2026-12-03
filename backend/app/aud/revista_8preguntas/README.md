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


## Fase 4 — `m_b_lookup.py` (M-B · referencias por código/nombre)

Convierte las referencias **posicionales** a las hojas de período (`='ESF 2023'!C4`) en
**búsqueda por código** (`=INDEX('ESF 2023'!$C:$C, MATCH("1.1.1.1", 'ESF 2023'!$A:$A, 0))`),
entre hojas y en el bloque de cuadre interno. Robustece el libro a un plan de cuentas reordenado.
`convertir(plantilla_in, plantilla_out) -> stats`. Sin datos de cliente (M35).

**Verificación M20:** fidelidad contra THB = 0 diferencias; **prueba de mutación** (reordenar las
filas del balance) = modelo aguas abajo invariante (0 diferencias) y cuadres en CUADRA, frente a
468 cambios en la versión posicional. Códigos duplicados quedan posicionales (ambiguos) y se reportan.


## Fase 4 — `m_c_mapeo.py` (M-C · mapeo automático de naturalezas)

Clasifica cada cuenta del ERI por **palabra clave del nombre**, según el **Catálogo estándar de
naturalezas de la firma** (anclado a SRI F-101; vive en la Base de Conocimiento de SharePoint).
Propuesta **editable**: el socio aprueba (M23); lo dudoso queda «Sin clasificar» (M37). Costos del
grupo 501 → MOD/MOI/MP/CIF; ingresos → categoría estándar (la línea ordinaria es del cliente).
`clasificar_gasto`, `clasificar_ingreso`, `clasificar_mapeo`. Sin datos de cliente (M35).

**Verificación** (oráculo = Mapeo de THB): gastos **73 %** de naturaleza idéntica al auditor con solo
2 «Sin clasificar»; el resto son las agrupaciones funcionales por bloque de código del auditor, donde
M-C propone la naturaleza más granular (editable). Ingresos **100 % por categoría**. Autoprueba 12/12.

## Fase 5 — `m_d_informe.py` (M-D · extracción del informe auditado)

Lee el **texto del informe auditado** (en producción lo da pdfplumber; aquí el conector M365) y
arma la estructura normalizada de **auditados** que M-A escribe: `ESF auditado`, `EFE auditado`,
`ECP auditado` y `Notas informe`. Extracción **anclada por concepto** (etiquetas estándar NIIF de
la firma, M35), no posicional; números en cualquier formato regional (US `1,159,481.00` y europeo
`1.159.481,00`, paréntesis = negativo, guion = 0 — regla de CLAUDE.md). Lo ausente del EEFF queda
0 en tablas de referencia (M37).

**Regla de ensamble multi-año (clave):** cada columna-año se toma del informe donde ese año es el
**corriente**, no del comparativo restado — así una reclasificación (p. ej. efectivo↔activos
financieros) no contamina el año anterior. El año más antiguo sin informe propio (dic-2022) sale
del **comparativo** del informe más viejo. `assemble(textos, spec) -> tablas` (forma de M-A).

**Verificación M20 (offline, informes reales 2023/2024/2025 del piloto):** las 4 tablas auditado
completas (ESF 21 filas, EFE 13, ECP 12, Notas 19) reproducen el oráculo = **65/65 filas, 0
diferencias**. Integración M-D→M-A→plantilla: 216 celdas, 0 conceptos no encontrados, 0 diferencias;
recálculo LibreOffice sin corrupción ni `#REF!`, 0 errores nuevos. Autoprueba sintética y
`tests/test_revista8_m_d.py` (datos ficticios, M35).

## Fase 6 — `m_e_lineas.py` (M-E · estado por línea de negocio / naturaleza)

Arma las hojas **`Mapeo Ingresos`** y **`Mapeo Gastos`**: una fila por **cuenta hoja** del ERI del
cliente, con código, cuenta, **Línea/Naturaleza** (propuesta por M-C, editable — M23) y los valores
por **fórmula a `'ERI Detalle'!<fila>`** (trazable). Esas dos hojas alimentan los dashboards
`Ingresos por tipo` / `Gastos por tipo` (100% fórmulas). Edición XML directa (M35).

**Reglas de selección (verificadas contra THB: 17 ingresos + 92 gastos):** ingresos = todas las
cuentas hoja del grupo 4; gastos = cuentas hoja del grupo 5 **excepto** participación de
trabajadores e impuesto a la renta/diferido (5.3/5.4, bajo la línea, no son gasto por naturaleza) y
el andamiaje de costos vacío (subtotales SUMIF del 5.1 sin detalle). `construir(plantilla_in,
plantilla_out, cuentas_eri) -> stats`.

**Verificación M20 (offline, THB):** **estructura 100% exacta** — 17 + 92 filas con código, cuenta y
**fila destino de la fórmula** idénticos al oráculo; la Línea/Naturaleza es la propuesta editable de
M-C (ingresos 6/17 porque el oráculo usa nombres de línea propios del cliente; gastos 68/92 ≈ 74 %,
las divergencias son agrupaciones funcionales del auditor). Integración + recálculo LibreOffice:
dashboards `Ingresos/Gastos por tipo` **invariantes** (dif 0), **0 `#REF!` nuevos**, 0 errores nuevos.
Autoprueba sintética y `tests/test_revista8_m_e.py` (datos ficticios, M35).

## Fase 7 — `m_f_ensamblador.py` (M-F · ensamblador + controles)

Orquesta la tubería de punta a punta sobre la plantilla código-robusta (M-B ya aplicado al
maestro): **M-D** (informes → auditados) → **M-A** (períodos + tablas) → **M-E** (Mapeo), y corre
los **controles**. `generar(plantilla, salida, data, informes=None) -> reporte`.

**Controles (`reporte["controles"]`):** cuadre ESF `A = P + Pa` por período (desde el dato de
entrada: cód. `1` vs `2`+`3`), cuentas de gasto `sin_clasificar` de M-C (M37, para el socio) e
integridad del Excel (sin `#REF!`). `AUDITADOS_SPEC` lleva el contrato de las 4 tablas de auditados.

**Verificación M20 (offline, THB punta a punta — 3 informes + ERI/ESF):** los 4 ESF cuadran
(`A=P+Pa`, dif 0); M-A escribe las 6 tablas, M-E el Mapeo 17+92; Excel íntegro, **0 `#REF!`**; tras
recálculo LibreOffice los errores bajan **261 → 58** (al llenar el working se resuelven los
`#DIV/0!`; los 58 `#N/A` son el hueco PUCE/Pregunta 5, aparte); ESF auditado cuadra exacto los 4
años. Con el desempate por grupo padre de M-C (abajo), el panel cierra con
`sin_clasificar = []` y `ok = True`. Autoprueba sintética y `tests/test_revista8_m_f.py`.

**Afinamiento de M-C (desempate por grupo padre).** `clasificar_gasto(..., grupo_padre=...)`:
cuando el nombre de la hoja es ambiguo y los keywords no casan, la **ubicación de la cuenta en
el plan** decide — una cuenta bajo un grupo «…Personal» → Personal; bajo «…financ…» → Gastos
financieros; «comisiones» sueltas sin padre → Honorarios y comisiones (categoría homónima). M-E y
M-F calculan el grupo padre (ancestro con nombre) y lo pasan. Además «movilizac» entra a Transporte.
Esto resolvió las 2 cuentas de THB (Comisiones→Personal por su grupo «Gastos del Personal»,
Movilizaciones→Transporte) sin fijar códigos de cliente (M35). Prueba: `tests/test_revista8_m_c.py`.

**Skill orquestadora:** `.claude/skills/revista-8-preguntas/SKILL.md` conduce el llenado para un
cliente (insumos, tubería, controles y las compuertas M23/M35/M37/M20).

## Estado
Núcleo genérico **completo**: M-A (ingesta) · M-B (referencias por código) · M-C (clasificador) ·
M-D (informe auditado) · M-E (líneas/naturaleza) · M-F (ensamblador + controles) + skill. Siguiente
fase de negocio: prueba con un cliente nuevo completo y publicación en el catálogo (aprobación del
socio, M23).

## Fase 8 — `g_estados.py` (Generador del libro, Etapa 1 · núcleo data-driven)

Arma el **núcleo del Libro de las 8 preguntas** para **cualquier cliente y plan de
cuentas**, derivando el andamiaje del plan recibido (no cableado por cliente — resuelve
el bug de plantilla fija). A partir del EEFF por período ya ingestado (estructura columnar
`(código, nombre, valores_por_período, nivel)`):

- **Hojas de período** (`ESF <p>` / `ERI <p>`, ocultas) = **entradas**, únicos valores del
  libro (regla de fórmulas vivas: solo las entradas son valores).
- **ESF/ERI Detalle y Resumido** (visibles) = **fórmulas vivas** `INDEX/MATCH` por código
  contra la hoja de período (M-B): si cambia una entrada, el estado recalcula. Resumido =
  niveles 1–2.
- **Datos** (oculta) = indicadores por fórmula (conceptos por código + ratios).

`generar(esf, eri, periodos_esf, periodos_eri, salida, cliente)`. `verificar_consistencia`
comprueba M66 (grupo = suma de hijos) por período. Sin datos de cliente (M35).

**Verificación:** prueba sintética `tests/test_revista8_g_estados.py` (5/5, incluye prueba de
mutación). Verificación empírica M20 (offline, fuera del repo, cliente real): el núcleo se
genera desde el EEFF por período y, tras recálculo LibreOffice, **todas las fórmulas vivas
resuelven exactamente al valor de entrada** en los 4 cortes del ESF y los 5 del ERI.

Pendiente: Etapa 3 (extracción automática de los auditados: EFE, ECP, apertura, notas y
observaciones desde informes y CCI).

## Fase 9 — `g_andamiaje.py` (Motor de andamiaje por plan de cuentas, Etapa 2)

Reusa el v23 como plantilla (**mismos 33 gráficos, misma estructura**) y la vuelve del
cliente **solo por ingesta**: regenera las filas de las hojas de datos con el plan de
cuentas del cliente, de modo que las mismas láminas y gráficos (que leen por código)
re-apunten. Parte de la plantilla código-robusta (M-B) **y endurecida (M-G)**.

`regenerar(template_in, salida, cliente, esf_periodos, eri_periodos)`:
- **Hojas de período** (slots `ESF <t>`/`ERI <t>`; el nombre de hoja no cambia, es el
  identificador de las fórmulas por código): header con la etiqueta del corte del cliente
  + una fila por cuenta (A=código, B=nombre, C=saldo, E=hoja?, F=sección) + bloque de
  cuadre `SUMIFS` reconstruido. Mapeo de períodos por POSICIÓN (mismo nro de cortes).
- **ESF/ERI Detalle y Resumido**: una fila por cuenta del cliente con fórmulas vivas
  `IFERROR(INDEX/MATCH)` por código a los slots (Resumido = niveles 1-2).
- **Narrativa**: vacía los recuadros de prosa y borra la identidad del cliente-plantilla
  en las láminas, para que los llene el flujo de auditoría externa.
- openpyxl conserva los gráficos de las láminas al reescribir las hojas de datos.

**M-G extendido** (`m_g_endurecer.py`) endurece la plantilla en tres pasos, por edición
XML (preserva gráficos): (1) selectores de período `MATCH(...,{...},0)` → `IFERROR(...,
default corte-vs-corte)`; (2) búsquedas de saldo por código `INDEX(...MATCH("cod"...))`
→ `IFERROR(...,0)` (código ausente del cliente = 0, no `#N/A`); (3) ratios aritméticos
puros → `IFERROR(...,0)` (denominador 0 = 0, no `#DIV/0!`).

**Verificación M20** (LibreOffice, offline, cliente real ARCOLANDS, fuera del repo):
del v23 a la plantilla endurecida (4 selectores + 1.532 búsquedas + 211 ratios envueltos),
luego `regenerar` con el plan de ARCOLANDS → **0 errores, 33 gráficos y 48 hojas intactos,
balance A=P+Pa cuadra en los 4 cortes**. Cobertura honesta: las preguntas de alto nivel
(liquidez, estructura, ingresos/gastos totales) se pueblan; las láminas atadas a cuentas
hoja propias de THB (Pregunta_4 seguros, detalle de Pregunta_6) salen en 0 porque ARCOLANDS
no tiene esos códigos (requieren mapeo por concepto, no solo ingesta).

Pruebas sintéticas (M35): `tests/test_revista8_g_andamiaje.py` (6) y
`tests/test_revista8_m_g_endurecer.py` (5).
