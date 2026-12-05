# -*- coding: utf-8 -*-
"""
M-G - Endurecer (robustez ante selectores sin elegir).

Las laminas de dashboard de la plantilla de las 8 preguntas ("Gastos por tipo",
"Ingresos por tipo", etc.) traen celdas selectoras de periodo
(`=MATCH($C$10,{"2023","2024","2025","jul-25","jul-26"},0)`) que alimentan los
`INDEX(...,$Z$3)` de los graficos. Si el selector esta VACIO o trae una etiqueta
que no esta en el arreglo, `MATCH` devuelve `#N/A` y lo heredan todas las celdas
dependientes (en el v23: 58 celdas `#N/A` en Gastos/Ingresos por tipo). Esos
errores viajan a cualquier libro de cliente construido desde la plantilla.

Este modulo los elimina de raiz, de forma GENERICA y por edicion XML directa
(preserva graficos, formulas e hipervinculos, igual que M-B). Envuelve cada
`MATCH(<selector>,{<items>},0)` en `IFERROR(MATCH(...),<default>)`, con un
default que apunta a los ultimos periodos del arreglo (corte anterior vs corte
actual, coherente con M65): si hay k selectores y n periodos, el i-esimo selector
(en orden de aparicion) toma como default `n-k+1+i`. Asi, con los selectores
vacios la lamina muestra por defecto la comparacion corte-vs-corte y NUNCA
#N/A; si el usuario elige un periodo en el dropdown, el `MATCH` resuelve y manda.

Sin datos de cliente (M35): opera sobre la estructura de la plantilla.
Idempotente: un `MATCH` ya envuelto en `IFERROR` no se vuelve a envolver.
"""
import re, os, zipfile, shutil, tempfile

# MATCH de selector dentro de <f>...</f>: el 2o argumento es un arreglo-constante
# de SOLO cadenas (etiquetas de periodo); el 3ro es 0 (exacto). Las comillas pueden
# venir escapadas (&quot;, libros de Excel) o literales (", libros de openpyxl).
_Q = r'(?:&quot;|")'
SEL_RE = re.compile(
    r'MATCH\((\$?[A-Z]{1,3}\$?\d+),\{((?:' + _Q + r'[^"&]*' + _Q + r',?)+)\},0\)')

# Busqueda de saldo por codigo que emite M-B:
#   INDEX('Hoja'!$C:$C,MATCH("1.1",'Hoja'!$A:$A,0))  (o intra-hoja: INDEX($C:$C,MATCH("1.1",$A:$A,0)))
# Un codigo que el plan del cliente no tiene -> MATCH #N/A, que se propaga a las
# laminas. Se envuelve en IFERROR(...,0): cuenta ausente = 0 (no es error).
_SH = r"(?:(?:&apos;|')[^'&]+(?:&apos;|')!)?"   # 'Hoja'! opcional (intra-hoja)
BUS_RE = re.compile(
    r'INDEX\(' + _SH + r'\$[A-Z]{1,3}:\$[A-Z]{1,3},'
    r'MATCH\(' + _Q + r'[\d.]+' + _Q + r',' + _SH + r'\$[A-Z]{1,3}:\$[A-Z]{1,3},0\)\)')


def _attr(tag, name):
    m = re.search(r'\b%s="([^"]+)"' % re.escape(name), tag)
    return m.group(1) if m else None


def _sheet_files(root):
    """Nombre de hoja -> archivo sheetN.xml (independiente del orden de atributos)."""
    wb = open(os.path.join(root, 'xl', 'workbook.xml'), encoding='utf-8').read()
    rels = open(os.path.join(root, 'xl', '_rels', 'workbook.xml.rels'), encoding='utf-8').read()
    rid2t = {}
    for tag in re.findall(r'<Relationship\b[^>]*/?>', rels):
        rid, tgt = _attr(tag, 'Id'), _attr(tag, 'Target')
        if rid and tgt:
            rid2t[rid] = tgt
    out = {}
    for tag in re.findall(r'<sheet\b[^>]*/?>', wb):
        name, rid = _attr(tag, 'name'), _attr(tag, 'r:id')
        if name and rid and rid in rid2t:
            out[name] = os.path.join(root, 'xl', rid2t[rid].replace('/xl/', '').lstrip('/'))
    return out


