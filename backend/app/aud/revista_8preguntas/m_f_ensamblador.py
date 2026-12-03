# -*- coding: utf-8 -*-
"""
M-F - Ensamblador de la Revista de las 8 preguntas (Reunion de Diagnostico y
Matriz de Riesgos). Orquesta los modulos genericos de punta a punta sobre la
plantilla codigo-robusta (M-B ya aplicado una vez al maestro) y corre los
controles de cuadre. Sin datos de cliente en el codigo (M35).

Tuberia por cliente:
  informes PDF --M-D--> tablas de auditados
  (plantilla, periodos+auditados) --M-A--> periodos y tablas escritos
  --M-E--> hojas Mapeo Ingresos/Gastos
  --controles--> panel (cuadre ESF A=P+Pa, sin clasificar, integridad del Excel)

`generar(plantilla, salida, data, informes=None) -> reporte`.
  data = {"periodos":[...], "tablas":[...] , ...}  (forma que consumen M-A/M-E)
  informes = lista de textos de informe auditado (opcional; si se pasa, M-D arma
             las tablas de auditados y reemplaza las de ese nombre en data).
"""
import os, tempfile
try:
    from . import (m_a_ingesta as M_A, m_c_mapeo as M_C,
                   m_e_lineas as M_E, m_d_informe as M_D)
except ImportError:
    import m_a_ingesta as M_A
    import m_c_mapeo as M_C
    import m_e_lineas as M_E
    import m_d_informe as M_D

# Contrato de las 4 tablas de auditados (layout estandar de la plantilla de la
# firma). (etiqueta en la plantilla, estado, concepto interno de M-D, signo).
AUDITADOS_SPEC = [
 {"hoja": "ESF auditado", "periodos": ["dic-2022", "2023", "2024", "2025"], "filas": [
   ("Efectivo y equivalentes de efectivo", "ESF", "efectivo", 1),
   ("Activos financieros mantenidos al vencimiento", "ESF", "activos_financieros", 1),
   ("Cuentas por cobrar comerciales y otras (corto)", "ESF", "cxc_corto", 1),
   ("Otros activos", "ESF", "otros_activos", 1),
   ("Activos por impuestos corrientes", "ESF", "activos_imp_corr", 1),
   ("Total activos corrientes", "ESF", "total_act_corr", 1),
   ("Propiedades y equipos", "ESF", "ppe", 1),
   ("Otras cuentas por cobrar (largo plazo)", "ESF", "otras_cxc_largo", 1),
   ("Activos por impuestos diferidos", "ESF", "activos_imp_dif", 1),
   ("Total activos no corrientes", "ESF", "total_act_nocorr", 1),
   ("TOTAL ACTIVOS", "ESF", "total_activos", 1),
   ("Obligaciones bancarias y financieras", "ESF", "oblig_bancarias", 1),
   ("Cuentas por pagar comerciales y otras", "ESF", "cxp_corto", 1),
   ("Obligaciones acumuladas", "ESF", "oblig_acumuladas", 1),
   ("Pasivos por impuestos corrientes", "ESF", "pasivos_imp_corr", 1),
   ("Total pasivos corrientes", "ESF", "total_pas_corr", 1),
   ("Otras cuentas por pagar (largo plazo)", "ESF", "otras_cxp_largo", 1),
   ("Obligación por beneficios definidos", "ESF", "oblig_beneficios", 1),
   ("Total pasivos no corrientes", "ESF", "total_pas_nocorr", 1),
   ("PATRIMONIO", "ESF", "patrimonio", 1),
   ("TOTAL PASIVO + PATRIMONIO", "ESF", "total_pas_patr", 1),
 ]},
 {"hoja": "EFE auditado", "periodos": ["2023", "2024", "2025"], "filas": [
   ("Recibido de clientes", "EFE", "recibido_clientes", 1),
   ("Pagos a proveedores y a empleados", "EFE", "pagos_prov_emp", 1),
   ("Intereses pagados", "EFE", "intereses_pagados", 1),
   ("(=) Efectivo neto de operación", "EFE", "efectivo_operacion", 1),
   ("Adquisición / venta de propiedades y equipos", "EFE", "adq_venta_ppe", 1),
   ("(=) Efectivo neto de inversión", "EFE", "efectivo_inversion", 1),
   ("(Dis)minución de activos financieros", "EFE", "dism_activos_fin", 1),
   ("(Dis)minución de obligaciones financieras", "EFE", "dism_oblig_fin", 1),
   ("Dividendos", "EFE", "dividendos", 1),
   ("(=) Efectivo neto de financiamiento", "EFE", "efectivo_financiamiento", 1),
   ("Incremento neto de efectivo", "EFE", "incremento_neto", 1),
   ("Efectivo al principio del año", "EFE", "efectivo_principio", 1),
   ("Efectivo al fin del año", "EFE", "efectivo_fin", 1),
 ]},
 {"hoja": "ECP auditado", "periodos": ["2023", "2024", "2025"], "filas": [
   ("Saldo inicial", "ECP", "saldo_inicial", 1),
   ("(+) Utilidad del ejercicio", "ECP", "utilidad", 1),
   ("(+) Otros resultados integrales (actuarial)", "ECP", "ori", 1),
   ("(−) Dividendos", "ECP", "dividendos", 1),
   ("Saldo final", "ECP", "saldo_final", 1),
   ("Capital", "ECP", "capital", 1),
   ("Reserva legal", "ECP", "reserva_legal", 1),
   ("Reserva facultativa", "ECP", "reserva_facultativa", 1),
   ("Resultados acumulados por adopción NIIF", "ECP", "adopcion_niif", 1),
   ("ORI (ganancia/pérdida actuarial)", "ECP", "ori_acum", 1),
   ("Utilidades acumuladas", "ECP", "utilidades_acum", 1),
   ("Total patrimonio", "ECP", "total_patrimonio", 1),
 ]},
 {"hoja": "Notas informe", "periodos": ["2023", "2024", "2025"], "filas": [
   ("Utilidad antes de impuesto a la renta", "NOTAS", "util_antes", 1),
   ("(+) Gastos no deducibles permanentes", "NOTAS", "gastos_no_deduc", 1),
   ("(−) Deducciones adicionales", "NOTAS", "deducciones_adic", 1),
   ("(±) Dif. temporaria — deterioro CxC", "NOTAS", "dt_deterioro", 1),
   ("(+) Dif. temporaria — provisiones desahucio/jubilación", "NOTAS", "dt_desahucio_gen", 1),
   ("(−) Reversión provisiones", "NOTAS", "dt_desahucio_rev", 1),
   ("Utilidad gravable", "NOTAS", "util_gravable", 1),
   ("IR causado", "NOTAS", "ir_causado", 1),
   ("Saldo al 1 de enero", "NOTAS", "ppe_saldo_ini", 1),
   ("(+) Adiciones / (−) bajas netas", "NOTAS", "ppe_adiciones", 1),
   ("(−) Gasto de depreciación", "NOTAS", "ppe_depreciacion", 1),
   ("Saldo final", "NOTAS", "ppe_saldo_fin", 1),
   ("Clientes no relacionados (bruto)", "NOTAS", "cxc_clientes_bruto", 1),
   ("(−) Provisión cuentas incobrables", "NOTAS", "cxc_provision", 1),
   ("Movimiento provisión — saldo inicial", "NOTAS", "cxc_mov_inicial", -1),
   ("Movimiento provisión — del año", "NOTAS", "cxc_mov_delanio", -1),
   ("Cuentas por pagar — con los accionistas", "NOTAS", "cxp_accionistas", 1),
   ("Dividendos por pagar", "NOTAS", "dividendos_pagar", 1),
   ("Cuentas por cobrar a relacionadas (clientes = no relacionados)", "NOTAS", "cxc_relacionadas", 1),
 ]},
]
_HOJAS_AUDITADO = {t["hoja"] for t in AUDITADOS_SPEC}


