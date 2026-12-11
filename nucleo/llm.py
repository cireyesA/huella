"""Consultas al LLM con cita verificada (igual que la Celda 5 de la fase 6, sin el archivo de respuestas)."""
import difflib
import json
import re

from .texto import norm

MODELO_API = "claude-sonnet-5-5"
PRECIO_ENTRADA = 2 / 1_000_000    # US$ por token de entrada
PRECIO_SALIDA = 10 / 1_000_000    # US$ por token de salida


def cita_verificada(cita, texto):
    """La cita existe en la noticia si al menos el 90 % de ella coincide de forma contigua (ignorando tildes y mayúsculas)."""
    c_, t_ = " ".join(norm(cita).split()), " ".join(norm(texto).split())
    if len(c_.split()) < 3:
        return False
    if c_ in t_:
        return True
    m = difflib.SequenceMatcher(None, t_, c_, autojunk=False).find_longest_match(0, len(t_), 0, len(c_))
    return m.size >= 0.9 * len(c_)


def leer_campo(txt, campo, opciones):
    m = re.search(r"\{.*\}", txt, flags=re.S)
    try:
        d = json.loads(m.group(0)) if m else {}
    except Exception:
        d = {}
    r = norm(d.get(campo, "")).strip(" .")
    return next((o for o in opciones if norm(o) == r), "invalida"), str(d.get("cita", ""))


class LLM:
    """Envuelve el cliente de Anthropic y lleva la cuenta de tokens y costo de la clasificación."""

    def __init__(self, cliente):
        self.cliente = cliente
        self.consultas = 0
        self.tokens_entrada = 0
        self.tokens_salida = 0

    @property
    def costo(self):
        return self.tokens_entrada * PRECIO_ENTRADA + self.tokens_salida * PRECIO_SALIDA

    def consultar(self, fila, mensajes, campo, opciones):
        """Devuelve (respuesta, cita, cita_ok)."""
        r = self.cliente.messages.create(model=MODELO_API, max_tokens=1000,
                                          system=mensajes[0]["content"], messages=mensajes[1:])
        self.consultas += 1
        self.tokens_entrada += r.usage.input_tokens
        self.tokens_salida += r.usage.output_tokens
        crudo = "".join(b.text for b in r.content if getattr(b, "type", "") == "text")
        resp, cita = leer_campo(crudo, campo, opciones)
        return resp, cita, cita_verificada(cita, fila["entrada"])
