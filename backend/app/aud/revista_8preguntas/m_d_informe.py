# -*- coding: utf-8 -*-
"""
M-D - Extraccion de informes auditados (EEFF) -> estructura normalizada de AUDITADOS
que M-A escribe en las tablas 'ESF auditado', 'EFE auditado', 'ECP auditado' y
'Notas informe' de la plantilla. Lee el TEXTO del informe (en produccion lo da
pdfplumber; aqui lo da el conector M365). Sin datos de cliente en el codigo (M35):
solo etiquetas estandar NIIF (firma) y reglas de ensamble. Lo no hallado queda 0
en tablas de referencia (lineas ausentes del EEFF = saldo cero), M37.

Reglas de ensamble (verificadas contra THB):
- cada columna-anio se toma del informe donde ese anio es el CORRIENTE (no del
  comparativo restado): asi una reclasificacion (p.ej. efectivo<->activos
  financieros 2025) no contamina el anio anterior.
- el anio mas antiguo sin informe propio (p.ej. dic-2022) se toma del COMPARATIVO
  del informe mas viejo disponible (informe 2023).

Numeros en cualquier formato regional (CLAUDE.md): US '1,159,481.00' y
europeo '1.159.481,00'; parentesis = negativo; guion '-' = 0.
"""
import re

# ----------------- utilidades de texto y numero -----------------
_ACC = str.maketrans("áéíóúÁÉÍÓÚñÑüÜ", "aeiouAEIOUnNuU")

def _da(s):
    """Quita acentos 1:1 (no cambia longitud ni posiciones de digitos)."""
    return (s or "").translate(_ACC)

def _parse_amount(tok):
    """US/EU/parentesis/guion -> float. Heuristica: el separador decimal es el
    que aparece de ultimo si deja 1-2 digitos finales; si no, no hay decimales."""
    t = (tok or "").strip()
    if t in ("-", "–", "—", ""):
        return 0.0
    neg = (t.startswith("(") and t.endswith(")"))
    t = t.strip("()").replace(" ", "")
    if t.startswith("-"):
        neg = True
    t = t.lstrip("+-")
    if not re.search(r"\d", t):
        return 0.0
    last_dot, last_com = t.rfind("."), t.rfind(",")
    if last_dot == -1 and last_com == -1:
        val = float(t)
    else:
        dec = "." if last_dot > last_com else ","
        pos = t.rfind(dec)
        ent = re.sub(r"[.,]", "", t[:pos])
        frac = re.sub(r"[.,]", "", t[pos + 1:])
        # si lo que sigue al 'decimal' tiene != 1-2 digitos, es separador de miles
        if len(frac) in (1, 2):
            val = float((ent or "0") + "." + frac)
        else:
            val = float(re.sub(r"[.,]", "", t))
    return -val if neg else val

def _is_value(tok):
    """True si el token es un VALOR (no una referencia de nota de 1-2 digitos)."""
    t = tok.strip()
    if t in ("-", "–", "—"):
        return True
    if "(" in t or ")" in t:
        return bool(re.search(r"\d", t))  # '(34.173)' si; 'adjunto)' no
    if re.fullmatch(r"-?\d{1,2}", t):     # referencia de nota (1-2 digitos pelados)
        return False
    if re.fullmatch(r"-?\d[\d.,]*%?", t):
        return not t.endswith("%")        # '25%' no es un valor monetario
    return False

def _rx(label):
    """Regex flexible (espacios -> \\s+, sin acentos, case-insensitive).
    Si 'label' empieza con 'rx:' el resto se usa como regex cruda (ya con \\s+)."""
    if label.startswith("rx:"):
        return re.compile(_da(label[3:]), re.I)
    pat = re.escape(_da(label)).replace(r"\ ", r"\s+")
    return re.compile(pat, re.I)

def _vals_after(text, label, n=2, start=0, window=200):
    """Encuentra 'label' desde 'start'; devuelve (lista de n valores, fin_idx) o
    (None, start). Toma los primeros n tokens que son VALOR en la ventana."""
    m = _rx(label).search(text, start)
    if not m:
        return None, start
    win = text[m.end():m.end() + window]
    out = []
    for tok in win.split():
        if _is_value(tok):
            out.append(_parse_amount(tok))
            if len(out) == n:
                break
    if len(out) < n:
        out += [0.0] * (n - len(out))
    return out, m.end()

