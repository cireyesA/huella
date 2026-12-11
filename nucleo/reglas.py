"""Reglas de las cuatro preguntas, municipio y mes: copiadas sin cambios de las Celdas 3, 4 y 7 de la fase 6."""
import re

import pandas as pd

from .texto import norm, oraciones
from .instrucciones import MUNICIPIOS, NINGUNO

UMBRAL_P1 = 0.4               # pregunta 1: umbral de Naive Bayes como detector del tema
DIAS_SEGUIMIENTO = 10         # pregunta 3: fecha del hecho más de 10 días antes de la publicación → dudosa
VENTANA_MES = 31              # mes: fecha del texto hasta un mes antes de la publicación

# ---------------- Pregunta 1 ----------------
NO_VIOLENTO = [  # titulares de hechos que la guía excluye por no ser violencia armada
    r"desactiv", r"neutraliz", r"destru\w+ .{0,30}(artefacto|explosivo|mina)", r"incauta", r"hallan? .{0,20}(explosivos|material de guerra|armas)",
    r"desminado", r"libre de (sospecha de )?minas", r"desmoviliz", r"\bmarch(a|o|aron)\b", r"naufragio", r"avalancha", r"deslizamiento", r"inundaci", r"incendio forestal", r"accidente de transito", r"se volco",
]
def p1(fila):
    if fila["prob_nb"] < UMBRAL_P1:
        return "no", f"Naive Bayes {fila['prob_nb']:.2f} < {UMBRAL_P1}"
    for r in NO_VIOLENTO:
        if re.search(r, fila["t_titulo"]):
            return "no", f"titular: /{r}/"
    return "sí", ""


# ---------------- Preguntas 2, 3 y 4 ----------------
INEQUIVOCOS = ["almaguer", "cajibio", "caldono", "caloto", "corinto", "el tambo", "guachene", "guapi", "inza",
               "jambalo", "lopez de micay", "patia", "piendamo", "popayan", "puerto tejada", "purace",
               "santander de quilichao", "sotara", "timbio", "timbiqui", "toribio", "totoro"]
AMBIGUOS = ["argelia", "balboa", "bolivar", "buenos aires", "florencia", "la sierra", "la vega", "mercaderes",
            "miranda", "morales", "padilla", "paez", "piamonte", "rosas", "san sebastian", "santa rosa",
            "silvia", "sucre", "suarez", "villa rica"]
# Corregimientos y lugares frecuentes en las noticias, con su municipio
LUGARES_P2 = {"el plateado": "argelia", "timba": "buenos aires", "mondomo": "santander de quilichao",
           "el bordo": "patia", "tacueyo": "toribio", "huisito": "el tambo", "el palo": "caloto", "belalcazar": "paez"}
OTROS_CAUCA = r"valle del cauca|bajo cauca|rio cauca|cauca antioquen\w*|caucasia"

def p2(fila):
    t = re.sub(OTROS_CAUCA, " ", fila["t_todo"])
    cauca = bool(re.search(r"\bcauca(no|na|nos|nas)?\b", t))
    encontrados = [m for m in INEQUIVOCOS if re.search(rf"\b{m}\b", t)]
    encontrados += [mun for l, mun in LUGARES_P2.items() if re.search(rf"\b{l}\b", t)]
    if cauca:
        encontrados += [m for m in AMBIGUOS if re.search(rf"\b{m}\b", t)]
    if cauca or encontrados:
        return "sí", ", ".join(sorted(set(encontrados)))
    return "no", "no menciona el Cauca ni un municipio inequívoco"

SEGUIMIENTO_FUERTE = [
    r"aniversario", r"conmemor", r"captura", r"capturad", r"capturan", r"aprehend", r"judicializ", r"aseguramiento",
    r"a la carcel", r"prision", r"condenad", r"condenan a", r"imputa", r"juicio", r"prueba de supervivencia",
    r"video de .{0,40}secuestrad", r"balance", r"cifras", r"en lo que va",
]
#     Señales débiles → dudoso: pueden ser reacción a un hecho reciente, que sí se etiqueta (regla 1).
SEGUIMIENTO_DEBIL = [r"recompensa", r"sepelio", r"exequias", r"velorio", r"homenaje", r"despiden", r"ayudas",
                     r"estarian detras", r"se entrego", r"investigan"]
# (b) Fecha del hecho: expresiones de fecha en el comienzo del texto comparadas con la fecha de publicación
MESES = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7, "agosto": 8,
         "septiembre": 9, "setiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}
