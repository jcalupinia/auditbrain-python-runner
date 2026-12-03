# -*- coding: utf-8 -*-
"""
M-A - Ingesta (lectura de insumos): cargador generico de la plantilla de las 8 preguntas.
Escribe el input normalizado en las hojas de carga por edicion XML directa (preserva
graficos, formulas e hipervinculos). SIN datos de cliente en el codigo (M35).
Reglas: M63 (traslado integro), M66 (detalle por cuenta), M22 (vacio != cero),
M65 (prorrateo), M70 (bitacora), M64 (controles). Verificacion M20.

Modo de escritura de hojas de periodo: VALUE-FILL por codigo (no mueve filas).
Para cada fila del andamiaje con codigo en A, escribe C (valor) y E (bandera hoja).
La generacion del andamiaje para un plan de cuentas nuevo corresponde a M-F.
"""
import re, os, zipfile, shutil, json, tempfile
from xml.sax.saxutils import escape

CODE_RE = re.compile(r'^\d+(\.\d+)*$')

# ---------------- shared strings ----------------
class SS:
    def __init__(self, xml):
        self.header = xml[:xml.index('>', xml.index('<sst')) + 1]
        self.sis = re.findall(r'<si>.*?</si>', xml, re.S)
        self.idx = {}
        for i, si in enumerate(self.sis):
            t = self._text(si)
            if t is not None and t not in self.idx:
                self.idx[t] = i

    @staticmethod
    def _text(si):
        m = re.match(r'<si><t[^>]*>(.*?)</t></si>', si, re.S)
        if m:
            return _unescape(m.group(1))
        if re.match(r'<si><t[^>]*/></si>', si):
            return ''
        return None

    def sid(self, text):
        text = '' if text is None else str(text)
        if text in self.idx:
            return self.idx[text]
        i = len(self.sis)
        self.sis.append('<si><t xml:space="preserve">%s</t></si>' % escape(text))
        self.idx[text] = i
        return i

    def dump(self):
        body = ''.join(self.sis)
        hdr = re.sub(r'count="\d+"', 'count="%d"' % len(self.sis), self.header)
        hdr = re.sub(r'uniqueCount="\d+"', 'uniqueCount="%d"' % len(self.sis), hdr)
        return hdr + body + '</sst>'


def _unescape(s):
    return (s.replace('&lt;', '<').replace('&gt;', '>').replace('&quot;', '"')
             .replace('&apos;', "'").replace('&amp;', '&'))


def _num(v):
    f = float(v)
    return str(int(f)) if f.is_integer() else repr(f)


# ---------------- nombre de hoja -> archivo ----------------
def sheet_files(root):
    wb = open(os.path.join(root, 'xl', 'workbook.xml'), encoding='utf-8').read()
    rels = open(os.path.join(root, 'xl', '_rels', 'workbook.xml.rels'), encoding='utf-8').read()
    rid2t = dict(re.findall(r'<Relationship[^>]*Id="([^"]+)"[^>]*Target="([^"]+)"', rels))
    out = {}
    for name, rid in re.findall(r'<sheet[^>]*name="([^"]+)"[^>]*r:id="([^"]+)"', wb):
        tgt = rid2t[rid]
        out[name] = os.path.join(root, 'xl', tgt.replace('/xl/', '').lstrip('/'))
    return out


# ---------------- parseo ----------------
def split_sheet(xml):
    i = xml.index('<sheetData')
    j = xml.index('</sheetData>') + len('</sheetData>')
    return xml[:i], xml[i:j], xml[j:]


def rows_of(sd):
    rows = {}
    for m in re.finditer(r'<row\b[^>]*\br="(\d+)"[^>]*>(?:(?!</row>).)*</row>|<row\b[^>]*\br="(\d+)"[^>]*/>', sd, re.S):
        r = int(m.group(1) or m.group(2))
        rows[r] = m.group(0)
    return rows