def anios(text):
    """(anio_corriente, anio_anterior) del encabezado 'DEL YYYY Y YYYY'."""
    t = _da(text)
    m = re.search(r"31\s+DE\s+DICIEMBRE\s+DEL\s+(20\d\d)\s+Y\s+(20\d\d)", t, re.I)
    if not m:
        m = re.search(r"(20\d\d)\s+Y\s+(20\d\d)", t)
    return (int(m.group(1)), int(m.group(2)))

def _slice(text, start_pat, end_pats):
    # sensible a mayusculas a proposito: los encabezados reales de los estados van
    # en MAYUSCULAS; el INDICE del inicio los lista en minusculas y debe saltarse.
    t = _da(text)
    ms = re.search(_da(start_pat), t)
    if not ms:
        return ""
    i = ms.start()
    j = len(t)
    for ep in end_pats:
        me = re.search(_da(ep), t[ms.end():])
        if me:
            j = min(j, ms.end() + me.start())
    return t[i:j]

# ----------------- extractores por estado -----------------
# Cada entrada: concepto_interno -> etiqueta de anclaje (texto del informe).
ESF_CORR = [
    ("efectivo", "Efectivo y equivalentes de efectivo"),
    ("activos_financieros", "Activos financieros mantenidos al vencimiento"),
    ("cxc_corto", "comerciales y otras cuentas por cobrar"),
    ("otros_activos", "Otros activos"),
    ("activos_imp_corr", "Activos por impuestos corrientes"),
    ("cxp_corto", "comerciales y otras cuentas por pagar"),
    ("oblig_acumuladas", "Obligaciones acumuladas"),
    ("pasivos_imp_corr", "Pasivos por impuestos corrientes"),
    ("total_act_corr", "Total activos corrientes"),
    ("total_pas_corr", "Total pasivos corrientes"),
]
ESF_NOCORR = [
    ("ppe", "Propiedades y equipos"),
    ("otras_cxc_largo", "Otras cuentas por cobrar"),
    ("activos_imp_dif", "Activos por impuestos diferidos"),
    ("otras_cxp_largo", "Otras cuentas por pagar"),
    ("oblig_beneficios", "Obligacion por beneficios definidos"),
    ("total_act_nocorr", "Total activos no corrientes"),
    ("total_pas_nocorr", "Total pasivos no corrientes"),
    ("patrimonio", "PATRIMONIO ("),
    ("total_activos", r"rx:TOTAL\s+ACTIVOS(?!\s+no\b)"),
    ("total_pas_patr", "TOTAL PASIVO + PATRIMONIO"),
]

def esf(text):
    sec = _slice(text, r"SITUACION\s+FINANCIERA",
                 [r"RESULTADOS\s+INTEGRAL", r"NOTAS\s+A\s+LOS\s+ESTADOS"])
    # dividir en corriente / no corriente en el primer 'NO CORRIENTE'
    k = sec.find("NO CORRIENTE")
    corr, nocorr = (sec[:k], sec[k:]) if k != -1 else (sec, "")
    out = {}
    for key, lab in ESF_CORR:
        v, _ = _vals_after(corr, lab, 2)
        if v is not None:
            out[key] = v
    for key, lab in ESF_NOCORR:
        v, _ = _vals_after(nocorr, lab, 2)
        if v is not None:
            out[key] = v
    # oblig. bancarias: en 2024/2023 va en el pasivo corriente, pero en 2025 queda
    # como linea al pie (nota 12), fuera del bloque; se busca en TODA la seccion.
    v, _ = _vals_after(sec, "Obligaciones bancarias y financieras", 2)
    if v is not None:
        out["oblig_bancarias"] = v
    return out

