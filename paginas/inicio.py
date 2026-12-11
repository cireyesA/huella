import streamlit as st

st.markdown('<p class="huella-lab">Huella · Violencia armada en el Cauca desde la prensa</p>', unsafe_allow_html=True)
st.title("Clasifica noticias sobre violencia armada en el Cauca")
st.write("Dice si la noticia reporta un hecho del conflicto, dónde y cuándo ocurrió, y de qué tipo es.")

if st.button("Clasificar una noticia  →", type="primary", width="stretch"):
    st.switch_page("paginas/clasificar.py")
if st.button("Ver el registro 2025  →", width="stretch"):
    st.switch_page("paginas/registro.py")

st.markdown('<p class="huella-lab" style="margin-top:1.5rem">Cómo funciona</p>', unsafe_allow_html=True)
st.markdown(
    "1. Pega el enlace o el texto de la noticia.\n"
    "2. El sistema verifica si es relevante.\n"
    "3. Obtienes municipio, fecha y modalidad, con la frase que lo justifica."
)

with st.expander("Sobre este sistema"):
    st.write(
        "Naive Bayes y reglas resuelven la mayoría de las noticias; un modelo de lenguaje decide los casos dudosos "
        "y cada decisión trae una frase de la noticia que la justifica. En 2025: precisión 0,86, municipio correcto 93 %, "
        "mes correcto 100 %. Modalidades según el Centro Nacional de Memoria Histórica."
    )
    st.write("Limitaciones: el recall no está confirmado y las fuentes son tres medios de prensa.")

st.markdown('<p class="huella-pie">Prototipo académico · Universidad del Cauca · Metodología CRISP-DM</p>',
            unsafe_allow_html=True)