def set_sheetdata(sd, body):
    return re.sub(r'(<sheetData[^>]*>).*(</sheetData>)',
                  lambda m: m.group(1) + body + m.group(2), sd, flags=re.S)


def build_cell(col, r, s, kind, val):
    sattr = (' s="%s"' % s) if s else ''
    ref = '%s%d' % (col, r)
    if kind == 's':
        return '<c r="%s"%s t="s"><v>%d</v></c>' % (ref, sattr, val)
    if kind == 'n':
        if val is None:
            return '<c r="%s"%s t="n"/>' % (ref, sattr)
        return '<c r="%s"%s t="n"><v>%s</v></c>' % (ref, sattr, _num(val))
    if kind == 'f':
        return '<c r="%s"%s t="n"><f aca="false">%s</f></c>' % (ref, sattr, escape(val))


def _style_of(rowxml, col, r):
    m = re.search(r'<c r="%s%d"(?:\s+s="(\d+)")?' % (col, r), rowxml)
    return m.group(1) if (m and m.group(1)) else None


def _is_formula(rowxml, col, r):
    # maneja celda auto-cerrada (<c .../>) y celda con contenido (<c ...>...</c>)
    m = re.search(r'<c r="%s%d"[^>]*?(/>|>(.*?)</c>)' % (col, r), rowxml, re.S)
    if not m:
        return False
    return bool(m.group(2) and '<f' in m.group(2))


def _put_cell(rowxml, col, r, newc):
    ref = '%s%d' % (col, r)
    if re.search(r'<c r="%s"[^>]*/>' % ref, rowxml):
        return re.sub(r'<c r="%s"[^>]*/>' % ref, newc, rowxml)
    if re.search(r'<c r="%s"[^>]*>.*?</c>' % ref, rowxml):
        return re.sub(r'<c r="%s"[^>]*>.*?</c>' % ref, newc, rowxml, flags=re.S)
    return rowxml.replace('</row>', newc + '</row>')


# ---------------- hoja de periodo (value-fill por codigo) ----------------
def _code_of(rowxml, ss):
    m = re.search(r'<c r="A\d+"[^>]*t="s"[^>]*><v>(\d+)</v></c>', rowxml)
    if not m:
        return None
    return SS._text(ss.sis[int(m.group(1))])


def fill_periodo(xml, periodo, ss, log):
    pre, sd, post = split_sheet(xml)
    rows = rows_of(sd)
    # region de datos = filas >=2 en orden, hasta la PRIMERA con formula en C
    # (el bloque de cuadre arranca con SUM/SUMIFS en C). M-A escribe SOLO el valor (C);
    # la bandera E (movimiento vs grupo) es andamiaje estructural (la fija M-F por cliente).
    data_rows = []
    for r in sorted(rows):
        if r < 2:
            continue
        if _is_formula(rows[r], 'C', r):
            break
        data_rows.append(r)
    cuentas = periodo['cuentas']
    if len(data_rows) != len(cuentas):
        # desajuste de conteo: M-A no reconstruye andamiaje (eso es M-F); se reporta
        pass
    escritas = 0
    desalineadas = 0
    cod_chk = []
    n = min(len(data_rows), len(cuentas))
    for i in range(n):
        r = data_rows[i]
        rowxml = rows[r]
        cod_tpl = _code_of(rowxml, ss) or ''
        cod_in = cuentas[i].get('codigo', '') or ''
        if cod_tpl and cod_in and cod_tpl != cod_in:
            desalineadas += 1
            if len(cod_chk) < 5:
                cod_chk.append((r, cod_tpl, cod_in))
        newC = build_cell('C', r, _style_of(rowxml, 'C', r), 'n', cuentas[i].get('valor'))
        rows[r] = _put_cell(rowxml, 'C', r, newC)
        escritas += 1
    body = ''.join(rows[r] for r in sorted(rows))
    log.append({'hoja': periodo['hoja'], 'tipo': periodo['tipo'],
                'filas_datos_andamiaje': len(data_rows), 'cuentas_en_input': len(cuentas),
                'coincide_conteo': len(data_rows) == len(cuentas),
                'celdas_valor_escritas': escritas,
                'filas_desalineadas_codigo': desalineadas, 'ejemplos_desalineadas': cod_chk,
                'prorrateo': bool(periodo.get('prorrateo'))})
    return pre + set_sheetdata(sd, body) + post


