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
    stats = {'por_hoja': {}, 'total_wraps': 0}
    for hoja, fn in sm.items():
        xml = open(fn, encoding='utf-8').read()
        # selectores distintos en orden de aparicion (dentro de <f>)
        orden = []
        for mm in SEL_RE.finditer(xml):
            if _ya_envuelto(xml, mm.span()):
                continue
            if mm.group(0) not in orden:
                orden.append(mm.group(0))
        if not orden:
            continue
        # n = numero de etiquetas del arreglo (cuenta delimitadores / 2)
        n = len(re.findall(_Q, orden[0])) // 2
        k = len(orden)
        defaults = {sel: (n - k + 1 + i) for i, sel in enumerate(orden)}
        conv = [0]

        def repl(m):
            whole = m.group(0)
            if _ya_envuelto(m.string, m.span()):
                return whole
            d = defaults.get(whole)
            if d is None:
                return whole
            conv[0] += 1
            return 'IFERROR(%s,%d)' % (whole, d)

        xml2 = re.sub(r'<f([^>]*)>(.*?)</f>',
                      lambda m: '<f%s>%s</f>' % (m.group(1), SEL_RE.sub(repl, m.group(2))),
                      xml, flags=re.S)
        if conv[0]:
            stats['por_hoja'][hoja] = {'selectores': k, 'n_periodos': n,
                                       'wraps': conv[0], 'defaults': list(defaults.values())}
            stats['total_wraps'] += conv[0]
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
