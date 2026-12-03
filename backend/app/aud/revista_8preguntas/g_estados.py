# -*- coding: utf-8 -*-
"""
Generador del NUCLEO data-driven del Libro de las 8 preguntas (Etapa 1).

A partir del EEFF por periodo YA INGESTADO (estructura columnar, una fila por
cuenta y una columna por periodo), arma, de forma GENERICA para cualquier
cliente y plan de cuentas:

  - Hojas de PERIODO (entradas, valores): una por `ESF <periodo>` / `ERI <periodo>`,
    con columnas A=Codigo (texto), B=Cuenta, C=Saldo. Son la unica fuente de
    valores (regla de formulas vivas: solo las entradas son valores).
  - ESF / ERI Detalle y Resumido (calculo, formulas vivas): cada celda es una
    busqueda INDEX/MATCH POR CODIGO contra la hoja de periodo (M-B), de modo que
    si cambia una entrada, el estado recalcula. Resumido = niveles 1-2.
  - Datos (indicadores, formulas vivas): bloque de conceptos por codigo + ratios.

No contiene datos de cliente (M35): solo recibe la estructura y la vuelca. El
andamiaje (filas y codigos) se DERIVA del plan de cuentas recibido, no se cablea
(resuelve el bug de plantilla fija por cliente). Las laminas de las 8 preguntas
y la extraccion de auditados son Etapas 2 y 3.
"""
import os, zipfile, tempfile, shutil
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side

NAVY = "0A2342"; AZUL = "DDE7F2"
_THIN = Side(style="thin", color="D0D0D0")

def _norm(cod):
    return tuple(int(x) for x in str(cod).strip().rstrip(".").split("."))

def hoja_periodo(tipo, periodo):
    """Nombre canonico de la hoja de periodo (<=31 chars, sin caracteres ilegales)."""
    nom = "%s %s" % (tipo, periodo)
    for ch in r'[]:*?/\\':
        nom = nom.replace(ch, "-")
    return nom[:31]

def _lookup(hoja, cod):
    return "=IFERROR(INDEX('%s'!$C:$C,MATCH(\"%s\",'%s'!$A:$A,0)),0)" % (hoja, cod, hoja)

# ---------------- escritura de hojas ----------------
def _col(n):
    s = ""
    while n:
        n, r = divmod(n - 1, 26); s = chr(65 + r) + s
    return s

def _escribir_periodo(ws, cliente, tipo, periodo, filas):
    """filas: lista (codigo, nombre, valor, nivel). Entradas = valores."""
    ws.sheet_view.showGridLines = False
    ws["A1"] = "%s — %s %s (valores de entrada)" % (cliente, tipo, periodo)
    ws["A1"].font = Font(bold=True, size=10, color=NAVY)
    for c, t in enumerate(("Codigo", "Cuenta", "Saldo"), 1):
        cc = ws.cell(2, c, t); cc.font = Font(bold=True, color="FFFFFF"); cc.fill = PatternFill("solid", fgColor=NAVY)
    r = 3
    for cod, nom, val, niv in filas:
        a = ws.cell(r, 1, str(cod)); a.number_format = "@"          # codigo como TEXTO (para MATCH)
        ws.cell(r, 2, nom)
        ws.cell(r, 3, float(val)).number_format = '#,##0.00;(#,##0.00)'
        r += 1
    ws.column_dimensions["A"].width = 16; ws.column_dimensions["B"].width = 52; ws.column_dimensions["C"].width = 18

def _escribir_estado(ws, cliente, titulo, filas, periodos, hojas, resumido=False):
    """Estado multi-periodo con formulas vivas INDEX/MATCH a las hojas de periodo.
    filas: lista (codigo, nombre, nivel). hojas: lista de nombres de hoja por periodo."""
    ws.sheet_view.showGridLines = False
    ws["A1"] = cliente; ws["A1"].font = Font(bold=True, size=12, color=NAVY)
    ws["A2"] = titulo; ws["A2"].font = Font(bold=True, size=11, color="1F4E79")
    cols = ["Codigo", "Cuenta"] + list(periodos)
    for c, t in enumerate(cols, 1):
        cc = ws.cell(4, c, t); cc.font = Font(bold=True, color="FFFFFF"); cc.fill = PatternFill("solid", fgColor=NAVY)
        cc.alignment = Alignment(horizontal="center", wrap_text=True)
    r = 5
    for cod, nom, niv in filas:
        if resumido and niv > 2:
            continue
        a = ws.cell(r, 1, str(cod)); a.number_format = "@"; a.alignment = Alignment(horizontal="center")
        cN = ws.cell(r, 2, nom); cN.alignment = Alignment(indent=max(0, niv - 1))
        for j, hoja in enumerate(hojas):
            cc = ws.cell(r, 3 + j, _lookup(hoja, cod)); cc.number_format = '#,##0.00;(#,##0.00)'
        ncol = 2 + len(periodos)
        if niv == 1:
            for c in range(1, ncol + 1):
                ws.cell(r, c).font = Font(bold=True, color="FFFFFF"); ws.cell(r, c).fill = PatternFill("solid", fgColor=NAVY)
        elif niv == 2:
            for c in range(1, ncol + 1):
                ws.cell(r, c).font = Font(bold=True); ws.cell(r, c).fill = PatternFill("solid", fgColor=AZUL)
        elif niv == 3:
            cN.font = Font(bold=True, color="1F4E79")
        for c in range(1, ncol + 1):
            ws.cell(r, c).border = Border(bottom=_THIN)
        r += 1
    ws.column_dimensions["A"].width = 16; ws.column_dimensions["B"].width = 50
    for j in range(len(periodos)):
        ws.column_dimensions[_col(3 + j)].width = 15

