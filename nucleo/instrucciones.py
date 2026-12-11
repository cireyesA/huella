"""Instrucciones del LLM de la fase 4 (relevancia v4, modalidad m1, municipio u1), sin cambios."""
# ---------- Relevancia: preguntas 3 y 4 (instrucciones v4) ----------
SISTEMA = ("Eres un asistente que extrae información de noticias en español. Respondes únicamente lo que dice la noticia, "
           "sin usar conocimiento externo, y siempre en formato JSON.")
# Instrucciones v4: la pregunta 4 aplica la regla 6 completa (antes solo preguntaba por la atribución, condición a).
# Instrucciones v3: opciones escritas aparte (la v1 las mostraba como "sí | no | no se indica" y el modelo las copiaba)
# y ejemplos resueltos según la guía, inventados y balanceados (en la v2 la pregunta 4 tenía tres "no" y un "sí").
PREGUNTAS = {
 "p3": ("¿La noticia informa principalmente sobre un hecho violento ocurrido en los días previos a su publicación (hecho nuevo), "
        "o sobre algo posterior a un hecho ocurrido antes, como una captura, una entrega, una condena, un juicio, un aniversario, "
        "un sepelio, un homenaje, la investigación de un hecho ya ocurrido, un video o prueba de supervivencia de personas secuestradas, "
        "un balance o un análisis (seguimiento)? Si el titular es una reacción (rechazo, visita, recompensa) a un hecho ocurrido en los "
        "días previos y la noticia describe ese hecho, responde nuevo.",
        ["nuevo", "seguimiento", "no se indica"],
        [("Capturan en Popayán a alias El Mono, señalado del ataque a la estación de policía de marzo.", "seguimiento"),
         ("Familias recuerdan a las víctimas un año después del atentado en la vía Panamericana.", "seguimiento"),
         ("Gobernación ofrece recompensa tras el asesinato de un líder indígena ayer en Toribío, atacado en su vivienda.", "nuevo"),
         ("Hostigamiento contra la estación de policía de Suárez dejó dos uniformados heridos en la madrugada de este lunes.", "nuevo")]),
 "p4": ("Aplica esta regla para decidir si el hecho principal de la noticia tiene vínculo con el conflicto armado. Responde sí si se cumple "
        "al menos una condición: (a) alguna fuente (autoridades, comunidad, organizaciones o el propio grupo) atribuye el hecho a un actor "
        "armado (guerrilla, disidencias de las FARC, ELN, paramilitares, grupo armado ilegal o agentes del Estado), aunque sea con al parecer "
        "o presuntos; (b) la víctima es líder social, comunal o indígena, autoridad o guardia indígena, defensor de derechos humanos, firmante "
        "de paz, funcionario, dirigente o cargo político (concejal, alcalde, senador), integrante de una organización social, campesina, étnica "
        "o sindical, o tiene una identidad que los actores armados castigan; (c) se usaron explosivos, drones, cilindros o granadas; "
        "(d) fue un ataque contra la Fuerza Pública en servicio. Estas situaciones NO bastan para (a): que la noticia solo diga que en la zona "
        "hay presencia de grupos armados; que los autores sean descritos solo como hombres armados, sicarios o desconocidos; que se investigue "
        "quién fue o que no se descarte a un grupo. Ser comunero de un resguardo no basta para (b). Responde no si no se cumple ninguna "
        "condición, o si la noticia atribuye el hecho a delincuencia común, robo, riña o un asunto personal, salvo que se cumpla (d).",
        ["sí", "no"],
        [("El Ejército atribuyó el ataque con drones a las disidencias del frente Carlos Patiño.", "sí"),
         ("Hombres armados asesinaron a un joven en zona rural; en el sector hay presencia de disidencias y ELN.", "no"),
         ("Hombres armados en moto asesinaron en su vivienda a un dirigente político del municipio.", "sí"),
         ("La Policía no descarta que un grupo armado esté detrás del crimen de un comerciante; las autoridades investigan.", "no"),
         ("Dos policías que patrullaban la vía resultaron heridos tras ser atacados a disparos por desconocidos.", "sí"),
         ("El hombre murió tras una discusión con un vecino que le disparó.", "no")]),
}

def mensajes_relevancia(fila, q):
    pregunta, opciones, ejemplos = PREGUNTAS[q]
    cuerpo = " ".join(str(fila["texto"]).split()[:900])
    ej = "\n".join(f'- Texto: "{t}" → respuesta: {r}' for t, r in ejemplos)
    usuario = (f"PREGUNTA\n{pregunta}\n\nOpciones válidas para \"respuesta\": {', '.join(opciones)}. Escribe solo una de ellas.\n\n"
               f"EJEMPLOS RESUELTOS\n{ej}\n\n"
               f"NOTICIA\nFecha de publicación: {str(fila['fecha_hecho'])[:10]}\nTexto: {cuerpo}\n\n"
               "Responde solo con un JSON con dos campos: \"respuesta\" (una de las opciones válidas) y \"cita\" "
               "(una frase copiada textualmente de la noticia que justifique la respuesta). "
               'Formato: {"respuesta": "...", "cita": "..."}')
    return [{"role": "system", "content": SISTEMA}, {"role": "user", "content": usuario}]

