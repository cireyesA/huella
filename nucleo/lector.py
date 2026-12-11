"""Lectura de una noticia desde su enlace: título, cuerpo y fecha de publicación."""
import trafilatura


def leer_url(url):
    """Devuelve {titulo, cuerpo, fecha} o None si la página no se pudo leer."""
    html = trafilatura.fetch_url(url)
    if not html:
        return None
    datos = trafilatura.bare_extraction(html, url=url, with_metadata=True, include_comments=False,
                                        include_tables=False, favor_precision=True)
    if datos is None:
        return None
    d = datos if isinstance(datos, dict) else datos.as_dict()
    cuerpo = (d.get("text") or "").strip()
    if len(cuerpo.split()) < 40:
        return None
    return {"titulo": (d.get("title") or "").strip(), "cuerpo": cuerpo, "fecha": d.get("date")}
