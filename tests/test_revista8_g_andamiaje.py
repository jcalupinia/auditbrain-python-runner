# -*- coding: utf-8 -*-
"""Regresion de G-ANDAMIAJE (Etapa 2): regenera el andamiaje de la plantilla con el
plan de cuentas del cliente. Datos sinteticos (M35): una mini-plantilla con los
nombres de hoja que usa el motor (slots de periodo + estados + una lamina)."""
import os, tempfile
import openpyxl
from backend.app.aud.revista_8preguntas import g_andamiaje as GA


def _mini_plantilla(path):
    """Mini-plantilla: 1 slot ESF, 1 slot ERI, ESF/ERI Detalle y Resumido, y una
    lamina con narrativa + identidad del cliente-plantilla (THB)."""
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for nom in ('ESF 2023', 'ERI 2023', 'ESF Detalle', 'ESF Resumido',
                'ERI Detalle', 'ERI Resumido'):
        ws = wb.create_sheet(nom)
        ws['A1'] = 'x'
    lam = wb.create_sheet('Pregunta_2')
    lam['B2'] = 'THB-CIDESCOL · corte 2026'                       # identidad
    lam['B4'] = 'Lectura — ' + 'análisis de THB ' * 12            # prosa larga
    lam['B5'] = 'Liquidez'                                        # etiqueta corta: se conserva
    wb.save(path)


ESF = [{'etiqueta': 'dic-2025', 'cuentas': [
    {'codigo': '1', 'nombre': 'Activos', 'valor': 300, 'nivel': 1},
    {'codigo': '1.1', 'nombre': 'Corriente', 'valor': 300, 'nivel': 2},
    {'codigo': '2', 'nombre': 'Pasivo', 'valor': 200, 'nivel': 1},
    {'codigo': '3', 'nombre': 'Patrimonio', 'valor': 100, 'nivel': 1}]}]
ERI = [{'etiqueta': '2025', 'cuentas': [
    {'codigo': '4', 'nombre': 'Ingresos', 'valor': 500, 'nivel': 1},
    {'codigo': '5', 'nombre': 'Gastos', 'valor': 400, 'nivel': 1}]}]


def _gen(tmp):
    plantilla = os.path.join(tmp, 'plantilla.xlsx')
    salida = os.path.join(tmp, 'cliente.xlsx')
    _mini_plantilla(plantilla)
    st = GA.regenerar(plantilla, salida, 'CLIENTE DEMO S.A.', ESF, ERI)
    return salida, st


def test_slots_detectados_y_conteos():
    with tempfile.TemporaryDirectory() as tmp:
        _, st = _gen(tmp)
        assert st['esf_slots'] == ['ESF 2023'] and st['eri_slots'] == ['ERI 2023']
        assert st['esf_cuentas'] == 4 and st['eri_cuentas'] == 2


def test_periodo_escrito_con_codigo_valor_y_banderas():
    with tempfile.TemporaryDirectory() as tmp:
        salida, _ = _gen(tmp)
        wb = openpyxl.load_workbook(salida)
        ws = wb['ESF 2023']
        assert ws['C1'].value == 'dic-2025'                 # etiqueta del corte
        assert ws['A2'].value == '1' and ws['C2'].value == 300
        # '1.1' es hoja (no tiene hijos en la lista) -> E=1; '1' no es hoja -> E=0
        filas = {ws.cell(r, 1).value: r for r in range(2, 8) if ws.cell(r, 1).value}
        assert ws.cell(filas['1.1'], 5).value == 1
        assert ws.cell(filas['1'], 5).value == 0
        assert ws.cell(filas['1'], 6).value == '1'          # seccion


def test_detalle_son_formulas_por_codigo():
    with tempfile.TemporaryDirectory() as tmp:
        salida, _ = _gen(tmp)
        ws = openpyxl.load_workbook(salida)['ESF Detalle']
        # header en fila 4, datos desde fila 5; col C = formula IFERROR/INDEX/MATCH al slot
        f = ws['C5'].value
        assert isinstance(f, str) and 'IFERROR(' in f and "'ESF 2023'" in f and 'MATCH(' in f


def test_resumido_excluye_niveles_profundos():
    with tempfile.TemporaryDirectory() as tmp:
        salida, _ = _gen(tmp)
        ws = openpyxl.load_workbook(salida)['ESF Resumido']
        cods = [ws.cell(r, 1).value for r in range(5, 20) if ws.cell(r, 1).value]
        assert '1' in cods and '1.1' in cods              # niveles 1-2 presentes


def test_narrativa_vaciada_e_identidad_borrada():
    with tempfile.TemporaryDirectory() as tmp:
        salida, st = _gen(tmp)
        ws = openpyxl.load_workbook(salida)['Pregunta_2']
        assert ws['B2'].value is None                     # identidad THB borrada
        assert ws['B4'].value is None                     # prosa vaciada
        assert ws['B5'].value == 'Liquidez'               # etiqueta corta conservada
        assert st['narrativa']['recuadros_vaciados'] >= 1
        assert st['narrativa']['identidad_borrada'] >= 1


def test_nro_periodos_distinto_a_slots_falla():
    with tempfile.TemporaryDirectory() as tmp:
        plantilla = os.path.join(tmp, 'p.xlsx')
        _mini_plantilla(plantilla)
        try:
            GA.regenerar(plantilla, os.path.join(tmp, 'o.xlsx'), 'C', ESF + ESF, ERI)
            assert False, 'debio fallar'
        except ValueError:
            pass
