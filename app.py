"""Huella · Violencia armada en el Cauca desde la prensa.

Punto de entrada de la app: configura la página y el menú superior.
Para correrla en tu computador: streamlit run app.py
"""
import streamlit as st

from comun import estilo

st.set_page_config(page_title="Huella · Violencia armada en el Cauca", page_icon="◉", layout="centered")
estilo()

paginas = [
    st.Page("paginas/inicio.py", title="Inicio", default=True),
    st.Page("paginas/clasificar.py", title="Clasificar"),
    st.Page("paginas/registro.py", title="Registro 2025"),
]
st.navigation(paginas, position="top").run()