# conceptos genericos del bloque Datos (etiqueta, codigo, tipo)  -- por codigo, no por cliente
CONCEPTOS = [
    ("Activo total", "1", "ESF"), ("Activo corriente", "1.1", "ESF"),
    ("Pasivo total", "2", "ESF"), ("Pasivo corriente", "2.1", "ESF"),
    ("Patrimonio", "3", "ESF"), ("Ingresos", "4", "ERI"), ("Gastos/Egresos", "5", "ERI"),
]

def _escribir_datos(ws, periodos, hojas_esf, hojas_eri):
    ws.sheet_view.showGridLines = False
    ws["A1"] = "DATOS — indicadores por formula (INDEX/MATCH por codigo desde las hojas de periodo)"
    ws["A1"].font = Font(bold=True, size=10, color=NAVY)
    ws.cell(3, 1, "Concepto").font = Font(bold=True)
    for j, p in enumerate(periodos):
        ws.cell(3, 2 + j, p).font = Font(bold=True)
    fila_de = {}
    r = 4
    for etq, cod, tipo in CONCEPTOS:
        ws.cell(r, 1, etq)
        hojas = hojas_esf if tipo == "ESF" else hojas_eri
        for j, hoja in enumerate(hojas):
            ws.cell(r, 2 + j, _lookup(hoja, cod)).number_format = '#,##0.00;(#,##0.00)'
        fila_de[etq] = r
        r += 1
    # ratios (robustos al signo: cociente dentro de la misma seccion)
    def ratio(nombre, num, den, fmt='0.00'):
        nonlocal r
        ws.cell(r, 1, nombre).font = Font(italic=True)
        rn, rd = fila_de[num], fila_de[den]
        for j in range(len(periodos)):
            col = _col(2 + j)
            ws.cell(r, 2 + j, "=IFERROR(%s%d/%s%d,0)" % (col, rn, col, rd)).number_format = fmt
        fila_de[nombre] = r; r += 1
    ratio("Liquidez corriente", "Activo corriente", "Pasivo corriente")
    ratio("Endeudamiento del activo", "Pasivo total", "Activo total", '0.00%')
    ws.column_dimensions["A"].width = 34
    for j in range(len(periodos)):
        ws.column_dimensions[_col(2 + j)].width = 16

# ---------------- verificacion (M66) ----------------
def verificar_consistencia(filas, nperiodos, tol=1.0):
    """filas: (codigo, nombre, valores[list], nivel). Devuelve lista de (codigo, periodo)
    donde un grupo != suma de sus hijos directos."""
    difs = []
    for cod, nom, vals, niv in filas:
        t = _norm(cod)
        hijos = [v for c2, _, v, _ in filas if len(_norm(c2)) == niv + 1 and _norm(c2)[:niv] == t]
        if not hijos:
            continue
        for i in range(nperiodos):
            if abs(round(sum(h[i] for h in hijos), 2) - round(vals[i], 2)) > tol:
                difs.append((cod, i))
    return difs

# ---------------- API principal ----------------
def generar(esf, eri, periodos_esf, periodos_eri, salida, cliente="CLIENTE"):
    """esf/eri: lista (codigo, nombre, valores[list por periodo], nivel).
    periodos_*: etiquetas. Escribe el libro-nucleo en `salida`. Devuelve stats."""
    wb = openpyxl.Workbook(); wb.remove(wb.active)
    hojas_esf = [hoja_periodo("ESF", p) for p in periodos_esf]
    hojas_eri = [hoja_periodo("ERI", p) for p in periodos_eri]
    # hojas de periodo (entradas) -> ocultas
    for j, p in enumerate(periodos_esf):
        ws = wb.create_sheet(hojas_esf[j]); ws.sheet_state = "hidden"
        _escribir_periodo(ws, cliente, "ESF", p, [(c, n, v[j], niv) for c, n, v, niv in esf])
    for j, p in enumerate(periodos_eri):
        ws = wb.create_sheet(hojas_eri[j]); ws.sheet_state = "hidden"
        _escribir_periodo(ws, cliente, "ERI", p, [(c, n, v[j], niv) for c, n, v, niv in eri])
    # estados (formulas vivas) -> visibles
    estr_esf = [(c, n, niv) for c, n, v, niv in esf]
    estr_eri = [(c, n, niv) for c, n, v, niv in eri]
    _escribir_estado(wb.create_sheet("ESF Detalle"), cliente, "ESTADO DE SITUACION FINANCIERA — DETALLE", estr_esf, periodos_esf, hojas_esf)
    _escribir_estado(wb.create_sheet("ESF Resumido"), cliente, "ESF — RESUMIDO", estr_esf, periodos_esf, hojas_esf, resumido=True)
    _escribir_estado(wb.create_sheet("ERI Detalle"), cliente, "ESTADO DE RESULTADOS — DETALLE", estr_eri, periodos_eri, hojas_eri)
    _escribir_estado(wb.create_sheet("ERI Resumido"), cliente, "ERI — RESUMIDO", estr_eri, periodos_eri, hojas_eri, resumido=True)
    # datos (indicadores) -> oculta
    dw = wb.create_sheet("Datos"); dw.sheet_state = "hidden"
    _escribir_datos(dw, periodos_esf if len(periodos_esf) >= len(periodos_eri) else periodos_eri, hojas_esf, hojas_eri)
    if os.path.exists(salida):
        os.remove(salida)
    wb.save(salida)
    return {"hojas": wb.sheetnames, "periodos_esf": len(periodos_esf), "periodos_eri": len(periodos_eri),
            "cuentas_esf": len(esf), "cuentas_eri": len(eri)}