def _cuentas_eri(data):
    out = []
    for p in data.get("periodos", []):
        if str(p.get("hoja", "")).startswith("ERI"):
            out += p.get("cuentas", [])
    return out


def _cuadre_esf(data):
    """Por cada hoja ESF del input: Activos (cod '1') vs Pasivo+Patrimonio
    (cod '2' + '3'). Cuadra si |dif| < 0.01."""
    res = {}
    for p in data.get("periodos", []):
        if not str(p.get("hoja", "")).startswith("ESF"):
            continue
        v = {}
        for c in p.get("cuentas", []):
            cod = str(c.get("codigo") or "")
            if cod in ("1", "2", "3"):
                v[cod] = c.get("valor") or 0.0
        a = v.get("1", 0.0)
        pp = v.get("2", 0.0) + v.get("3", 0.0)
        res[p["hoja"]] = {"activos": round(a, 2), "pasivo_patrimonio": round(pp, 2),
                          "dif": round(a - pp, 2), "cuadra": abs(a - pp) < 0.01}
    return res


def _sin_clasificar(data):
    """Cuentas de gasto (grupo 5, hoja) que M-C no logra clasificar (M37)."""
    cuentas = _cuentas_eri(data)
    cods = [str(c.get("codigo") or "") for c in cuentas]
    nombre = {}
    for c in cuentas:
        cod = str(c.get("codigo") or "")
        if cod and cod not in nombre and (c.get("cuenta") or ""):
            nombre[cod] = c["cuenta"]
    def hoja(cod):
        return not any(o != cod and o.startswith(cod + ".") for o in cods)
    def padre(cod):
        partes = cod.split(".")
        for i in range(len(partes) - 1, 0, -1):
            anc = ".".join(partes[:i])
            if nombre.get(anc):
                return nombre[anc]
        return ""
    pend, vistos = [], set()
    for c in cuentas:
        cod = str(c.get("codigo") or "")
        if cod in vistos or not ((cod == "5" or cod.startswith("5.")) and hoja(cod)):
            continue
        if cod.startswith("5.3") or cod.startswith("5.4"):
            continue
        if M_C.clasificar_gasto(cod, c.get("cuenta"), grupo_padre=padre(cod)) == "Sin clasificar":
            pend.append({"codigo": cod, "cuenta": (c.get("cuenta") or "")})
        vistos.add(cod)
    return pend