# ---------- Modalidad (instrucciones m1) ----------
MODALIDADES = ["Acciones bélicas", "Ataque a poblado", "Asesinato selectivo", "Masacre", "Atentado terrorista",
               "Minas antipersonal, MUSE o AEI", "Daño a bienes civiles", "Secuestro", "Desaparición forzada",
               "Reclutamiento o utilización de NNA", "Violencia sexual", "Otro hecho del conflicto"]

SISTEMA_MOD = ("Eres un asistente que clasifica noticias en español sobre el conflicto armado en Colombia. Respondes únicamente "
           "con lo que dice la noticia, sin usar conocimiento externo, y siempre en formato JSON.")

DEFINICIONES = """MODALIDADES (Centro Nacional de Memoria Histórica, Observatorio de Memoria y Conflicto, más una categoría propia del proyecto)
1. Acciones bélicas: actos del quehacer de la guerra con un objetivo militar, entre al menos dos partes (Fuerza Pública contra grupos armados, o grupos armados entre sí). Incluye ataques a instalaciones de la Fuerza Pública (bases, estaciones, CAI), combates, hostigamientos (3 o menos combatientes afectados), emboscadas (4 o más), bombardeos, bloqueos de vías con fines militares y combatientes muertos en circunstancia no determinada.
2. Ataque a poblado: incursión de un grupo armado que ocupa transitoriamente un casco urbano o centro poblado, con acción militar continuada y afectación a la población civil. Un ataque puntual a una estación de policía es Acción bélica.
3. Asesinato selectivo: homicidio intencional de 3 o menos personas en estado de indefensión, en las mismas circunstancias de modo, tiempo y lugar.
4. Masacre: homicidio intencional de 4 o más personas en estado de indefensión, en las mismas circunstancias de modo, tiempo y lugar, sin combate entre actores armados.
5. Atentado terrorista: ataque con explosivos en zona densamente poblada que causa afectación plural a personas o bienes civiles, sea el objetivo civil o militar.
6. Minas antipersonal, MUSE o AEI: artefacto instalado o abandonado que explota por la presencia, proximidad o contacto de una persona o vehículo, o que se acciona a distancia; incluye minas antipersonal, municiones sin explotar y artefactos explosivos improvisados.
7. Daño a bienes civiles: daños totales o parciales a bienes que no son objetivos militares (viviendas, vehículos, comercios, infraestructura vial, eléctrica, educativa, médica o de comunicaciones, sedes de entidades públicas, etc.).
8. Secuestro: retención u ocultamiento de una persona contra su voluntad por actores del conflicto, incluida la toma de uniformados en servicio como rehenes. También es secuestro la noticia de su desenlace (liberación, rescate o muerte).
9. Desaparición forzada: privación de la libertad seguida del ocultamiento de la persona o de la negativa a informar su paradero. Si se sabe que la víctima fue asesinada en el acto y luego se ocultó el cuerpo, es asesinato o masacre.
10. Reclutamiento o utilización de NNA: se recluta o utiliza a menores de 18 años en el conflicto (incorporación al grupo o tareas como informante, mensajero o raspachín).
11. Violencia sexual: actos de naturaleza sexual cometidos por actores del conflicto contra personas indefensas, por fuerza, coerción o engaño.
12. Otro hecho del conflicto: desplazamiento, confinamiento o amenaza ligados al conflicto, cuando el hecho principal no es una de las 11 modalidades anteriores.

REGLAS DE DECISIÓN
- Clasifica el hecho principal: el del titular y el comienzo de la noticia. Si el titular es una reacción (rechazo, visita, recompensa) a un hecho reciente que la noticia describe, clasifica ese hecho.
- Explosivos: con afectación a civiles o bienes civiles en zona poblada → Atentado terrorista; artefacto instalado que se activa al paso, por contacto o a distancia → Minas antipersonal, MUSE o AEI; explosivo lanzado contra tropas o instalaciones fuera de zona poblada → Acciones bélicas.
- Fuerza Pública: uniformado atacado en servicio → Acciones bélicas; de civil, de permiso o desarmado → Asesinato selectivo o Secuestro.
- Si civiles mueren en medio de un combate entre actores armados → Acciones bélicas, no Asesinato selectivo ni Masacre.
- Cuenta solo las víctimas que la noticia menciona; no completes con conocimiento externo."""