EFE_ROWS = [
    ("recibido_clientes", "Recibido de clientes"),
    ("pagos_prov_emp", "Pagos a proveedores y a empleados"),
    ("intereses_pagados", "Intereses pagados"),
    ("efectivo_operacion", "proveniente de actividades de operacion"),
    ("adq_venta_ppe", "de propiedades y equipos"),
    ("efectivo_inversion", "utilizado en actividades de inversion"),
    ("dism_activos_fin", "Disminucion de activos financieros"),
    ("dism_oblig_fin", "Disminucion de obligaciones Financieras"),
    ("dividendos", "Dividendos"),
    ("efectivo_financiamiento", "de actividades de financiam"),
    ("incremento_neto", "Incremento neto de efectivo"),
    ("efectivo_principio", "Efectivo al principio del ano"),
    ("efectivo_fin", "Efectivo al fin del ano"),
]

def efe(text):
    sec = _slice(text, r"FLUJOS\s+DE\s+EFECTIVO",
                 [r"NOTAS\s+A\s+LOS\s+ESTADOS", r"NOTA\s+1\b"])
    out, cur = {}, 0
    for key, lab in EFE_ROWS:
        v, end = _vals_after(sec, lab, 2, cur)
        if v is not None:
            out[key] = v
            cur = end           # cursor hacia adelante (respeta el orden del EFE)
    return out

def ecp(text):
    sec = _slice(text, r"CAMBIOS\s+EN\s+EL\s+PATRIMONIO",
                 [r"FLUJOS\s+DE\s+EFECTIVO", r"NOTAS\s+A\s+LOS\s+ESTADOS"])
    comp = {}
    anchors = []
    for m in re.finditer(r"Saldo al 31 de diciembre de (20\d\d)", sec, re.I):
        y = int(m.group(1))
        v, _ = _vals_after(sec, "Saldo al 31 de diciembre de %d" % y, 7, m.start())
        comp[y] = v
        anchors.append((y, m.start(), m.end()))
    anchors.sort(key=lambda a: a[1])
    mov = {}
    for idx in range(1, len(anchors)):
        y = anchors[idx][0]
        seg = sec[anchors[idx - 1][2]:anchors[idx][1]]
        def tot(lbl):
            v, _ = _vals_after(seg, lbl, 7)
            return v[6] if v else 0.0
        mov[y] = {
            "utilidad": tot("Utilidad del Ejercicio"),
            "ori": tot("Otros Resultados Integrales"),
            "dividendos": tot("Dividendos"),
        }
    return {"comp": comp, "mov": mov}

def notas(text):
    out = {}
    # --- conciliacion tributaria ---
    con = _slice(text, r"Conciliacion\s+tributaria",
                 [r"Movimiento\s+de\s+la\s+provision\s+de\s+impuesto"])
    for key, lab in [
        ("util_antes", "estados financieros antes de impuesto"),
        ("gastos_no_deduc", "Gastos no deducibles permanentes"),
        ("deducciones_adic", "Deducciones adicionales"),
        ("dt_deterioro", "deterioro"),
        ("dt_desahucio_gen", "Generacion por provisiones"),
        ("dt_desahucio_rev", "Reversion por provisiones"),
        ("util_gravable", "Utilidad gravable"),
        ("ir_causado", "corriente cargado a resultados"),
    ]:
        v, _ = _vals_after(con, lab, 2)
        if v is not None:
            out[key] = v
    # --- movimiento de PPE (nota propiedades y equipo) ---
    ppe_sec = _slice(text, r"Saldo\s+al\s+1\s+de\s+enero",
                     [r"NOTA\s+\d", r"CUENTAS\s+POR\s+PAGAR"])
    for key, lab in [
        ("ppe_saldo_ini", "Saldo al 1 de enero"),
        ("ppe_adiciones", "Adiciones"),
        ("ppe_depreciacion", "Gasto depreciacion de activos fijos"),
        ("ppe_saldo_fin", "Total"),
    ]:
        v, _ = _vals_after(ppe_sec, lab, 2)
        if v is not None:
            out[key] = v
    # --- cuentas por cobrar (composicion y movimiento de provision) ---
    cxc_sec = _slice(text, r"CUENTAS\s+POR\s+COBRAR\s+COMERCIALES",
                     [r"PROPIEDADES\s+Y\s+EQUIPO"])
    for key, lab in [
        ("cxc_clientes_bruto", "Clientes No relacionados"),
        ("cxc_provision", "Provision cuentas incobrables"),
    ]:
        v, _ = _vals_after(cxc_sec, lab, 2)
        if v is not None:
            out[key] = v
    # movimiento de la provision de incobrables (sub-bloque de la nota CxC)
    mov = _slice(text, r"Movimiento\s+de\s+la\s+provision\s+de\s+cuentas\s+incobrables",
                 [r"Diciembre\s+31", r"NOTA\s+\d", r"PROPIEDADES\s+Y\s+EQUIPO"])
    for key, lab in [("cxc_mov_inicial", r"rx:(?:Saldos?\s+al\s+comienzo\s+del\s+ano|Saldo\s+inicial)"),
                     ("cxc_mov_delanio", "Provision del ano")]:
        v, _ = _vals_after(mov, lab, 2)
        if v is not None:
            out[key] = v
    # nota de cuentas por pagar: con los accionistas / dividendos por pagar
    cxp_sec = _slice(text, r"CUENTAS\s+POR\s+PAGAR\s+COMERCIALES",
                     [r"IMPUESTOS", r"OBLIGACION(ES)?\s+POR\s+BENEFICIOS"])
    for key, lab in [("cxp_accionistas", "Con los accionistas"),
                     ("dividendos_pagar", "Dividendos por pagar")]:
        v, _ = _vals_after(cxp_sec, lab, 2)
        if v is not None:
            out[key] = v
    return out