def controles(salida, data):
    rep = {"cuadre_esf": _cuadre_esf(data),
           "sin_clasificar": _sin_clasificar(data),
           "excel_integro": None, "refs_rotas": None}
    try:
        import openpyxl
        wb = openpyxl.load_workbook(salida, data_only=False)
        rotas = 0
        for s in wb.sheetnames:
            ws = wb[s]
            for row in ws.iter_rows():
                for cell in row:
                    if isinstance(cell.value, str) and "#REF!" in cell.value:
                        rotas += 1
        rep["excel_integro"] = True
        rep["refs_rotas"] = rotas
    except Exception as e:                       # pragma: no cover
        rep["excel_integro"] = False
        rep["error"] = str(e)
    rep["ok"] = (all(x["cuadra"] for x in rep["cuadre_esf"].values())
                 and not rep["sin_clasificar"]
                 and rep["excel_integro"] and (rep["refs_rotas"] == 0))
    return rep


def generar(plantilla, salida, data, informes=None):
    data = dict(data)
    # 1. auditados desde los informes (M-D), reemplazando las tablas de ese nombre
    if informes:
        aud = M_D.assemble(informes, AUDITADOS_SPEC)
        otras = [t for t in data.get("tablas", []) if t["hoja"] not in _HOJAS_AUDITADO]
        data["tablas"] = aud + otras
    # 2. M-A (periodos + tablas) -> intermedio
    tmp = tempfile.mktemp(suffix=".xlsx")
    log_ma = M_A.cargar(plantilla, tmp, data)
    # 3. M-E (Mapeo Ingresos/Gastos) -> salida
    stats_me = M_E.construir(tmp, salida, _cuentas_eri(data))
    try:
        os.remove(tmp)
    except OSError:
        pass
    # 4. controles
    rep = controles(salida, data)
    return {"m_a": log_ma, "m_e": stats_me, "controles": rep}


# ----------------- autoprueba sintetica (sin datos de cliente, M35) -----------------
def _autoprueba():
    ok = tot = 0
    def chk(nombre, got, exp):
        nonlocal ok, tot
        tot += 1
        if got == exp:
            ok += 1
        else:
            print("  XX %-34s got=%r exp=%r" % (nombre, got, exp))
    # contrato de auditados: 4 tablas, conceptos no vacios
    chk("4 tablas auditado", [t["hoja"] for t in AUDITADOS_SPEC],
        ["ESF auditado", "EFE auditado", "ECP auditado", "Notas informe"])
    # cuadre ESF: balanceado vs descuadrado
    data = {"periodos": [
        {"hoja": "ESF 2025", "cuentas": [
            {"codigo": "1", "valor": 300.0}, {"codigo": "2", "valor": 200.0},
            {"codigo": "3", "valor": 100.0}]},
        {"hoja": "ESF 2024", "cuentas": [
            {"codigo": "1", "valor": 300.0}, {"codigo": "2", "valor": 150.0},
            {"codigo": "3", "valor": 100.0}]},                     # descuadra 50
        {"hoja": "ERI 2025", "cuentas": [
            {"codigo": "5.2.1", "cuenta": "Sueldos"},              # -> Personal
            {"codigo": "5.2.9", "cuenta": "Algo rarisimo xyz"},   # -> Sin clasificar
            {"codigo": "5.3.1", "cuenta": "Participacion trabajadores"}]},  # excluido
    ]}
    cu = _cuadre_esf(data)
    chk("ESF 2025 cuadra", cu["ESF 2025"]["cuadra"], True)
    chk("ESF 2024 descuadra", cu["ESF 2024"]["cuadra"], False)
    chk("ESF 2024 dif", cu["ESF 2024"]["dif"], 50.0)
    sc = _sin_clasificar(data)
    chk("sin_clasificar", [x["codigo"] for x in sc], ["5.2.9"])   # 5.3.1 excluido; 5.2.1 clasifica
    chk("cuentas_eri union", len(_cuentas_eri(data)), 3)
    print("M-F autoprueba: %d/%d" % (ok, tot))
    return ok == tot


if __name__ == "__main__":
    import sys, json
    if len(sys.argv) > 3:          # modo real: input.json plantilla salida [informes...]
        data = json.load(open(sys.argv[1]))
        informes = [open(p, encoding="utf-8").read() for p in sys.argv[4:]] or None
        rep = generar(sys.argv[2], sys.argv[3], data, informes)
        print(json.dumps(rep["controles"], ensure_ascii=False, indent=1))
    else:
        sys.exit(0 if _autoprueba() else 1)
