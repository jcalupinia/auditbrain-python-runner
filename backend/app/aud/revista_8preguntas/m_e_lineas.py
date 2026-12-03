# -*- coding: utf-8 -*-
"""
M-E - Estado de resultados por linea de negocio / naturaleza (generico). Arma las
hojas 'Mapeo Ingresos' y 'Mapeo Gastos' de la plantilla: una fila por cuenta HOJA
del ERI del cliente, con codigo, cuenta, Linea/Naturaleza (propuesta por M-C,
editable, M23) y los valores por FORMULA a 'ERI Detalle'!<fila> (trazable). Esas
dos hojas alimentan los dashboards 'Ingresos por tipo' / 'Gastos por tipo' (100%
formulas). Edicion XML directa (preserva graficos y formulas). Sin datos de
cliente en el codigo (M35): solo reglas de seleccion y clasificacion estandar.

Reglas de seleccion (verificadas contra THB: 17 ingresos + 92 gastos):
- Ingresos: TODAS las cuentas hoja del grupo 4 (sin hijos en ERI Detalle).
- Gastos: cuentas hoja del grupo 5, EXCEPTO las de participacion de trabajadores
  e impuesto a la renta/diferido (bajo la linea, no son gasto por naturaleza) y el
  andamiaje de costos vacio (subtotales SUMIF del grupo 5.1 sin detalle real).
"""
import re, os, zipfile, shutil, tempfile
try:                                         # dentro del paquete
    from . import m_a_ingesta as MA, m_c_mapeo as MC
except ImportError:                          # ejecucion plana (script suelto)
    import m_a_ingesta as MA
    import m_c_mapeo as MC

CODE = re.compile(r'^\d+(\.\d+)*$')
ANIO = re.compile(r'20\d\d')


def _col_letter(n):
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def _col_num(s):
    n = 0
    for ch in s:
        n = n * 26 + (ord(ch) - 64)
    return n


def _read_sheet(root, fn):
    xml = open(fn, encoding='utf-8').read()
    pre, sd, post = MA.split_sheet(xml)
    return xml, pre, sd, post, MA.rows_of(sd)


def _header_cols(rows, ss, want_code_label="Código"):
    """Encuentra la fila de encabezado (la que tiene 'Código' en col B) y devuelve
    (fila_hdr, {texto_col -> letra}) de sus celdas de texto."""
    for r in sorted(rows):
        txt_b = None
        m = re.search(r'<c r="B%d"[^>]*t="s"[^>]*><v>(\d+)</v></c>' % r, rows[r])
        if m:
            txt_b = MA.SS._text(ss.sis[int(m.group(1))])
        if txt_b and txt_b.strip() == want_code_label:
            cols = {}
            for cm in re.finditer(r'<c r="([A-Z]+)%d"[^>]*t="s"[^>]*><v>(\d+)</v></c>' % r, rows[r]):
                t = MA.SS._text(ss.sis[int(cm.group(2))])
                if t is not None:
                    cols[t.strip()] = cm.group(1)
            return r, cols
    return None, {}


def _periodo_cols(colmap):
    """Columnas de periodo (encabezado con un anio), en orden de columna."""
    out = [(col, lab) for lab, col in colmap.items() if ANIO.search(lab)]
    out.sort(key=lambda x: _col_num(x[0]))
    return [c for c, _ in out]


def _cod_row_map(rows, ss):
    """{codigo -> fila} leyendo la col B de una hoja (ERI Detalle)."""
    m = {}
    for r in sorted(rows):
        cm = re.search(r'<c r="B%d"[^>]*t="s"[^>]*><v>(\d+)</v></c>' % r, rows[r])
        if cm:
            t = MA.SS._text(ss.sis[int(cm.group(1))])
            if t and CODE.match(t.strip()):
                m[t.strip()] = r
    return m


def _hoja(cod, todos):
    return not any(o != cod and o.startswith(cod + '.') for o in todos)