def parse_informe(text):
    cur, prior = anios(text)
    return {"cur": cur, "prior": prior,
            "ESF": esf(text), "EFE": efe(text),
            "ECP": ecp(text), "NOTAS": notas(text)}

# ----------------- ensamble multi-anio -----------------
def _year_of(period):
    m = re.search(r"(20\d\d)", period)
    return int(m.group(1)) if m else None

def _source(year, informes):
    for inf in informes:
        if inf["cur"] == year:
            return inf, "cur"
    for inf in informes:
        if inf["prior"] == year:
            return inf, "prior"
    return None, None

def _cell(inf, col, statement, concept):
    d = inf[statement].get(concept)
    if d is None:
        return 0.0                      # linea ausente del EEFF = saldo cero (M37)
    return d[0] if col == "cur" else d[1]

def assemble(textos, spec):
    """textos: lista de textos de informe. spec: lista de tablas destino; cada
    tabla = {hoja, periodos, filas:[(etiqueta_plantilla, statement, concept, signo)]}.
    Devuelve la estructura 'tablas' que consume M-A."""
    inf = [parse_informe(t) for t in textos]
    tablas = []
    for tb in spec:
        filas = {}
        for etiqueta, statement, concept, signo in tb["filas"]:
            vals = []
            for per in tb["periodos"]:
                y = _year_of(per)
                src, col = _source(y, inf)
                if src is None:
                    vals.append(None)
                    continue
                vals.append(round(signo * _ecp_or_cell(src, col, statement, concept, y), 2))
            filas[etiqueta] = vals
        tablas.append({"hoja": tb["hoja"], "periodos": tb["periodos"], "filas": filas})
    return tablas

def _ecp_or_cell(inf, col, statement, concept, year):
    if statement != "ECP":
        return _cell(inf, col, statement, concept)
    # ECP: cada anio Y usa comp[Y-1] (apertura) y mov[Y]
    comp, mov = inf["ECP"]["comp"], inf["ECP"]["mov"]
    op = comp.get(year - 1, [0] * 7)
    cl = comp.get(year, [0] * 7)
    mv = mov.get(year, {"utilidad": 0, "ori": 0, "dividendos": 0})
    table = {
        "saldo_inicial": op[6], "utilidad": mv["utilidad"], "ori": mv["ori"],
        "dividendos": mv["dividendos"], "saldo_final": cl[6],
        "capital": op[0], "reserva_legal": op[1], "reserva_facultativa": op[2],
        "adopcion_niif": op[3], "ori_acum": op[4], "utilidades_acum": op[5],
        "total_patrimonio": op[6],
    }
    return table.get(concept, 0.0)