EJEMPLOS_MOD = [  # inventados, uno por cada confusión frecuente entre modalidades parecidas
    ("Dos policías que patrullaban el casco urbano resultaron heridos tras ser atacados con disparos por integrantes de las disidencias.", "Acciones bélicas"),
    ("Hombres armados asesinaron a cuatro jóvenes que departían en una vivienda de la vereda; las autoridades atribuyen el crimen al ELN.", "Masacre"),
    ("Un líder comunal y su hijo fueron asesinados por desconocidos que llegaron hasta su finca.", "Asesinato selectivo"),
    ("Un soldado murió al pisar un artefacto explosivo instalado en el camino por el que se desplazaba la tropa.", "Minas antipersonal, MUSE o AEI"),
    ("La explosión de una motobomba frente a la plaza de mercado dejó tres civiles heridos y varios locales destruidos.", "Atentado terrorista"),
    ("Las disidencias quemaron dos volquetas y una retroexcavadora que trabajaban en la vía.", "Daño a bienes civiles"),
]

def mensajes_modalidad(fila):
    cuerpo = " ".join(str(fila["entrada"]).split()[:900])
    ej = "\n".join(f'- Texto: "{t}" → modalidad: {m}' for t, m in EJEMPLOS_MOD)
    usuario = (f"{DEFINICIONES}\n\nEJEMPLOS RESUELTOS\n{ej}\n\nNOTICIA\nTexto: {cuerpo}\n\n"
               f"¿Cuál es la modalidad del hecho principal de la noticia? Opciones válidas: {'; '.join(MODALIDADES)}. Escribe solo una de ellas.\n"
               "Responde solo con un JSON con dos campos: \"modalidad\" (una de las opciones válidas, escrita igual) y \"cita\" "
               "(una frase copiada textualmente de la noticia que justifique la modalidad). Formato: {\"modalidad\": \"...\", \"cita\": \"...\"}")
    return [{"role": "system", "content": SISTEMA_MOD}, {"role": "user", "content": usuario}]

# ---------- Municipio (instrucciones u1) ----------
MUNICIPIOS = ["Almaguer", "Argelia", "Balboa", "Bolívar", "Buenos Aires", "Cajibío", "Caldono", "Caloto", "Corinto",
              "El Tambo", "Florencia", "Guachené", "Guapí", "Inzá", "Jambaló", "La Sierra", "La Vega", "López de Micay",
              "Mercaderes", "Miranda", "Morales", "Padilla", "Páez", "Patía", "Piamonte", "Piendamó - Tunía", "Popayán",
              "Puerto Tejada", "Puracé", "Rosas", "San Sebastián", "Santa Rosa", "Santander de Quilichao", "Silvia",
              "Sotará", "Sucre", "Suárez", "Timbío", "Timbiquí", "Toribío", "Totoró", "Villa Rica"]
NINGUNO = "No se menciona"
REGLAS_MUNICIPIO = """CRITERIO
- Identifica el municipio del departamento del Cauca donde ocurrió el hecho principal de la noticia: el del titular y el comienzo.
- Si la noticia nombra una vereda, un corregimiento o un resguardo, responde el municipio al que pertenece solo si la noticia lo dice.
- Si nombra varios municipios (por ejemplo, el lugar del hecho y el hospital al que llevaron a los heridos), responde el del hecho.
- Si la noticia no dice en qué municipio ocurrió el hecho, responde "No se menciona"."""
EJEMPLOS_MUN = [
    ("En la vereda La Esperanza, zona rural de Argelia, fue asesinado un líder comunal; su cuerpo fue trasladado a Popayán.", "Argelia"),
    ("Hostigamiento contra la estación de policía del corregimiento de El Plateado, en Argelia, Cauca.", "Argelia"),
    ("Dos soldados resultaron heridos en un ataque con explosivos en el sur del Cauca; fueron atendidos en el hospital de El Bordo, Patía.", "No se menciona"),
    ("Un comerciante fue secuestrado en Timbío y liberado días después en zona rural de El Tambo.", "Timbío"),
]
OPCIONES_MUN = MUNICIPIOS + [NINGUNO]

def mensajes_municipio(fila):
    cuerpo = " ".join(str(fila["entrada"]).split()[:900])
    ej = "\n".join(f'- Texto: "{t}" → municipio: {m}' for t, m in EJEMPLOS_MUN)
    usuario = (f"{REGLAS_MUNICIPIO}\n\nEJEMPLOS RESUELTOS\n{ej}\n\nNOTICIA\nTexto: {cuerpo}\n\n"
               f"¿En qué municipio del Cauca ocurrió el hecho principal? Opciones válidas: {'; '.join(OPCIONES_MUN)}. Escribe solo una de ellas.\n"
               "Responde solo con un JSON con dos campos: \"municipio\" (una de las opciones válidas, escrita igual) y \"cita\" "
               "(la frase copiada textualmente de la noticia que lo justifica). Formato: {\"municipio\": \"...\", \"cita\": \"...\"}")
    return [{"role": "system", "content": SISTEMA_MOD}, {"role": "user", "content": usuario}]