def dias_desde_hecho(texto, fpub):
    """Mayor distancia en días entre la publicación y una fecha explícita del comienzo del texto (None si no hay)."""
    if pd.isna(fpub):
        return None
    dist = []
    for d, m, a in re.findall(r"\b(\d{1,2}) de (" + "|".join(MESES) + r")(?: de (\d{4}))?", texto):
        anio = int(a) if a else fpub.year
        try:
            f = pd.Timestamp(year=anio, month=MESES[m], day=int(d))
        except ValueError:
            continue
        if not a and f > fpub:                       # "15 de diciembre" en una noticia de enero = año anterior
            f = f.replace(year=anio - 1)
        dist.append((fpub - f).days)
    for n, u in re.findall(r"hace (un|una|dos|tres|cuatro|cinco|\d+) (dias?|semanas?|mes(?:es)?|anos?)", texto):
        n = {"un": 1, "una": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5}.get(n, None) or int(n)
        dist.append(n * {"d": 1, "s": 7, "m": 30, "a": 365}[u[0]])
    dist = [x for x in dist if x >= 0]
    return min(dist) if dist else None          # la fecha más cercana a la publicación es la candidata a fecha del hecho

def p3(fila):
    for r in SEGUIMIENTO_FUERTE:
        if re.search(r, fila["t_titulo"]):
            return "no", f"titular de seguimiento: /{r}/"
    for r in SEGUIMIENTO_DEBIL:
        if re.search(r, fila["t_titulo"]):
            return "dudoso", f"titular que puede ser seguimiento o reacción: /{r}/"
    dias = dias_desde_hecho(fila["t_inicio"], fila["fecha_pub"])
    if dias is not None and dias > DIAS_SEGUIMIENTO:
        return "dudoso", f"la fecha más cercana del comienzo es de hace {dias} días"
    return "sí", "" if dias is None else f"hecho de hace {dias} días"

ACTORES = [r"disidencia", r"disidentes?", r"\bfarc\b", r"\beln\b", r"ejercito de liberacion nacional", r"guerrill",
           r"dagoberto ramos", r"jaime martinez", r"carlos patino", r"columna movil", r"estado mayor central", r"\bemc\b",
           r"segunda marquetalia", r"clan del golfo", r"autodefensas gaitanistas", r"\bagc\b", r"paramilitar",
           r"grupos? armados? (ilegal|organizad|residual)", r"\bgao\b", r"\bgao-r\b", r"estructuras? armadas?",
           r"frente \w+ \w+", r"aguilas negras", r"bloque occidental", r"adan izquierdo", r"marquetalia"]
ATRIBUCION = [r"atribu", r"responsabiliz", r"senalad\w* (como|a)", r"autor(es|ia)", r"perpetrad\w* por", r"cometid\w* por",
              r"a manos de", r"por parte de", r"integrantes de", r"miembros de", r"presunt", r"al parecer", r"serian", r"habrian",
              r"reivindic", r"adjudic", r"atacad\w* por", r"asesinad\w* por", r"secuestrad\w* por"]
VERBOS_ACCION = r"(atac|asesin|secuestr|hostig|embosc|lanz|deton|instal|quem|amenaz|reclut|dispar|arremet|incursion|ultim|mat)"
CONTEXTO = [r"delinqu", r"hace\w* presencia", r"presencia de", r"\bopera", r"zona de influencia", r"disput", r"control territorial",
            r"descart", r"no se descarta", r"investig\w* si", r"se desconoc", r"no se ha (establecido|determinado)",
            r"sin que se conozca", r"materia de investigacion", r"aun no", r"ningun grupo"]
ROLES = [r"lider(esa)?(es)? (social|comunal|indigena|campesin|juvenil|afro|ambiental|sindical)", r"lideres? sociales",
         r"defensor\w* de (los )?derechos humanos", r"gobernador\w* indigena", r"autoridad\w* indigena", r"(guardia|guardian)\w* indigena",
         r"kiwe thegna", r"\bmayora\b", r"mayor indigena", r"firmantes? de paz", r"excombatiente", r"exguerriller", r"reincorporad", r"desmovilizad",
         r"concejal", r"alcalde", r"alcaldesa", r"senador", r"representante a la camara", r"dirigente", r"lider politico", r"\bedil", r"personer", r"diputad", r"candidat", r"funcionari", r"sindicalist",
         r"periodista", r"presidente de la junta", r"junta de accion comunal", r"\blgbt", r"\btrans\b"]
