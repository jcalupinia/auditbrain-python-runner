# -*- coding: utf-8 -*-
"""
G-ANDAMIAJE - Regenera el andamiaje de la plantilla de las 8 preguntas para el
PLAN DE CUENTAS de un cliente nuevo (Etapa 2 del generador).

Punto de partida: la plantilla codigo-robusta y endurecida (v23 -> M-B -> M-G),
con sus 48 hojas, 33 graficos y formulas por codigo (INDEX/MATCH). Problema que
resuelve: M-A hace value-fill POR POSICION sobre el andamiaje de THB; un cliente
con otro plan de cuentas (otras filas y codigos) queda desalineado. Este modulo
REGENERA las filas de las hojas de datos con el plan del cliente, de modo que las
mismas laminas y graficos (que leen por codigo) re-apunten al plan del cliente.

Que regenera (hojas SIN graficos; openpyxl conserva los graficos de las demas):
  - Hojas de PERIODO (slots `ESF <t>` / `ERI <t>`): header con la etiqueta del
    corte del cliente + una fila por cuenta (A=codigo texto, B=nombre, C=saldo,
    E=bandera hoja/leaf, F=seccion) + bloque de cuadre (SUMIFS) reconstruido.
    Los NOMBRES de hoja NO cambian (son el identificador que usan las formulas por
    codigo); solo cambian los datos y la etiqueta visible.
  - ESF/ERI Detalle y Resumido: una fila por cuenta del cliente, con formulas
    vivas INDEX/MATCH por codigo a las hojas de periodo (Resumido = niveles 1-2).

Mapeo de periodos: por POSICION. La plantilla trae N slots ESF y M slots ERI; el
cliente aporta sus N periodos ESF y M periodos ERI en orden (mismo nro de cortes).

Sin datos de cliente en el codigo (M35). La ingesta de saldos y las etiquetas del
cliente llegan como argumento. Verificacion M20 (LibreOffice) la hace el llamador.
"""
import re
import openpyxl
from openpyxl.utils import get_column_letter

CODE_RE = re.compile(r'^\d+(\.\d+)*$')


# ------------- utilidades de plan de cuentas -------------
def _seccion(cod):
    return str(cod).split('.')[0]


def _marcar_hojas(cuentas):
    """Devuelve dict codigo->es_hoja (no tiene hijos en la lista)."""
    cods = [str(c['codigo']) for c in cuentas]
    hoja = {}
    for cod in cods:
        pref = cod + '.'
        hoja[cod] = not any(o != cod and o.startswith(pref) for o in cods)
    return hoja


def _lookup(hoja, cod, col='C'):
    return '=IFERROR(INDEX(\'%s\'!$%s:$%s,MATCH("%s",\'%s\'!$A:$A,0)),0)' % (hoja, col, col, cod, hoja)


# ------------- hojas de periodo -------------
def _slots(wb, tipo):
    """Slots de periodo de la plantilla, en orden: 'ESF 2023','ESF jul-2026',...
    Son `<tipo> <etiqueta>` donde la etiqueta es un periodo (año o `mmm-aaaa`);
    excluye Detalle, Resumido y auditado."""
    pat = re.compile(r'^%s (?:[A-Za-z]{3}-)?\d{4}$' % tipo)
    return [s for s in wb.sheetnames if pat.match(s)]


def _unmerge(ws):
    for rng in list(ws.merged_cells.ranges):
        ws.unmerge_cells(str(rng))


def _limpiar_filas(ws, desde=2):
    _unmerge(ws)
    maxr = ws.max_row
    for r in range(desde, maxr + 1):
        for c in range(1, ws.max_column + 1):
            ws.cell(r, c).value = None


def _escribir_periodo(ws, etiqueta, cuentas):
    """Reescribe la hoja de periodo: header (C1=etiqueta) + filas + cuadre."""
    hoja = _marcar_hojas(cuentas)
    ws['A1'] = 'Código'; ws['B1'] = 'Cuenta'; ws['C1'] = etiqueta
    ws['E1'] = 'Hoja?'; ws['F1'] = 'Sección'
    _limpiar_filas(ws, 2)
    r = 2
    for c in cuentas:
        cod = str(c['codigo'])
        a = ws.cell(r, 1, cod); a.number_format = '@'
        ws.cell(r, 2, c.get('nombre') or c.get('cuenta') or '')
        val = c.get('valor')
        ws.cell(r, 3, None if val is None else float(val)).number_format = '#,##0.00;(#,##0.00)'
        ws.cell(r, 5, 1 if hoja[cod] else 0)
        f = ws.cell(r, 6, _seccion(cod)); f.number_format = '@'
        r += 1
    ult = r - 1
    # bloque de cuadre (reportado vs recalculado desde las hojas)
    r += 1
    ws.cell(r, 2, 'CUADRE (suma de cuentas hoja por sección)'); r += 1
    ws.cell(r, 2, 'Sección'); ws.cell(r, 3, 'Reportado'); ws.cell(r, 4, 'Recalculado'); ws.cell(r, 5, 'Diferencia')
    for sec, nom in (('1', 'Activo'), ('2', 'Pasivo'), ('3', 'Patrimonio'),
                     ('4', 'Ingresos'), ('5', 'Egresos')):
        if not any(_seccion(c['codigo']) == sec for c in cuentas):
            continue
        r += 1
        ws.cell(r, 2, nom)
        ws.cell(r, 3, '=INDEX($C:$C,MATCH("%s",$A:$A,0))' % sec)
        ws.cell(r, 4, '=SUMIFS(C2:C%d,E2:E%d,1,F2:F%d,"%s")' % (ult, ult, ult, sec))
        ws.cell(r, 5, '=C%d-D%d' % (r, r))


