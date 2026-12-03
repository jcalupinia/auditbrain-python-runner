# -*- coding: utf-8 -*-
"""Regresion de M-C (clasificador cuenta -> naturaleza), con el desempate por grupo
padre para nombres ambiguos. Datos genericos (M35)."""
from backend.app.aud.revista_8preguntas import m_c_mapeo as MC


class TestNaturalezaPorNombre:
    def test_personal(self):
        assert MC.clasificar_gasto("5.2.1", "Sueldos") == "Personal"

    def test_depreciacion(self):
        assert MC.clasificar_gasto("5.2.3", "Dep. Edificios") == "Depreciaciones y amortizaciones"

    def test_movilizaciones_transporte(self):
        assert MC.clasificar_gasto("5.2.4.7", "Movilizaciones") == "Transporte"


class TestComisionesAmbiguas:
    def test_comision_bancaria_es_financiero(self):
        assert MC.clasificar_gasto("5.2.9", "Comisiones bancarias") == "Gastos financieros"

    def test_comision_broker_es_honorarios(self):
        assert MC.clasificar_gasto("5.2.9", "Comisiones broker") == "Honorarios y comisiones"

    def test_comision_bajo_personal_es_personal(self):
        # desempate por grupo padre: nombre ambiguo bajo "Gastos del Personal"
        assert MC.clasificar_gasto("5.2.1.2.1.8", "Comisiones",
                                   grupo_padre="Gastos del Personal") == "Personal"

    def test_comision_sin_padre_es_honorarios(self):
        assert MC.clasificar_gasto("5.2.1.2.9", "Comisiones") == "Honorarios y comisiones"


class TestIngresos:
    def test_financieros(self):
        assert MC.clasificar_ingreso("4.3.2", "Intereses Financieros") == "Ingresos financieros"

    def test_ordinarios_por_defecto(self):
        assert MC.clasificar_ingreso("4.1.2.3", "Seguros Generales") == "Ingresos de actividades ordinarias"