# ----------------- autoprueba sintetica (sin datos de cliente, M35) -----------------
# Dos mini-informes ficticios de "DEMO S.A." con una reclasificacion efectivo<->
# activos financieros en el ano corriente, en formatos regionales distintos.
_DEMO_2025 = (
    "DEMO S.A.  ESTADOS FINANCIEROS  31 DE DICIEMBRE DEL 2025 Y 2024 "
    "ESTADO DE SITUACION FINANCIERA  31 DE DICIEMBRE DEL 2025 Y 2024 "
    "Activo a Notas 2025 2024 "
    "ACTIVO CORRIENTE "
    "Efectivo y equivalentes de efectivo 3 100 150 "
    "Activos financieros mantenidos al vencimiento 4 900 800 "
    "Total activos corrientes 1,000 850 "
    "ACTIVO NO CORRIENTE "
    "TOTAL ACTIVOS 1,000 850 "
)
_DEMO_2024 = (  # formato europeo (punto = miles); sin linea de activos financieros
    "DEMO S.A.  ESTADOS FINANCIEROS  31 DE DICIEMBRE DEL 2024 Y 2023 "
    "ESTADO DE SITUACION FINANCIERA  31 DE DICIEMBRE DEL 2024 Y 2023 "
    "Activo a Notas 2024 2023 "
    "ACTIVO CORRIENTE "
    "Efectivo y equivalentes de efectivo 3 850 700 "
    "Total activos corrientes 850 700 "
    "ACTIVO NO CORRIENTE "
    "TOTAL ACTIVOS 850 700 "
)

def _autoprueba():
    ok = tot = 0
    def chk(nombre, got, exp):
        nonlocal ok, tot
        tot += 1
        if got == exp:
            ok += 1
        else:
            print("  XX %-40s got=%r exp=%r" % (nombre, got, exp))
    # parser regional
    chk("US miles+dec", _parse_amount("178,259.63"), 178259.63)
    chk("EU miles+dec", _parse_amount("178.259,63"), 178259.63)
    chk("plano", _parse_amount("183724.10"), 183724.10)
    chk("parentesis", _parse_amount("(34.173)"), -34173.0)
    chk("guion=0", _parse_amount("-"), 0.0)
    # referencia de nota no es valor; '(1)' si lo seria solo con digito
    chk("nota-ref no-valor", _is_value("11"), False)
    chk("texto con ) no-valor", _is_value("adjunto)"), False)
    # encabezado
    chk("anios", anios(_DEMO_2025), (2025, 2024))
    # ensamble: regla "cada anio desde su propio informe" + ausente->0
    spec = [{"hoja": "ESF auditado", "periodos": ["2023", "2024", "2025"], "filas": [
        ("Efectivo", "ESF", "efectivo", 1),
        ("Activos financieros", "ESF", "activos_financieros", 1),
    ]}]
    tb = assemble([_DEMO_2024, _DEMO_2025], spec)[0]["filas"]
    # efectivo: 2023<-informe2024(prior)=700; 2024<-informe2024(cur)=850 (NO el
    # restado 50 del informe2025); 2025<-informe2025(cur)=100
    chk("efectivo serie", tb["Efectivo"], [700.0, 850.0, 100.0])
    # activos financieros: ausente en informe2024 -> 0 en 2023 y 2024; 900 en 2025
    chk("activos fin. serie", tb["Activos financieros"], [0.0, 0.0, 900.0])
    print("M-D autoprueba: %d/%d" % (ok, tot))
    return ok == tot


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:   # modo diagnostico: pasar rutas de informes reales
        for t in (open(p, encoding="utf-8").read() for p in sys.argv[1:]):
            p = parse_informe(t)
            print("informe %d/%d: ESF=%d EFE=%d ECPcomp=%d NOTAS=%d" % (
                p["cur"], p["prior"], len(p["ESF"]), len(p["EFE"]),
                len(p["ECP"]["comp"]), len(p["NOTAS"])))
    else:
        sys.exit(0 if _autoprueba() else 1)