def _padre(cod, nombre):
    """Nombre del grupo padre mas cercano (ancestro con nombre) para desempatar la
    clasificacion de una cuenta ambigua. '' si no hay."""
    partes = cod.split('.')
    for i in range(len(partes) - 1, 0, -1):
        anc = '.'.join(partes[:i])
        if nombre.get(anc):
            return nombre[anc]
    return ''


def _es_sumif(rows, r):
    return 'SUMIF' in (rows.get(r, '') or '').upper()


def seleccionar(cod2row, rows_eridet, grupo):
    """Lista de codigos hoja del grupo, en orden de fila de ERI Detalle, aplicando
    las exclusiones. 'nombres' se resuelve aparte."""
    cods = list(cod2row)
    pref = grupo + '.'
    cand = [c for c in cods if (c == grupo or c.startswith(pref)) and _hoja(c, cods)]
    sel = []
    for c in sorted(cand, key=lambda x: cod2row[x]):
        if grupo == '5':
            if c.startswith('5.3') or c.startswith('5.4'):
                continue                                   # participacion/impuestos
            if (c == '5.1' or c.startswith('5.1')) and _es_sumif(rows_eridet, cod2row[c]):
                continue                                   # andamiaje de costos vacio
        sel.append(c)
    return sel


def _write_row(rows, ss, r, colmap, periodo_pairs, codigo, cuenta, etiqueta, det_row):
    """Escribe B=codigo, C=cuenta, D=etiqueta, y las columnas de periodo = formula
    a 'ERI Detalle'!<col_det><det_row>."""
    def put(col, kind, val):
        st = MA._style_of(rows[r], col, r)
        rows[r] = MA._put_cell(rows[r], col, r, MA.build_cell(col, r, st, kind, val))
    put(colmap.get('Código', 'B'), 's', ss.sid(codigo))
    put(colmap.get('Cuenta', 'C'), 's', ss.sid(cuenta))
    dcol = colmap.get('Línea') or colmap.get('Naturaleza') or 'D'
    put(dcol, 's', ss.sid(etiqueta))
    for map_col, det_col in periodo_pairs:
        put(map_col, 'f', "'ERI Detalle'!%s%d" % (det_col, det_row))


def _clear_row(rows, ss, r, cols):
    for col in cols:
        if re.search(r'<c r="%s%d"' % (col, r), rows[r]):
            st = MA._style_of(rows[r], col, r)
            sattr = (' s="%s"' % st) if st else ''
            rows[r] = MA._put_cell(rows[r], col, r, '<c r="%s%d"%s/>' % (col, r, sattr))