def _ya_envuelto(xml_f, span):
    """True si el MATCH en `span` ya viene inmediatamente dentro de IFERROR(."""
    i = span[0]
    return xml_f[max(0, i - 8):i].endswith('IFERROR(')


def endurecer(plantilla_in, plantilla_out):
    tmp = tempfile.mkdtemp()
    with zipfile.ZipFile(plantilla_in) as z:
        z.extractall(tmp)
    sm = _sheet_files(tmp)
    stats = {'por_hoja': {}, 'total_wraps': 0, 'total_busquedas': 0}
    for hoja, fn in sm.items():
        xml = open(fn, encoding='utf-8').read()
        # --- paso 1: selectores de periodo MATCH(...,{...},0) -> IFERROR(...,default) ---
        orden = []
        for mm in SEL_RE.finditer(xml):
            if _ya_envuelto(xml, mm.span()):
                continue
            if mm.group(0) not in orden:
                orden.append(mm.group(0))
        n = (len(re.findall(_Q, orden[0])) // 2) if orden else 0
        k = len(orden)
        defaults = {sel: (n - k + 1 + i) for i, sel in enumerate(orden)}
        conv = [0]
        bus = [0]

        def repl_sel(m):
            whole = m.group(0)
            if _ya_envuelto(m.string, m.span()):
                return whole
            d = defaults.get(whole)
            if d is None:
                return whole
            conv[0] += 1
            return 'IFERROR(%s,%d)' % (whole, d)

        def repl_bus(m):
            whole = m.group(0)
            if _ya_envuelto(m.string, m.span()):
                return whole
            bus[0] += 1
            return 'IFERROR(%s,0)' % whole

        div = [0]

        def dentro_f(m):
            cuerpo = SEL_RE.sub(repl_sel, m.group(2))      # paso 1
            cuerpo = BUS_RE.sub(repl_bus, cuerpo)          # paso 2 (busquedas por codigo)
            # paso 3: ratio aritmetico puro (tiene '/', sin llamadas a funcion) ->
            # IFERROR(...,0). Un denominador 0 (base ausente del cliente) = 0, no error.
            if '/' in cuerpo and '(' not in cuerpo and not cuerpo.startswith('IFERROR'):
                cuerpo = 'IFERROR(%s,0)' % cuerpo
                div[0] += 1
            return '<f%s>%s</f>' % (m.group(1), cuerpo)

        xml2 = re.sub(r'<f([^>]*)>(.*?)</f>', dentro_f, xml, flags=re.S)
        if conv[0] or bus[0] or div[0]:
            entry = {}
            if conv[0]:
                entry = {'selectores': k, 'n_periodos': n, 'wraps': conv[0], 'defaults': list(defaults.values())}
            if bus[0]:
                entry['busquedas'] = bus[0]
            if div[0]:
                entry['ratios'] = div[0]
            stats['por_hoja'][hoja] = entry
            stats['total_wraps'] += conv[0]
            stats['total_busquedas'] += bus[0]
            stats['total_ratios'] = stats.get('total_ratios', 0) + div[0]
            open(fn, 'w', encoding='utf-8').write(xml2)
    if os.path.exists(plantilla_out):
        os.remove(plantilla_out)
    zf = zipfile.ZipFile(plantilla_out, 'w', zipfile.ZIP_DEFLATED)
    for base, _, files in os.walk(tmp):
        for f in files:
            full = os.path.join(base, f)
            zf.write(full, os.path.relpath(full, tmp))
    zf.close()
    shutil.rmtree(tmp)
    return stats


if __name__ == '__main__':
    import sys, json
    print(json.dumps(endurecer(sys.argv[1], sys.argv[2]), ensure_ascii=False, indent=1))
