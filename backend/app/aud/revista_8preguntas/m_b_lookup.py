# -*- coding: utf-8 -*-
"""
M-B - Referencias por codigo/nombre: convierte las referencias POSICIONALES a las
hojas de periodo ('ESF 2023'!C4) en busqueda por CODIGO
(INDEX('ESF 2023'!$C:$C, MATCH("1.1.1.1", 'ESF 2023'!$A:$A, 0))), por edicion XML
directa (preserva graficos, formulas e hipervinculos). Sin datos de cliente (M35).

Solo convierte referencias cuyo ancla de fila tiene un codigo UNICO en la hoja de
periodo (columna A). Deja como estan las referencias a filas sin codigo (totales,
cuadres) y a codigos duplicados (ambiguos), y las reporta. Las referencias por
SUMIF sobre el codigo ($A:$A) ya son robustas y no se tocan (no llevan fila).
"""
import re, os, zipfile, shutil, tempfile
from xml.sax.saxutils import escape

PERIODO_RE = r"(?:ESF 20\d\d|ERI 20\d\d|ESF jul-20\d\d|ERI jul-20\d\d)"
# token posicional dentro de <f>: &apos;Hoja&apos;!<col><fila>
# (requiere fila -> excluye rangos &apos;...&apos;!$A:$A de los SUMIF)
REF_RE = re.compile(r"&apos;(" + PERIODO_RE + r")&apos;!(\$?)([A-Z]{1,3})(\$?)(\d+)")


class SS:
    def __init__(self, xml):
        self.sis = re.findall(r'<si>.*?</si>', xml, re.S)

    def text(self, idx):
        si = self.sis[idx]
        m = re.match(r'<si><t[^>]*>(.*?)</t></si>', si, re.S)
        if m:
            return _unescape(m.group(1))
        if re.match(r'<si><t[^>]*/></si>', si):
            return ''
        return None


def _unescape(s):
    return (s.replace('&lt;', '<').replace('&gt;', '>').replace('&quot;', '"')
             .replace('&apos;', "'").replace('&amp;', '&'))


def sheet_files(root):
    wb = open(os.path.join(root, 'xl', 'workbook.xml'), encoding='utf-8').read()
    rels = open(os.path.join(root, 'xl', '_rels', 'workbook.xml.rels'), encoding='utf-8').read()
    rid2t = dict(re.findall(r'<Relationship[^>]*Id="([^"]+)"[^>]*Target="([^"]+)"', rels))
    out = {}
    for name, rid in re.findall(r'<sheet[^>]*name="([^"]+)"[^>]*r:id="([^"]+)"', wb):
        out[name] = os.path.join(root, 'xl', rid2t[rid].replace('/xl/', '').lstrip('/'))
    return out


def codigo_maps(root, ss, periodos):
    """Por hoja de periodo: {fila -> codigo} y conjunto de codigos duplicados."""
    sm = sheet_files(root)
    maps = {}
    dups = {}
    for hoja in periodos:
        xml = open(sm[hoja], encoding='utf-8').read()
        rowmap = {}
        counter = {}
        for m in re.finditer(r'<c r="A(\d+)"[^>]*t="s"[^>]*><v>(\d+)</v></c>', xml):
            r = int(m.group(1))
            cod = ss.text(int(m.group(2)))
            if cod and re.match(r'^\d+(\.\d+)*$', cod):
                rowmap[r] = cod
                counter[cod] = counter.get(cod, 0) + 1
        maps[hoja] = rowmap
        dups[hoja] = {c for c, n in counter.items() if n > 1}
    return maps, dups


def convertir(plantilla_in, plantilla_out):
    tmp = tempfile.mkdtemp()
    with zipfile.ZipFile(plantilla_in) as z:
        z.extractall(tmp)
    ss = SS(open(os.path.join(tmp, 'xl', 'sharedStrings.xml'), encoding='utf-8').read())
    periodos = ["ESF 2023", "ESF 2024", "ESF 2025", "ESF jul-2026",
                "ERI 2023", "ERI 2024", "ERI 2025", "ERI jul-2025", "ERI jul-2026"]
    maps, dups = codigo_maps(tmp, ss, periodos)
    sm = sheet_files(tmp)
    stats = {'convertidas': 0, 'sin_codigo': 0, 'duplicado': 0, 'por_hoja': {}}

    def repl(m):
        hoja, d1, col, d2, row = m.group(1), m.group(2), m.group(3), m.group(4), m.group(5)
        r = int(row)
        cod = maps.get(hoja, {}).get(r)
        if cod is None:
            stats['sin_codigo'] += 1
            return m.group(0)                      # fila sin codigo (total/cuadre): se deja
        if cod in dups.get(hoja, set()):
            stats['duplicado'] += 1
            return m.group(0)                      # codigo duplicado: ambiguo, se deja
        stats['convertidas'] += 1
        return ("INDEX(&apos;%s&apos;!$%s:$%s,MATCH(&quot;%s&quot;,&apos;%s&apos;!$A:$A,0))"
                % (hoja, col, col, cod, hoja))

    for hoja, fn in sm.items():
        if hoja in periodos:
            continue
        xml = open(fn, encoding='utf-8').read()
        before = stats['convertidas']
        # reemplazar solo dentro de <f>...</f>
        xml2 = re.sub(r'<f(?P<attrs>[^>]*)>(.*?)</f>',
                      lambda m: '<f%s>%s</f>' % (m.group('attrs'), REF_RE.sub(repl, m.group(2))),
                      xml, flags=re.S)
        if stats['convertidas'] != before:
            stats['por_hoja'][hoja] = stats['convertidas'] - before
        open(fn, 'w', encoding='utf-8').write(xml2)

    # --- referencias INTERNAS del propio período (bloque de cuadre: =C154) a filas de datos ---
    stats['intra_convertidas'] = 0
    stats['intra_omitidas'] = 0
    # ref de celda intra-hoja, NO parte de un rango (C2:C154) ni cualificada (!C4)
    INTRA_RE = re.compile(r'(?<![:$A-Z0-9_!])(\$?)([A-Z]{1,3})(\$?)(\d+)(?![:(\d])')
    for hoja in periodos:
        fn = sm[hoja]
        xml = open(fn, encoding='utf-8').read()
        rowmap = maps.get(hoja, {})
        dupset = dups.get(hoja, set())

        def conv_cell(cm):
            own_row = int(cm.group('row'))
            formula = cm.group('f')

            def irepl(m):
                col, row = m.group(2), int(m.group(4))
                if row == own_row:
                    return m.group(0)                 # misma fila (p. ej. prorrateo D=C/12*7)
                cod = rowmap.get(row)
                if cod is None or cod in dupset:
                    stats['intra_omitidas'] += 1
                    return m.group(0)
                stats['intra_convertidas'] += 1
                return ('INDEX($%s:$%s,MATCH(&quot;%s&quot;,$A:$A,0))' % (col, col, cod))

            return '%s%s%s' % (cm.group('pre'), INTRA_RE.sub(irepl, formula), cm.group('post'))

        xml2 = re.sub(
            r'(?P<pre><c r="[A-Z]+(?P<row>\d+)"[^>]*><f[^>]*>)(?P<f>.*?)(?P<post></f>)',
            conv_cell, xml, flags=re.S)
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
    st = convertir(sys.argv[1], sys.argv[2])
    print(json.dumps(st, ensure_ascii=False, indent=1))
