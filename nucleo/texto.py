"""Limpieza y normalización del texto (igual que en la Celda 2 de la fase 6)."""
import re
import unicodedata

import pandas as pd

RUIDO = [r"Mantente (informado|siempre actualizado)[^.]*\.?", r"Conforme a los criterios de\s*",
         r"Regístrate en nuestros boletines[^.]*\.?", r"Síguenos en GOOGLE NEWS\.?",
         r"Recibe las últimas noticias[^.]*\.?", r"Únete al canal de El Tiempo[^.]*\.?",
         r"Sigue toda la información de Colombia[^.]*\.?", r"¡?Hola!?\s*Parece que has alcanzado tu límite diario[^.]*\.?",
         r"En este portal utilizamos datos de navegación[^.]*\.?"]


def quitar_ruido(s):
    s = str(s) if isinstance(s, str) else ""
    for r in RUIDO:
        s = re.sub(r, " ", s, flags=re.I)
    return re.sub(r"\s+", " ", s).strip()


def norm(s):
    """Minúsculas y sin tildes, para buscar con las reglas."""
    return "".join(c for c in unicodedata.normalize("NFD", str(s).lower()) if unicodedata.category(c) != "Mn")


def oraciones(texto):
    return [o.strip() for o in re.split(r"(?<=[.!?…])\s+", str(texto)) if len(o.strip()) > 3]


def preparar(titulo, cuerpo, fecha_pub):
    """Arma la 'fila' que usan las reglas y el LLM, con los mismos campos del notebook."""
    titulo = quitar_ruido(titulo)
    cuerpo = quitar_ruido(cuerpo)
    texto = f"{titulo}. {cuerpo}" if titulo and not cuerpo.startswith(titulo) else cuerpo
    fpub = pd.Timestamp(fecha_pub) if fecha_pub is not None else pd.NaT
    return {
        "titulo": titulo,
        "texto": texto,
        "entrada": texto,
        "t_titulo": norm(titulo),
        "t_inicio": norm(" ".join(oraciones(texto)[:4])),
        "t_todo": norm(texto),
        "fecha_pub": fpub,
        "fecha_hecho": "" if pd.isna(fpub) else fpub.strftime("%Y-%m-%d"),
        "mes_pub": None if pd.isna(fpub) else fpub.strftime("%Y-%m"),
    }
