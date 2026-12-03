# -*- coding: utf-8 -*-
"""Regresion de g_estados (Etapa 1 del generador del Libro de las 8 preguntas).
Datos sinteticos (M35): el nucleo arma hojas de periodo (entradas) + estados e
indicadores por formula viva INDEX/MATCH, generico para cualquier plan de cuentas."""
import os, tempfile
import openpyxl
from backend.app.aud.revista_8preguntas import g_estados as G

# plan de cuentas sintetico, 2 periodos, consistente (grupo = suma de hijos)
ESF = [
    ("1", "Activos", [150, 160], 1),
    ("1.1", "Corriente", [100, 120], 2),
    ("1.1.01", "Efectivo", [100, 120], 3),
    ("1.1.01.01", "Caja", [100, 120], 4),
    ("1.2", "No corriente", [50, 40], 2),
    ("2", "Pasivo", [60, 70], 1),
    ("2.1", "Pasivo corriente", [60, 70], 2),
    ("3", "Patrimonio", [90, 90], 1),
]
ERI = [
    ("4", "Ingresos", [200, 180], 1),
    ("4.1", "Ventas", [200, 180], 2),
    ("5", "Gastos/Egresos", [150, 140], 1),
    ("5.1", "Operativos", [150, 140], 2),
    ("6", "Impuesto", [10, 8], 1),
]
PE = ["P1", "P2"]


def _gen(tmp):
    salida = os.path.join(tmp, "nucleo.xlsx")
    stats = G.generar(ESF, ERI, PE, PE, salida, cliente="DEMO CIA. LTDA.")
    return salida, stats


def test_estructura_y_hojas_de_periodo_ocultas():
    with tempfile.TemporaryDirectory() as tmp:
        salida, stats = _gen(tmp)
        wb = openpyxl.load_workbook(salida)
        # estados visibles + Datos y hojas de periodo ocultas
        for v in ("ESF Detalle", "ESF Resumido", "ERI Detalle", "ERI Resumido"):
            assert v in wb.sheetnames and wb[v].sheet_state == "visible"
        for h in ("ESF P1", "ESF P2", "ERI P1", "ERI P2", "Datos"):
            assert h in wb.sheetnames and wb[h].sheet_state == "hidden"


def test_estados_son_formulas_vivas_por_codigo():
    with tempfile.TemporaryDirectory() as tmp:
        salida, _ = _gen(tmp)
        wb = openpyxl.load_workbook(salida)
        ws = wb["ESF Detalle"]
        # la primera fila de datos (fila 5) col C debe ser una formula INDEX/MATCH
        f = ws["C5"].value
        assert isinstance(f, str) and f.startswith("=") and "INDEX(" in f and "MATCH(" in f
        # la hoja de periodo guarda el valor de entrada (no formula)
        per = wb["ESF P1"]
        assert per["C3"].value == 150  # "1" Activos P1


def test_resumido_excluye_niveles_profundos():
    with tempfile.TemporaryDirectory() as tmp:
        salida, _ = _gen(tmp)
        wb = openpyxl.load_workbook(salida)
        codigos = [wb["ESF Resumido"].cell(r, 1).value for r in range(5, 30)]
        codigos = [c for c in codigos if c]
        assert "1.1.01.01" not in codigos and "1.1.01" not in codigos  # niveles > 2 fuera
        assert "1" in codigos and "1.1" in codigos                     # niveles 1-2 dentro


def test_consistencia_m66_ok():
    assert G.verificar_consistencia(ESF, 2) == []
    assert G.verificar_consistencia(ERI, 2) == []


def test_mutacion_rompe_consistencia():
    # si un hijo deja de cuadrar con su grupo, el control lo detecta (prueba de mutacion)
    mutado = [list(f) for f in ESF]
    mutado[4][2] = [999, 40]          # 1.2 P1 roto -> "1" ya no = 1.1 + 1.2
    mutado = [tuple(f) for f in mutado]
    difs = G.verificar_consistencia(mutado, 2)
    assert ("1", 0) in difs
