# -*- coding: utf-8 -*-
"""Regresion de M-F (ensamblador + controles). Datos SINTETICOS (M35: nunca datos
de cliente en el repo). La prueba empirica punta a punta con el cliente real
(informes + ERI/ESF -> libro completo + recalculo LibreOffice) se hace fuera del
repositorio."""
from backend.app.aud.revista_8preguntas import m_f_ensamblador as M

DATA = {"periodos": [
    {"hoja": "ESF 2025", "cuentas": [
        {"codigo": "1", "valor": 300.0}, {"codigo": "2", "valor": 200.0},
        {"codigo": "3", "valor": 100.0}]},
    {"hoja": "ESF 2024", "cuentas": [                       # descuadra en 50
        {"codigo": "1", "valor": 300.0}, {"codigo": "2", "valor": 150.0},
        {"codigo": "3", "valor": 100.0}]},
    {"hoja": "ERI 2025", "cuentas": [
        {"codigo": "5.2.1", "cuenta": "Sueldos"},           # -> Personal (clasifica)
        {"codigo": "5.2.9", "cuenta": "Algo rarisimo xyz"}, # -> Sin clasificar
        {"codigo": "5.3.1", "cuenta": "Participacion trabajadores"}]},  # excluido (bajo linea)
]}


def test_contrato_cuatro_tablas_auditado():
    assert [t["hoja"] for t in M.AUDITADOS_SPEC] == [
        "ESF auditado", "EFE auditado", "ECP auditado", "Notas informe"]
    # todas las filas declaran etiqueta, estado, concepto y signo
    for t in M.AUDITADOS_SPEC:
        for fila in t["filas"]:
            assert len(fila) == 4 and all(x != "" for x in fila[:3])


def test_cuadre_esf_balanceado_y_descuadrado():
    cu = M._cuadre_esf(DATA)
    assert cu["ESF 2025"]["cuadra"] is True
    assert cu["ESF 2024"]["cuadra"] is False
    assert cu["ESF 2024"]["dif"] == 50.0


def test_sin_clasificar_dedupe_y_exclusiones():
    sc = M._sin_clasificar(DATA)
    # 5.2.1 (Sueldos) clasifica; 5.3.1 excluido (participacion); queda solo 5.2.9
    assert [x["codigo"] for x in sc] == ["5.2.9"]


def test_cuentas_eri_union():
    assert len(M._cuentas_eri(DATA)) == 3