# ---------------- tabla fija (concepto x periodo) ----------------
def _text_b(rowxml, ss):
    m = re.search(r'<c r="B\d+"[^>]*t="s"[^>]*><v>(\d+)</v></c>', rowxml)
    if m:
        return SS._text(ss.sis[int(m.group(1))])
    return None


def fill_tabla(xml, tabla, ss, log):
    pre, sd, post = split_sheet(xml)
    rows = rows_of(sd)
    per_cols = {}
    for r in sorted(rows):
        for m in re.finditer(r'<c r="([A-Z]+)%d"[^>]*t="s"[^>]*><v>(\d+)</v></c>' % r, rows[r]):
            txt = SS._text(ss.sis[int(m.group(2))])
            if txt and txt.strip() in tabla['periodos']:
                per_cols.setdefault(txt.strip(), m.group(1))
        if len(per_cols) >= len(tabla['periodos']):
            break
    label_row = {}
    for r in sorted(rows):
        t = _text_b(rows[r], ss)
        if t is not None and t.strip() and t.strip() not in label_row:
            label_row[t.strip()] = r
    written = 0
    missing = []
    for concepto, valores in tabla['filas'].items():
        r = label_row.get(concepto.strip())
        if r is None:
            missing.append(concepto)
            continue
        rowxml = rows[r]
        for per, val in zip(tabla['periodos'], valores):
            if per not in per_cols or val is None:
                continue
            col = per_cols[per]
            if _is_formula(rowxml, col, r):   # no sobrescribir totales/cuadres/cruces
                continue
            newc = build_cell(col, r, _style_of(rowxml, col, r), 'n', val)
            rowxml = _put_cell(rowxml, col, r, newc)
            written += 1
        rows[r] = rowxml
    body = ''.join(rows[r] for r in sorted(rows))
    log.append({'tabla': tabla['hoja'], 'celdas_escritas': written,
                'periodos_mapeados': per_cols, 'conceptos_no_encontrados': missing})
    return pre + set_sheetdata(sd, body) + post


# ---------------- orquestador ----------------
def cargar(plantilla, out, data):
    tmp = tempfile.mkdtemp()
    with zipfile.ZipFile(plantilla) as z:
        z.extractall(tmp)
    ss = SS(open(os.path.join(tmp, 'xl', 'sharedStrings.xml'), encoding='utf-8').read())
    sm = sheet_files(tmp)
    log = []
    for p in data.get('periodos', []):
        fn = sm[p['hoja']]
        xml = open(fn, encoding='utf-8').read()
        open(fn, 'w', encoding='utf-8').write(fill_periodo(xml, p, ss, log))
    for t in data.get('tablas', []):
        fn = sm[t['hoja']]
        xml = open(fn, encoding='utf-8').read()
        open(fn, 'w', encoding='utf-8').write(fill_tabla(xml, t, ss, log))
    open(os.path.join(tmp, 'xl', 'sharedStrings.xml'), 'w', encoding='utf-8').write(ss.dump())
    if os.path.exists(out):
        os.remove(out)
    zf = zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED)
    for base, _, files in os.walk(tmp):
        for f in files:
            full = os.path.join(base, f)
            zf.write(full, os.path.relpath(full, tmp))
    zf.close()
    shutil.rmtree(tmp)
    return log


if __name__ == '__main__':
    import sys
    data = json.load(open(sys.argv[1]))
    log = cargar(sys.argv[2], sys.argv[3], data)
    json.dump(log, open('ma_bitacora.json', 'w'), ensure_ascii=False, indent=1)
    for e in log:
        print(e)