# ------------- estados (Detalle / Resumido) -------------
def _escribir_estado(ws, titulo_cliente, cuentas, slots, etiquetas, resumido=False):
    """Reescribe ESF/ERI Detalle|Resumido: header + fila por cuenta con INDEX/MATCH
    por codigo a cada slot de periodo. Resumido = niveles 1-2."""
    # fila de encabezado de columnas: fila 4 en el nucleo (compat con g_estados)
    hdr = 4
    _limpiar_filas(ws, 1)
    ws['A1'] = titulo_cliente
    ws.cell(hdr, 1, 'Código'); ws.cell(hdr, 2, 'Cuenta')
    for j, et in enumerate(etiquetas):
        ws.cell(hdr, 3 + j, et)
    r = hdr + 1
    for c in cuentas:
        cod = str(c['codigo'])
        niv = c.get('nivel') or len(cod.split('.'))
        if resumido and niv > 2:
            continue
        a = ws.cell(r, 1, cod); a.number_format = '@'
        ws.cell(r, 2, c.get('nombre') or c.get('cuenta') or '')
        for j, slot in enumerate(slots):
            cell = ws.cell(r, 3 + j, _lookup(slot, cod))
            cell.number_format = '#,##0.00;(#,##0.00)'
        r += 1


# ------------- narrativa (la llena el flujo de auditoria externa) -------------
_LAMINAS = ('Lamina_1A', 'Lamina_1B', 'Pregunta_2', 'Pregunta_3', 'Pregunta_4',
            'Pregunta_5', 'Pregunta_6', 'Pregunta_7', 'Pregunta_8', 'Matriz_Riesgos',
            'Variaciones', 'Controles', 'Inicio', '00_Entrega',
            'Gastos por tipo', 'Ingresos por tipo')
# marcas de identidad del cliente-plantilla (THB) que no pueden quedar en otro cliente
_IDENT = ('THB', 'CIDESCOL')


def _vaciar_narrativa(wb):
    """Vacia los recuadros de narrativa (prosa) y borra la identidad del cliente-
    plantilla en las laminas, dejando los cuadros listos para el flujo de auditoria
    externa. No toca formulas, numeros ni etiquetas cortas de estructura."""
    n_prosa = 0
    n_ident = 0
    for s in _LAMINAS:
        if s not in wb.sheetnames:
            continue
        ws = wb[s]
        for row in ws.iter_rows():
            for c in row:
                v = c.value
                if not isinstance(v, str) or v.startswith('='):
                    continue
                es_prosa = len(v) > 120 or v.lstrip().startswith('Lectura')
                tiene_ident = any(t in v for t in _IDENT)
                if es_prosa:
                    c.value = None
                    n_prosa += 1
                elif tiene_ident:
                    c.value = None
                    n_ident += 1
    return {'recuadros_vaciados': n_prosa, 'identidad_borrada': n_ident}


# ------------- API principal -------------
def regenerar(template_in, salida, cliente, esf_periodos, eri_periodos):
    """
    template_in: plantilla codigo-robusta + endurecida (.xlsx).
    esf_periodos / eri_periodos: listas ORDENADAS, una por slot de la plantilla:
        {"etiqueta": "dic-2023", "cuentas": [{"codigo","nombre","valor","nivel"?}, ...]}
    El nro de periodos debe coincidir con el nro de slots de la plantilla.
    """
    wb = openpyxl.load_workbook(template_in)
    esf_slots = _slots(wb, 'ESF')
    eri_slots = _slots(wb, 'ERI')
    if len(esf_periodos) != len(esf_slots) or len(eri_periodos) != len(eri_slots):
        raise ValueError('nro de periodos (%d ESF, %d ERI) != slots de plantilla (%d ESF, %d ERI)'
                         % (len(esf_periodos), len(eri_periodos), len(esf_slots), len(eri_slots)))
    # periodos
    for slot, per in zip(esf_slots, esf_periodos):
        _escribir_periodo(wb[slot], per['etiqueta'], per['cuentas'])
    for slot, per in zip(eri_slots, eri_periodos):
        _escribir_periodo(wb[slot], per['etiqueta'], per['cuentas'])
    # estados: union de cuentas (del periodo mas completo de cada tipo)
    esf_cuentas = max((p['cuentas'] for p in esf_periodos), key=len)
    eri_cuentas = max((p['cuentas'] for p in eri_periodos), key=len)
    esf_et = [p['etiqueta'] for p in esf_periodos]
    eri_et = [p['etiqueta'] for p in eri_periodos]
    if 'ESF Detalle' in wb.sheetnames:
        _escribir_estado(wb['ESF Detalle'], '%s — ESF DETALLE' % cliente, esf_cuentas, esf_slots, esf_et)
    if 'ESF Resumido' in wb.sheetnames:
        _escribir_estado(wb['ESF Resumido'], '%s — ESF RESUMIDO' % cliente, esf_cuentas, esf_slots, esf_et, resumido=True)
    if 'ERI Detalle' in wb.sheetnames:
        _escribir_estado(wb['ERI Detalle'], '%s — ERI DETALLE' % cliente, eri_cuentas, eri_slots, eri_et)
    if 'ERI Resumido' in wb.sheetnames:
        _escribir_estado(wb['ERI Resumido'], '%s — ERI RESUMIDO' % cliente, eri_cuentas, eri_slots, eri_et, resumido=True)
    narr = _vaciar_narrativa(wb)
    wb.save(salida)
    return {'esf_slots': esf_slots, 'eri_slots': eri_slots,
            'esf_cuentas': len(esf_cuentas), 'eri_cuentas': len(eri_cuentas),
            'narrativa': narr}
