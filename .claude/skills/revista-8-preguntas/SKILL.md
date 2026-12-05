---
name: revista-8-preguntas
description: >
  Orquesta la generación de la sección "Reunión de Diagnóstico y Matriz de Riesgos"
  (la Revista de las 8 preguntas) de la Planificación de Auditoría para un cliente,
  llenando la plantilla genérica a partir de sus EEFF (ERI/ESF por período) y sus
  informes de auditoría (auditados). Úsala cuando el socio pida "arma la revista de
  las 8 preguntas de <cliente>", "genera la reunión de diagnóstico de <cliente>" o
  llenar esa sección de la planificación. No inventa cifras; el socio aprueba (M23).
---

# Revista de las 8 preguntas — ensamblador

Llena la plantilla genérica `Plantilla_Reunion_Diagnostico_Matriz_Riesgos` con los
datos de un cliente, de forma **determinista y trazable** (fórmulas vivas, nada de
cifras calculadas pegadas). El núcleo son módulos Python genéricos en
`backend/app/aud/revista_8preguntas/` (M-A…M-F); este skill los encadena.

## Qué pide al cliente (un insumo a la vez, M64)
1. **EEFF por período** (ERI y ESF, a nivel de cuenta — M66): el corte que se audita
   y los comparativos. Van al input normalizado `data["periodos"]` (cada cuenta:
   `{codigo, cuenta, valor}`; vacío ≠ cero, M22).
2. **Informes de auditoría** (texto del PDF) de los años que alimentan los auditados.
   Un informe cubre **dos años** (corriente + comparativo); para la serie completa
   (p. ej. dic-2022…2025) se pasan los informes de varios años.

## Tubería (M-F orquesta)
`m_f_ensamblador.generar(plantilla, salida, data, informes=None)`:
1. **M-D** (`m_d_informe`): extrae de los informes las 4 tablas de auditados
   (`ESF/EFE/ECP auditado`, `Notas informe`), anclado por concepto; cada año desde su
   propio informe (no del comparativo restado); formatos US y europeo.
2. **M-A** (`m_a_ingesta`): escribe los períodos (ERI/ESF) y las tablas en la plantilla
   **código-robusta** (M-B ya aplicado una vez al maestro), sin tocar fórmulas.
3. **M-E** (`m_e_lineas`): arma `Mapeo Ingresos` / `Mapeo Gastos` (una fila por cuenta
   hoja, con Línea/Naturaleza propuesta por **M-C**, editable) que alimentan los
   dashboards por tipo.
4. **Controles** (panel `reporte["controles"]`): cuadre ESF `A = P + Pa` por período,
   cuentas de gasto `sin_clasificar` (M37, para que el socio las resuelva) e integridad
   del Excel (sin `#REF!`).

## Ilustraciones (reutilizar, no regenerar)
Los fondos/ilustraciones de la revista viven en SharePoint, no en el repo:
`Ecosistema Auditoría Externa / Base de Conocimiento / Biblioteca_Ilustraciones_Revistas`
(`catalogo.json` + `fondos/` + `LEEME_biblioteca.md`). Antes de ilustrar, consultar esa
biblioteca y elegir por `tipo`/tema la imagen que mejor sirva; generar una nueva solo si
ninguna encaja. Detalle y cómo elegir: `backend/app/aud/revista_8preguntas/BIBLIOTECA_IMAGENES.md`.

## Reglas duras
- **M35:** ningún dato del cliente vive en el repo; el input y la salida son del
  encargo (SharePoint). El código solo lleva reglas y etiquetas estándar.
- **M23:** la columna **Línea/Naturaleza** es una **propuesta editable**; el socio la
  aprueba. Lo dudoso queda "Sin clasificar", no se inventa.
- **M20 (verificar antes de entregar):** abrir el Excel y confirmar que **no** levanta
  "reparaciones", que los cuadres del panel dan `cuadra=True` y que, recalculado, no
  aparecen `#REF!` nuevos. Comparar contra la fuente (informe/EEFF) antes de decir
  "listo".

## Uso
```python
import json
from backend.app.aud.revista_8preguntas import m_f_ensamblador as MF
data = json.load(open("<input_normalizado_del_cliente>.json"))
informes = [open(p, encoding="utf-8").read() for p in ("<informe_aaaa>.txt", ...)]
rep = MF.generar("<plantilla>.xlsx", "<salida_cliente>.xlsx", data, informes)
# revisar rep["controles"]: cuadre_esf, sin_clasificar, excel_integro/refs_rotas, ok
```
El `README.md` del paquete documenta cada módulo y su verificación. No publicar al
cliente sin la aprobación del socio (M23).
