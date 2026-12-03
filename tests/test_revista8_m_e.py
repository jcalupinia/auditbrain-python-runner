# -*- coding: utf-8 -*-
"""Regresion de M-E (estado por linea de negocio / naturaleza). Datos SINTETICOS
(M35: nunca datos de cliente en el repo). La verificacion empirica contra el libro
real del cliente se hace fuera del repositorio."""
from backend.app.aud.revista_8preguntas import m_e_lineas as M


class TestColumnas:
    def test_col_letter(self):
        assert M._col_letter(1) == "A"
        assert M._col_letter(27) == "AA"

    def test_col_num_roundtrip(self):
        for n in (1, 5, 26, 27, 100, 703):
            assert M._col_num(M._col_letter(n)) == n


# plan de cuentas ficticio: una fila por codigo; 5.1.1 marcado como subtotal SUMIF
COD2ROW = {"4": 1, "4.1": 2, "4.1.1": 3, "4.1.2": 4, "4.2": 5,
           "5": 6, "5.1": 7, "5.1.1": 8, "5.2": 9, "5.2.1": 10,
           "5.3": 11, "5.3.1": 12, "5.4": 13}
ROWS_DET = {r: ("=SUMIF(x)" if r == 8 else "='ERI 2023'!C1") for r in COD2ROW.values()}


class TestHoja:
    def test_parent_no_es_hoja(self):
        assert M._hoja("4.1", list(COD2ROW)) is False

    def test_leaf_es_hoja(self):
        assert M._hoja("4.2", list(COD2ROW)) is True


class TestSeleccion:
    def test_ingresos_todas_las_hojas_grupo4(self):
        assert M.seleccionar(COD2ROW, ROWS_DET, "4") == ["4.1.1", "4.1.2", "4.2"]

    def test_gastos_excluye_participacion_impuestos_y_costo_vacio(self):
        # 5.3.1 (participacion/impuestos) y 5.4 fuera por prefijo; 5.1.1 fuera por
        # ser subtotal SUMIF sin detalle (andamiaje de costos vacio); queda 5.2.1.
        assert M.seleccionar(COD2ROW, ROWS_DET, "5") == ["5.2.1"]
