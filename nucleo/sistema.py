"""Clasificación de una noticia: el proceso de la fase 6 aplicado a una sola noticia.

relevancia (4 preguntas; LLM solo en las dudosas) → municipio (diccionario; LLM si no es seguro)
→ mes → modalidad (LLM con las definiciones del CNMH) → hechos del registro que podrían ser el mismo.
"""
from dataclasses import dataclass, field

import pandas as pd

from . import reglas as R
from .instrucciones import (MODALIDADES, OPCIONES_MUN, PREGUNTAS, mensajes_modalidad,
                            mensajes_municipio, mensajes_relevancia)
from .texto import preparar

DUDOSO_FINAL = "sí"     # dudosas que el LLM no resuelve se tratan como relevantes (fase 4)
VENTANA_HECHO = 3       # días para buscar el mismo hecho en el registro

NOMBRES = {"p1": "Habla de violencia armada", "p2": "Ocurrió en el Cauca",
           "p3": "Es un hecho nuevo", "p4": "Tiene vínculo con el conflicto"}
QUIEN = {"p1": "Naive Bayes", "p2": "Diccionario", "p3": "Reglas", "p4": "Reglas"}


@dataclass
class Resultado:
    titulo: str
    fecha_pub: object
    relevante: bool = False
    preguntas: list = field(default_factory=list)   # [{clave, nombre, respuesta, quien, detalle, cita}]
    municipio: str = None
    municipio_fuente: str = None
    municipio_cita: str = None
    mes: str = None
    mes_fuente: str = None
    modalidad: str = None
    modalidad_cita: str = None
    relacionados: list = field(default_factory=list)
    prob_nb: float = None
    consultas: int = 0
    costo: float = 0.0


def clasificar(titulo, cuerpo, fecha_pub, modelo_nb, llm, registro=None):
    fila = preparar(titulo, cuerpo, fecha_pub)
    res = Resultado(titulo=fila["titulo"], fecha_pub=fila["fecha_pub"])

    # ---- Pregunta 1: Naive Bayes y titulares que no son violencia armada
    fila["prob_nb"] = float(modelo_nb.predict_proba([fila["texto"]])[:, 1][0])
    res.prob_nb = fila["prob_nb"]
    respuestas = {}
    for q, fn in [("p1", R.p1), ("p2", R.p2), ("p3", R.p3), ("p4", R.p4)]:
        respuestas[q] = fn(fila)

    descartada = next((q for q in ("p1", "p2", "p3", "p4") if respuestas[q][0] == "no"), None)
    for q in ("p1", "p2", "p3", "p4"):
        r, det = respuestas[q]
        item = {"clave": q, "nombre": NOMBRES[q], "respuesta": r, "quien": QUIEN[q], "detalle": det, "cita": None}
        if q == "p1":
            item["detalle"] = f"probabilidad {fila['prob_nb']:.2f} (umbral {R.UMBRAL_P1})".replace(".", ",")
        res.preguntas.append(item)
        if q == descartada:
            break

    # ---- Dudosas: el LLM resuelve la 3 y luego la 4
    if descartada is None:
        for item in res.preguntas:
            q = item["clave"]
            if item["respuesta"] != "dudoso":
                continue
            resp, cita, ok = llm.consultar(fila, mensajes_relevancia(fila, q), "respuesta", PREGUNTAS[q][1])
            mapa = {"p3": {"nuevo": "sí", "seguimiento": "no"}, "p4": {"sí": "sí", "no": "no"}}[q]
            r = mapa.get(resp) if (ok or resp == "no se indica") else None
            item.update(respuesta=r or DUDOSO_FINAL, quien="Modelo de lenguaje", cita=cita if ok else None,
                        detalle="sin respuesta clara: se trata como sí" if r is None else "")
            if item["respuesta"] == "no":
                descartada = q
                # se quitan las preguntas que ya no se evalúan
                res.preguntas = res.preguntas[:res.preguntas.index(item) + 1]
                break
    res.relevante = descartada is None
    if not res.relevante:
        res.consultas, res.costo = llm.consultas, llm.costo
        return res

    # ---- Municipio: diccionario; si no es seguro, el LLM
    m, fuente, segura = R.municipio_regla(fila)
    res.municipio, res.municipio_fuente = m, "Diccionario"
    if not segura:
        r, cita, ok = llm.consultar(fila, mensajes_municipio(fila), "municipio", OPCIONES_MUN)
        if r in OPCIONES_MUN and ok:
            res.municipio, res.municipio_fuente, res.municipio_cita = r, "Modelo de lenguaje", cita

    # ---- Mes: fecha del comienzo del texto o de publicación
    mes, mes_fuente = R.mes_del_hecho(fila)
    res.mes = mes
    res.mes_fuente = {"fecha del texto": "Fecha que dice la noticia",
                      "mes de publicación": "Fecha de publicación"}.get(mes_fuente, mes_fuente)

    # ---- Modalidad: LLM con las definiciones del CNMH
    r, cita, ok = llm.consultar(fila, mensajes_modalidad(fila), "modalidad", MODALIDADES)
    res.modalidad = r if (r in MODALIDADES and ok) else "Por revisar"
    res.modalidad_cita = cita if ok else None

    # ---- ¿Ya está en el registro? Mismo municipio y hasta 3 días de diferencia (sin LLM)
    if registro is not None and res.municipio != R.NINGUNO and not pd.isna(fila["fecha_pub"]):
        f = pd.to_datetime(registro["fecha_primera_noticia"])
        cerca = registro[(registro["municipio"] == res.municipio) & ((f - fila["fecha_pub"]).abs().dt.days <= VENTANA_HECHO)]
        res.relacionados = cerca.to_dict("records")

    res.consultas, res.costo = llm.consultas, llm.costo
    return res