EXPLOSIVOS = [r"explosiv", r"artefacto", r"\bdron(es)?\b", r"cilindro", r"granada", r"tatuco", r"carro bomba", r"moto ?bomba",
              r"\bbomba\b", r"minas? antipersonal", r"petardo", r"\baei\b", r"morteros?"]
FUERA_DE_SERVICIO = r"de civil|de permiso|vacaciones|de descanso|licencia|retirado"
EXCLUSION = [r"hurto", r"\brob(o|ar|arle|aron)\b", r"atraco", r"\brina\b", r"intolerancia", r"pasional", r"violencia intrafamiliar",
             r"ajuste de cuentas", r"delincuencia comun", r"venganza personal", r"por una deuda", r"accidental", r"accidente"]

def buscar(lista, texto):
    for r in lista:
        if re.search(r, texto):
            return r
    return None

# Hechos que por su naturaleza solo cometen actores armados (atribución implícita por el tipo de hecho)
PROPIOS_CONFLICTO = [r"reclutamiento", r"reclutad", r"hostigamiento", r"\bcombates?\b", r"emboscada", r"confinamiento",
                     r"desplazamiento masivo", r"toma guerrillera", r"enfrentamientos? entre (el ejercito|la fuerza publica|tropas|disidencias|el eln|grupos armados)"]
VICTIMA = r"(asesin|secuestr|amenaz|atac|herid|muert|mataron|ultimad|desaparec|victima|atentado contra|plagi|retenid)"

def condicion_a(fila):
    """(a) Atribución a un actor armado. Cuenta como clara si en una misma oración, sin frases de contexto o negación,
    una expresión de atribución precede al actor (hasta 60 caracteres) o el actor es sujeto de una acción violenta (hasta 40)."""
    hay_actor = False
    for o in oraciones(fila["t_todo"]):
        actor = buscar(ACTORES, o)
        if not actor:
            continue
        hay_actor = True
        if buscar(CONTEXTO, o):
            continue
        atrib = any(re.search(r + r"[^.]{0,60}?" + actor, o) for r in ATRIBUCION)
        accion = re.search(actor + r"\w*[^.]{0,40}?\b" + VERBOS_ACCION, o)
        if atrib or accion:
            return "sí", o[:160]
    if buscar(PROPIOS_CONFLICTO, fila["t_titulo"] + " " + fila["t_inicio"]):
        return "sí", "hecho propio del conflicto"
    return ("dudoso", "actor mencionado sin atribución clara") if hay_actor else ("no", "")

def rol_victima(fila):
    """(b) Rol de la víctima: el rol y un verbo de victimización en la misma oración del comienzo."""
    for o in oraciones(fila["t_titulo"] + ". " + fila["t_inicio"]):
        r = buscar(ROLES, o)
        if r and re.search(VICTIMA, o):
            return r
    return None

FP_VICTIMA = [r"(ataque|atentado|hostigamiento|emboscada|disparos|explosivo\w*|dron\w*) (contra|a) (la |el |los |las |una |un )?(estacion|subestacion|policia|soldados?|militares|patrulla|base|tropas?|uniformados|batallon|ejercito)",
              r"(policias?|soldados?|militares|uniformados|patrulleros?|subintendentes?|infantes?) (fueron |resultaron |quedaron )?(herid|asesinad|muert|atacad|secuestrad)",
              r"(muere|murio|murieron|asesinan a|matan a|hieren a) (un |una |dos |tres |\d+ )?(policias?|soldados?|militares|uniformados|patrulleros?)",
              r"hostigamiento", r"emboscada"]
PROTESTA = r"esmad|manifestantes|protesta|\bminga\b|disturbio|confundi"

def p4(fila):
    inicio = fila["t_titulo"] + " " + fila["t_inicio"]
    a, a_ev = condicion_a(fila)
    b = rol_victima(fila)
    c = buscar(EXPLOSIVOS, inicio)
    d = bool(buscar(FP_VICTIMA, inicio)) and not re.search(FUERA_DE_SERVICIO + "|" + PROTESTA, inicio)
    excl = buscar(EXCLUSION, inicio)
    detalle = f"a={a}; b={b}; c={c}; d={d}; exclusión={excl}"
    if excl and not d:                                   # la exclusión gana sobre (a), (b) y (c), no sobre (d)
        return "no", detalle
    if a == "sí" or b or c or d:
        return "sí", detalle
    if a == "dudoso":
        return "dudoso", detalle
    return "no", detalle


