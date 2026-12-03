# -*- coding: utf-8 -*-
"""
M-C - Mapeo automático (naturaleza/línea). Clasifica cada cuenta del ERI por PALABRA CLAVE
del nombre, según el Catálogo estándar de naturalezas de la firma (anclado a SRI F-101).
Propuesta editable: el socio aprueba (M23); lo dudoso queda "Sin clasificar" (M37).
Sin datos de cliente (M35): solo reglas de palabras (estándar de la firma).
"""
import re, unicodedata

def norm(s):
    s = unicodedata.normalize('NFKD', str(s or '')).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'\s+', ' ', s).strip()

# Reglas de GASTO operativo, en orden de prioridad (la primera que casa gana).
GASTO = [
    ("Depreciaciones y amortizaciones", ["deprec", "amortizac", "amort", "dep.", "dep ", "dep-"]),
    ("Gastos financieros", ["interes", "comision banc", "comisiones banc", "isd", "salida de divisas",
                             "impuesto salida", "gasto bancario", "gastos bancarios", "diferencia en cambio",
                             "servicios bancarios", "financier"]),
    ("Provisiones", ["jubilac", "desahucio", "deshaucio", "provision", "incobrable", "deterioro", "perdida en",
                      "perdida por"]),
    ("Personal", ["sueldo", "salario", "aporte patronal", "aportes patronal", "seguridad social", "iess",
                  "decimo", "fondo de reserva", "fondos de reserva", "vacacion", "beneficios sociales",
                  "beneficio a emplead", "beneficios a emplead", "otros beneficios", "hora extra",
                  "horas extra", "bonificac", "bono", "comisariato", "refrigerio", "uniforme",
                  "ropa de trabajo", "remuneracion", "nomina", "indemnizac", "capacitac", "alimentacion",
                  "gastos de salud", "salud emplead", "servicios ocasionales", "personal"]),
    ("Honorarios y comisiones", ["honorario", "dieta", "asesoria", "consultoria", "servicios profesionales",
                                  "trabajadores autonomos", "broker", "cobranza", "comisiones broker"]),
    ("Arrendamientos", ["arriendo", "arrendamiento", "alicuota", "canon", "alquiler"]),
    ("Servicios básicos", ["energia", "electric", "agua", "luz ", "telefon", "internet", "celular",
                            "telecomunicac"]),
    ("Seguros", ["seguro", "poliza", "prima de seg", "reaseguro"]),
    ("Mantenimientos", ["mantenimiento", "mant.", "mant ", "reparacion", "repuesto", "adecuacion", "accesorio"]),
    ("Gastos de viaje", ["viatico", "viaje", "hospedaje", "pasaje"]),
    ("Transporte", ["transporte", "flete", "courier", "encomienda", "combustible", "movilidad", "movilizac"]),
    ("Publicidad y patrocinios", ["publicidad", "promocion", "patrocinio", "auspicio", "marketing",
                                   "call center", "pagina web", "propaganda"]),
    ("Plataforma y sistemas", ["plataforma", "sistema", "tecnolog", "software", "licencia", "hosting", "soporte tecnic",
                                "desarrollo", "informatic"]),
    ("Impuestos y contribuciones", ["impuesto", "contribuc", "patente", "municipi", "tasa", "multa",
                                     "iva gasto", "solidario", "superintendencia", "retencion"]),
    ("Gestión comercial", ["atencion a cliente", "atencion persona", "clientes atencion", "representacion",
                            "relaciones publicas", "auspicios a clie", "gastos a emplead"]),
    ("Suministros y materiales", ["util de oficina", "utiles de oficina", "suministro", "papeleria",
                                   "herramienta", "material"]),
    ("Gastos generales / de gestión", ["cafeteria", "suscripcion", "legal", "aseo", "limpieza", "gestion",
                                         "vigilancia", "seguridad", "donacion", "donativ", "cuota",
                                         "gasto general", "correo", "mensajeria", "varios", "otros gastos"]),
]
# Reglas de COSTO (grupo 501 o sufijo "costo")
COSTO = [
    ("Mano de obra directa (MOD)", ["mano de obra directa"]),
    ("Mano de obra indirecta (MOI)", ["mano de obra indirecta"]),
    ("Materia prima / Inventario consumido", ["materia prima", "material directo", "inventario inicial",
                                               "compras netas", "inventario final"]),
    ("Costos indirectos de fabricación (CIF)", ["cif", "costos indirectos", "seguridad industrial",
                                                 "material indirecto", "servicio de tercero"]),
]
# Reglas de INGRESO (categoría)
INGRESO = [
    # en el grupo 4.x: "interes" es ingreso financiero (no gasto)
    ("Ingresos financieros", ["interes", "rendimiento", "dividendo", "financier"]),
    ("Ingresos no operacionales", ["recuperacion", "reembolso", "venta de activo",
                                                    "venta de ppe", "utilidad en venta", "no operacional",
                                                    "diferido", "otras rentas", "descuento a emple",
                                                    "otros descuentos", "indemnizac"]),
    # por defecto: Ingresos de actividades ordinarias (la LÍNEA se toma del ERI 4.1.x del cliente)
]

