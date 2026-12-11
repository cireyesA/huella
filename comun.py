"""Recursos compartidos por las páginas: estilo, modelo, registro y conexión con el LLM."""
from pathlib import Path

import joblib
import pandas as pd
import streamlit as st

RAIZ = Path(__file__).parent
RUTA_MODELO = RAIZ / "modelo" / "modelo_nb.joblib"
RUTA_REGISTRO = RAIZ / "datos" / "registro_hechos.csv"

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600&display=swap');
h1, h2, h3 { font-family: 'Space Grotesk', sans-serif !important; letter-spacing: -0.01em; }
#MainMenu, footer { visibility: hidden; }
.block-container { padding-top: 2rem; max-width: 760px; }
.huella-lab { font-size: 0.75rem; font-weight: 600; letter-spacing: 0.06em; text-transform: uppercase; color: #5B6070; margin: 0; }
.huella-valor { font-family: 'Space Grotesk', sans-serif; font-size: 1.35rem; font-weight: 600; margin: 0.15rem 0; }
.huella-quien { font-size: 0.85rem; color: #5B6070; margin: 0; }
.huella-pie { font-size: 0.8rem; color: #5B6070; }
</style>
"""


def estilo():
    st.markdown(CSS, unsafe_allow_html=True)


def secreto(nombre):
    try:
        return st.secrets.get(nombre)
    except Exception:          # sin archivo de secretos
        return None


@st.cache_resource
def modelo_nb():
    if not RUTA_MODELO.exists():
        return None
    return joblib.load(RUTA_MODELO)


@st.cache_data
def registro():
    d = pd.read_csv(RUTA_REGISTRO)
    d["fecha_primera_noticia"] = pd.to_datetime(d["fecha_primera_noticia"])
    return d


@st.cache_resource
def cliente_anthropic():
    import anthropic
    clave = secreto("ANTHROPIC_API_KEY")
    if not clave:
        return None
    return anthropic.Anthropic(api_key=clave, max_retries=4)


def acceso_permitido():
    """Si hay una CLAVE_APP en los secretos, pide la contraseña antes de usar el LLM (para controlar el costo)."""
    clave = secreto("CLAVE_APP")
    if not clave or st.session_state.get("acceso_ok"):
        return True
    with st.form("acceso"):
        st.markdown("Esta función usa un modelo de lenguaje con costo. Escribe la contraseña de acceso.")
        intento = st.text_input("Contraseña", type="password")
        if st.form_submit_button("Entrar", type="primary"):
            if intento == clave:
                st.session_state["acceso_ok"] = True
                st.rerun()
            st.error("Contraseña incorrecta.")
    return False