# ---------------- Municipio y mes ----------------
FORMA = {norm(m).replace("piendamo - tunia", "piendamo"): m for m in MUNICIPIOS}
LUGARES_MUN = {"el plateado": "argelia", "timba": "buenos aires", "mondomo": "santander de quilichao", "quilichao": "santander de quilichao",
           "el bordo": "patia", "tacueyo": "toribio", "huisito": "el tambo", "el palo": "caloto", "belalcazar": "paez", "tunia": "piendamo"}
CON_CONTEXTO = {"morales", "padilla", "suarez", "bolivar", "miranda", "silvia", "rosas", "sucre", "florencia", "balboa",
                "la vega", "santa rosa", "buenos aires", "la sierra"}
PREVIO = r"(?:en|de|del municipio de|municipio de|zona rural de|casco urbano de|vereda [\w ]{1,25} de|corregimiento [\w ]{1,25} de|hacia|entre)\s+"
OTROS_CAUCA = r"valle del cauca|bajo cauca|rio cauca|cauca antioquen\w*|caucasia"

def municipios_en(t):
    """Municipios que menciona el texto, en el orden en que aparecen."""
    t = re.sub(OTROS_CAUCA, " ", t)
    hallados = []
    for clave in FORMA:
        patron = rf"{PREVIO}(?:el |la )?({re.escape(clave)})\b" if clave in CON_CONTEXTO else rf"\b({re.escape(clave)})\b"
        hallados += [(m.start(1), clave) for m in re.finditer(patron, t)]
    for lugar, clave in LUGARES_MUN.items():
        hallados += [(m.start(), clave) for m in re.finditer(rf"\b{lugar}\b", t)]
    orden = []
    for _, clave in sorted(hallados):
        if clave not in orden:
            orden.append(clave)
    return orden

def municipio_regla(fila):
    """Devuelve (municipio, fuente, segura). La regla es segura si sale del titular o si el comienzo nombra un solo municipio."""
    en_titular = municipios_en(fila["t_titulo"])
    if en_titular:
        return FORMA[en_titular[0]], "titular", True
    en_inicio = municipios_en(fila["t_inicio"])
    if len(en_inicio) == 1:
        return FORMA[en_inicio[0]], "comienzo (uno solo)", True
    if len(en_inicio) > 1:
        return FORMA[en_inicio[0]], f"comienzo ({len(en_inicio)} municipios)", False
    en_texto = municipios_en(fila["t_todo"])
    if en_texto:
        return FORMA[en_texto[0]], "resto del texto", False
    return NINGUNO, "ninguno", False

MESES = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7, "agosto": 8,
         "septiembre": 9, "setiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}

def fechas_del_texto(t, fpub):
    """Fechas que menciona el texto, entre la publicación y VENTANA_MES días antes."""
    out = []
    for d, m, a in re.findall(r"\b(\d{1,2}) de (" + "|".join(MESES) + r")(?: de(?:l)? (\d{4}))?", t):
        anio = int(a) if a else fpub.year
        try:
            f = pd.Timestamp(year=anio, month=MESES[m], day=int(d))
        except ValueError:
            continue
        if not a and f > fpub:                    # "28 de diciembre" en una noticia de enero = año anterior
            f = f.replace(year=anio - 1)
        out.append(f)
    for _, n in re.findall(r"\b(lunes|martes|miercoles|jueves|viernes|sabado|domingo) (\d{1,2})\b", t):
        for atras in range(VENTANA_MES + 1):      # "el pasado jueves 27": el día 27 más reciente antes de la publicación
            f = fpub - pd.Timedelta(days=atras)
            if f.day == int(n):
                out.append(f); break
    if re.search(r"\bayer\b", t):
        out.append(fpub - pd.Timedelta(days=1))
    return [f for f in out if 0 <= (fpub - f).days <= VENTANA_MES]

def mes_del_hecho(fila):
    if pd.isna(fila["fecha_pub"]):
        return None, "sin fecha de publicación"
    fs = fechas_del_texto(fila["t_inicio"], fila["fecha_pub"])
    if not fs:
        return fila["mes_pub"], "mes de publicación"
    return max(fs).strftime("%Y-%m"), "fecha del texto"

