# -*- coding: utf-8 -*-
"""Regresion de M-D (extraccion de informes auditados). Datos SINTETICOS de una
compania ficticia (M35: nunca datos de cliente en el repo). La verificacion
empirica contra el informe real del cliente se hace fuera del repositorio."""
from backend.app.aud.revista_8preguntas import m_d_informe as M

# Dos mini-informes ficticios con reclasificacion efectivo<->activos financieros
# en el anio corriente y formatos regionales distintos (US vs europeo).
DEMO_2025 = (
    "DEMO S.A.  ESTADOS FINANCIEROS  31 DE DICIEMBRE DEL 2025 Y 2024 "
    "ESTADO DE SITUACION FINANCIERA  31 DE DICIEMBRE DEL 2025 Y 2024 "
    "Activo a Notas 2025 2024 ACTIVO CORRIENTE "
    "Efectivo y equivalentes de efectivo 3 100 150 "
    "Activos financieros mantenidos al vencimiento 4 900 800 "
    "Total activos corrientes 1,000 850 ACTIVO NO CORRIENTE TOTAL ACTIVOS 1,000 850 "
)
DEMO_2024 = (  # formato europeo; sin linea de activos financieros
    "DEMO S.A.  ESTADOS FINANCIEROS  31 DE DICIEMBRE DEL 2024 Y 2023 "
    "ESTADO DE SITUACION FINANCIERA  31 DE DICIEMBRE DEL 2024 Y 2023 "
    "Activo a Notas 2024 2023 ACTIVO CORRIENTE "
    "Efectivo y equivalentes de efectivo 3 850 700 "
    "Total activos corrientes 850 700 ACTIVO NO CORRIENTE TOTAL ACTIVOS 850 700 "
)


class TestParseAmount:
    def test_us_miles_decimal(self):
        assert M._parse_amount("178,259.63") == 178259.63

    def test_eu_miles_decimal(self):
        assert M._parse_amount("178.259,63") == 178259.63

    def test_plano(self):
        assert M._parse_amount("183724.10") == 183724.10

    def test_parentesis_negativo(self):
        assert M._parse_amount("(34.173)") == -34173.0

    def test_guion_es_cero(self):
        assert M._parse_amount("-") == 0.0

    def test_entero(self):
        assert M._parse_amount("100") == 100.0


class TestIsValue:
    def test_referencia_de_nota_no_es_valor(self):
        assert M._is_value("11") is False

    def test_texto_con_parentesis_no_es_valor(self):
        # ')' de 'adjunto)' no debe contarse como valor
        assert M._is_value("adjunto)") is False

    def test_monto_con_parentesis_si_es_valor(self):
        assert M._is_value("(8.329)") is True

    def test_guion_es_valor(self):
        assert M._is_value("-") is True


def test_anios_del_encabezado():
    assert M.anios(DEMO_2025) == (2025, 2024)


def test_esf_extrae_dos_columnas():
    e = M.esf(DEMO_2025)
    assert e["efectivo"] == [100.0, 150.0]
    assert e["activos_financieros"] == [900.0, 800.0]


SPEC = [{"hoja": "ESF auditado", "periodos": ["2023", "2024", "2025"], "filas": [
    ("Efectivo", "ESF", "efectivo", 1),
    ("Activos financieros", "ESF", "activos_financieros", 1),
]}]


def test_ensamble_cada_anio_desde_su_propio_informe():
    """2024 debe salir del informe 2024 (850), NO del comparativo restado del
    informe 2025 (50). Es la regla que evita contaminar por reclasificaciones."""
    tb = M.assemble([DEMO_2024, DEMO_2025], SPEC)[0]["filas"]
    assert tb["Efectivo"] == [700.0, 850.0, 100.0]


def test_ensamble_linea_ausente_es_cero():
    """'Activos financieros' no existe en el informe 2024 -> 0 en 2023 y 2024;
    aparece solo en 2025 -> 900 (M37: linea ausente del EEFF = saldo cero)."""
    tb = M.assemble([DEMO_2024, DEMO_2025], SPEC)[0]["filas"]
    assert tb["Activos financieros"] == [0.0, 0.0, 900.0]
