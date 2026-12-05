# -*- coding: utf-8 -*-
"""Regresion de M-G (endurecer): los selectores MATCH de periodo quedan envueltos
en IFERROR con default corte-vs-corte, sin #N/A cuando el selector esta vacio.
Datos sinteticos (M35)."""
import os, tempfile
import openpyxl
from backend.app.aud.revista_8preguntas import m_g_endurecer as G

ARR = '{"2023","2024","2025","jul-25","jul-26"}'


def _plantilla(tmp):
    """Mini-plantilla: 2 selectores MATCH (C10/F10 vacios) + un INDEX dependiente."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Gastos por tipo"
    ws["Z3"] = "=MATCH($C$10,%s,0)" % ARR
    ws["Z4"] = "=MATCH($F$10,%s,0)" % ARR
    ws["AA77"] = "=INDEX('Gastos por tipo'!$E70:$I70,$Z$3)"
    # busqueda de saldo por codigo (la emite M-B, sin IFERROR)
    ws["B2"] = "=INDEX('ESF 2023'!$C:$C,MATCH(\"1.1\",'ESF 2023'!$A:$A,0))"
    # ratio aritmetico puro (puede #DIV/0! si el denominador es 0)
    ws["C6"] = "=C4/C5"
    # una hoja sin selectores no se toca
    ws2 = wb.create_sheet("Inicio")
    ws2["A1"] = "=SUM(1,2)"
    p = os.path.join(tmp, "plantilla.xlsx")
    wb.save(p)
    return p


def test_envuelve_selectores_con_default_corte_vs_corte():
    with tempfile.TemporaryDirectory() as tmp:
        p = _plantilla(tmp)
        out = os.path.join(tmp, "hard.xlsx")
        st = G.endurecer(p, out)
        assert st["total_wraps"] == 2
        assert st["por_hoja"]["Gastos por tipo"]["defaults"] == [4, 5]  # n=5,k=2
        wb = openpyxl.load_workbook(out)
        ws = wb["Gastos por tipo"]
        assert ws["Z3"].value == "=IFERROR(MATCH($C$10,%s,0),4)" % ARR
        assert ws["Z4"].value == "=IFERROR(MATCH($F$10,%s,0),5)" % ARR
        # el INDEX dependiente (por indice, no por codigo) NO se toca
        assert ws["AA77"].value == "=INDEX('Gastos por tipo'!$E70:$I70,$Z$3)"


def test_envuelve_busquedas_por_codigo_en_iferror():
    with tempfile.TemporaryDirectory() as tmp:
        p = _plantilla(tmp)
        out = os.path.join(tmp, "hard.xlsx")
        st = G.endurecer(p, out)
        assert st["total_busquedas"] == 1
        wb = openpyxl.load_workbook(out)
        v = wb["Gastos por tipo"]["B2"].value
        assert v == "=IFERROR(INDEX('ESF 2023'!$C:$C,MATCH(\"1.1\",'ESF 2023'!$A:$A,0)),0)"


def test_envuelve_ratios_en_iferror():
    with tempfile.TemporaryDirectory() as tmp:
        p = _plantilla(tmp)
        out = os.path.join(tmp, "hard.xlsx")
        st = G.endurecer(p, out)
        assert st["total_ratios"] >= 1
        wb = openpyxl.load_workbook(out)
        assert wb["Gastos por tipo"]["C6"].value == "=IFERROR(C4/C5,0)"


def test_no_toca_hojas_sin_selectores():
    with tempfile.TemporaryDirectory() as tmp:
        p = _plantilla(tmp)
        out = os.path.join(tmp, "hard.xlsx")
        G.endurecer(p, out)
        wb = openpyxl.load_workbook(out)
        assert wb["Inicio"]["A1"].value == "=SUM(1,2)"


def test_idempotente():
    with tempfile.TemporaryDirectory() as tmp:
        p = _plantilla(tmp)
        out1 = os.path.join(tmp, "h1.xlsx")
        out2 = os.path.join(tmp, "h2.xlsx")
        G.endurecer(p, out1)
        st2 = G.endurecer(out1, out2)
        assert st2["total_wraps"] == 0          # ya envueltos: no se re-envuelven
        assert st2["total_busquedas"] == 0
        wb = openpyxl.load_workbook(out2)
        # no hay doble IFERROR
        assert wb["Gastos por tipo"]["Z3"].value.count("IFERROR") == 1
        assert wb["Gastos por tipo"]["B2"].value.count("IFERROR") == 1