def construir(plantilla_in, plantilla_out, cuentas_eri):
    tmp = tempfile.mkdtemp()
    with zipfile.ZipFile(plantilla_in) as z:
        z.extractall(tmp)
    ss = MA.SS(open(os.path.join(tmp, 'xl', 'sharedStrings.xml'), encoding='utf-8').read())
    sm = MA.sheet_files(tmp)

    # nombre por codigo (union de las hojas ERI de periodo del input)
    nombre = {}
    for c in cuentas_eri:
        cod = (c.get('codigo') or '').strip()
        if cod and cod not in nombre and (c.get('cuenta') or '').strip():
            nombre[cod] = c['cuenta'].strip()

    # ERI Detalle: cod->row y columnas de periodo
    _, _, _, _, rows_det = _read_sheet(tmp, sm['ERI Detalle'])
    cod2row = _cod_row_map(rows_det, ss)
    _, det_cols = _header_cols(rows_det, ss)
    det_per = _periodo_cols(det_cols)

    stats = {}
    for hoja, grupo, clasif in [
            ('Mapeo Ingresos', '4', lambda cod, nom, pad: MC.clasificar_ingreso(cod, nom)),
            ('Mapeo Gastos', '5', lambda cod, nom, pad: MC.clasificar_gasto(cod, nom, grupo_padre=pad))]:
        fn = sm[hoja]
        xml, pre, sd, post, rows = _read_sheet(tmp, fn)
        hdr_row, colmap = _header_cols(rows, ss)
        map_per = _periodo_cols(colmap)
        pairs = list(zip(map_per, det_per))      # i-esimo periodo del Mapeo <-> de ERI Detalle
        sel = seleccionar(cod2row, rows_det, grupo)
        start = hdr_row + 1
        data_cols = [colmap.get('Código', 'B'), colmap.get('Cuenta', 'C'),
                     colmap.get('Línea') or colmap.get('Naturaleza') or 'D'] + map_per
        escritas = 0
        for i, cod in enumerate(sel):
            r = start + i
            if r not in rows:                    # fila nueva (plan de cuentas mas grande): la crea M-F
                rows[r] = '<row r="%d">%s</row>' % (
                    r, ''.join('<c r="%s%d"/>' % (col, r) for col in data_cols))
            nom = nombre.get(cod) or cod
            padre = _padre(cod, nombre)
            _write_row(rows, ss, r, colmap, pairs, cod, nom, clasif(cod, nom, padre), cod2row[cod])
            escritas += 1
        # limpiar filas sobrantes del andamiaje (cliente con menos cuentas)
        limpiadas = 0
        r = start + len(sel)
        while r in rows and re.search(r'<c r="B%d"[^>]*t="s"' % r, rows[r]):
            _clear_row(rows, ss, r, data_cols)
            limpiadas += 1
            r += 1
        body = ''.join(rows[k] for k in sorted(rows))
        open(fn, 'w', encoding='utf-8').write(pre + MA.set_sheetdata(sd, body) + post)
        stats[hoja] = {'cuentas': len(sel), 'escritas': escritas, 'filas_limpiadas': limpiadas}

    open(os.path.join(tmp, 'xl', 'sharedStrings.xml'), 'w', encoding='utf-8').write(ss.dump())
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
    # columnas letra<->numero
    chk("col A", _col_letter(1), "A")
    chk("col AA", _col_letter(27), "AA")
    chk("num AA", _col_num("AA"), 27)
    # plan de cuentas ficticio: fila por codigo + marca SUMIF en 5.1.1
    cod2row = {"4": 1, "4.1": 2, "4.1.1": 3, "4.1.2": 4, "4.2": 5,
               "5": 6, "5.1": 7, "5.1.1": 8, "5.2": 9, "5.2.1": 10,
               "5.3": 11, "5.3.1": 12, "5.4": 13}
    rows_det = {r: ("=SUMIF(x)" if r in (8,) else "='ERI 2023'!C1")
                for r in cod2row.values()}
    # ingresos: todas las hojas del grupo 4
    chk("sel grupo 4", seleccionar(cod2row, rows_det, "4"), ["4.1.1", "4.1.2", "4.2"])
    # gastos: hojas del 5 menos 5.3/5.4 (participacion/impuestos) y 5.1.1 SUMIF (costo vacio)
    chk("sel grupo 5", seleccionar(cod2row, rows_det, "5"), ["5.2.1"])
    # hoja/no-hoja
    chk("4.1 no es hoja", _hoja("4.1", list(cod2row)), False)
    chk("4.2 es hoja", _hoja("4.2", list(cod2row)), True)
    print("M-E autoprueba: %d/%d" % (ok, tot))
    return ok == tot


if __name__ == '__main__':
    import sys, json
    if len(sys.argv) > 3:          # modo real: input.json plantilla_in plantilla_out
        data = json.load(open(sys.argv[1]))
        cuentas = []
        for p in data.get('periodos', []):
            if p['hoja'].startswith('ERI'):
                cuentas += p['cuentas']
        print(json.dumps(construir(sys.argv[2], sys.argv[3], cuentas),
                         ensure_ascii=False, indent=1))
    else:
        sys.exit(0 if _autoprueba() else 1)