def clasificar_gasto(codigo, nombre, costo=False, grupo_padre=None):
    n = norm(nombre)
    cod = str(codigo or '')
    # rama de costo SOLO por código del grupo de producción (501 / 5.1), no por la palabra "costo"
    if costo or re.match(r'^(501|5\.1\.)', cod):
        for nat, kws in COSTO:
            if any(k in n for k in kws):
                return nat
        # costo genérico por sección del nombre
        if any(k in n for k in ["deprec", "mantenimiento", "repuesto", "energia", "agua", "transporte",
                                  "seguro", "vigilancia", "material", "sumin"]):
            return "Costos indirectos de fabricación (CIF)"
        if any(k in n for k in ["sueldo", "salario", "aporte", "decimo", "beneficio", "nomina", "mano de obra"]):
            return "Mano de obra directa (MOD)"
        return "Costo de ventas / producción (sin desglose)"
    for nat, kws in GASTO:
        if any(k in n for k in kws):
            return nat
    # desempate por GRUPO PADRE cuando el nombre de la hoja es ambiguo (p. ej.
    # "Comisiones" bajo "Gastos del Personal" -> Personal). No se inventa: usa la
    # ubicacion de la cuenta en el plan, no un código de cliente.
    gp = norm(grupo_padre)
    if gp:
        if "personal" in gp:
            return "Personal"
        if "financ" in gp:
            return "Gastos financieros"
    # "comisiones" sueltas, sin un padre que las ubique -> categoría homónima
    if "comision" in n:
        return "Honorarios y comisiones"
    return "Sin clasificar"

def clasificar_ingreso(codigo, nombre):
    n = norm(nombre)
    for cat, kws in INGRESO:
        if any(k in n for k in kws):
            return cat
    return "Ingresos de actividades ordinarias"

def clasificar_mapeo(cuentas_gasto, cuentas_ingreso=None):
    """cuentas_* = lista de {codigo, cuenta}. Devuelve la naturaleza/categoría propuesta
    por cuenta y el conteo de 'Sin clasificar' (control M-C)."""
    res = {"gastos": [], "ingresos": [], "sin_clasificar": 0}
    for c in cuentas_gasto or []:
        nat = clasificar_gasto(c.get("codigo"), c.get("cuenta"))
        if nat == "Sin clasificar":
            res["sin_clasificar"] += 1
        res["gastos"].append({**c, "naturaleza": nat})
    for c in cuentas_ingreso or []:
        res["ingresos"].append({**c, "categoria": clasificar_ingreso(c.get("codigo"), c.get("cuenta"))})
    return res


if __name__ == '__main__':
    # Autoprueba genérica (sin datos de cliente): ejemplos representativos -> naturaleza esperada
    casos = [
        ("5.2.1.2.1.1", "Sueldos", "Personal"),
        ("5.2.1.2.1.2", "Aporte patronal IESS", "Personal"),
        ("5.2.1.2.3.1.3", "Dep. Edificios", "Depreciaciones y amortizaciones"),
        ("5.2.1.2.3.2.1", "Intereses", "Gastos financieros"),
        ("5.2.1.2.3.3.1", "Jubilación Patronal", "Provisiones"),
        ("5.2.1.2.2.1.1", "Arriendo Edificio", "Arrendamientos"),
        ("5.2.1.2.2.3.2.2", "Energía Eléctrica", "Servicios básicos"),
        ("5.2.1.2.2.2.1", "Honorarios Administrativos", "Honorarios y comisiones"),
        ("5.2.1.2.2.7.1", "Mantenimiento Oficina", "Mantenimientos"),
        ("5.2.1.2.2.4.11", "Publicidad y Promoción", "Publicidad y patrocinios"),
        ("501020101", "Sueldos y salarios COSTO", "Mano de obra directa (MOD)"),
        ("5010408002", "Energía eléctrica (planta)", "Costos indirectos de fabricación (CIF)"),
        ("5.2.1.2.2.4.7", "Movilizaciones", "Transporte"),
    ]
    ok = 0
    for cod, nom, esp in casos:
        got = clasificar_gasto(cod, nom)
        flag = "OK" if got == esp else "XX"
        if got == esp:
            ok += 1
        else:
            print(f"  {flag} {nom:32s} esperado=[{esp}] -> [{got}]")
    print(f"Autoprueba naturalezas: {ok}/{len(casos)}")
    # desempate por grupo padre (nombre ambiguo)
    for cod, nom, gp, esp in [
            ("5.2.1.2.1.8", "Comisiones", "Gastos del Personal", "Personal"),
            ("5.2.1.2.9", "Comisiones", None, "Honorarios y comisiones"),
            ("5.2.x", "Comisiones bancarias", None, "Gastos financieros")]:
        got = clasificar_gasto(cod, nom, grupo_padre=gp)
        print(f"  padre {str(gp):22s} {nom:20s} -> [{got}] {'OK' if got == esp else 'XX esperado=' + esp}")
    for cod, nom, esp in [("4.3.2", "Intereses Financieros", "Ingresos financieros"),
                          ("4.4.1", "Recuperación Seguros", "Ingresos no operacionales"),
                          ("4.1.2.3", "Seguros Generales", "Ingresos de actividades ordinarias")]:
        print(f"  ingreso {nom:28s} -> [{clasificar_ingreso(cod, nom)}]")
