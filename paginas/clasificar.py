import io
from datetime import date

import pandas as pd
import streamlit as st

from comun import acceso_permitido, cliente_anthropic, modelo_nb, registro
from nucleo.lector import leer_url
from nucleo.llm import LLM
from nucleo.sistema import clasificar

MAX_CSV = 30          # noticias por archivo, para controlar el costo

st.title("Clasificar")
st.write("Pega el enlace o el texto de la noticia.")

modelo = modelo_nb()
cliente = cliente_anthropic()
if modelo is None:
    st.error("Falta el modelo: sube **modelo/modelo_nb.joblib** al repositorio (ver README).")
    st.stop()
if cliente is None:
    st.error("Falta la clave **ANTHROPIC_API_KEY** en los Secrets de la app (ver README).")
    st.stop()
if not acceso_permitido():
    st.stop()


def caja(etiqueta, valor, quien, cita=None):
    with st.container(border=True):
        st.markdown(f'<p class="huella-lab">{etiqueta}</p><p class="huella-valor">{valor}</p>'
                    f'<p class="huella-quien">{quien}</p>', unsafe_allow_html=True)
        if cita:
            with st.expander("¿Por qué?"):
                st.markdown(f"_“{cita}”_")


def mostrar(res):
    with st.container(border=True):
        st.markdown('<p class="huella-lab">Noticia leída</p>', unsafe_allow_html=True)
        st.markdown(f"**{res.titulo}**")
        if not pd.isna(res.fecha_pub):
            st.caption(f"Publicada el {res.fecha_pub:%d/%m/%Y}")

    if res.relevante:
        st.success("**✓ Relevante** · Reporta un hecho del conflicto en el Cauca.")
    else:
        ultima = res.preguntas[-1]
        st.warning(f"**✕ No relevante** · Se descartó en: _{ultima['nombre'].lower()}_.")

    with st.container(border=True):
        for p in res.preguntas:
            icono = {"sí": "✓", "no": "✕"}.get(p["respuesta"], "?")
            st.markdown(f"{icono} **{p['nombre']}** · {p['quien']}")
            if p["cita"]:
                st.caption(f"“{p['cita']}”")
            elif p["clave"] == "p1":
                st.caption(p["detalle"])

    if not res.relevante:
        return
    c1, c2 = st.columns(2)
    with c1:
        caja("Municipio", res.municipio, res.municipio_fuente, res.municipio_cita)
    with c2:
        caja("Mes", pd.Timestamp(res.mes + "-01").strftime("%m/%Y") if res.mes else "Sin fecha", res.mes_fuente)
    caja("Modalidad", res.modalidad, "Modelo de lenguaje · definiciones del CNMH", res.modalidad_cita)

    if res.relacionados:
        with st.container(border=True):
            st.markdown('<p class="huella-lab">Posible hecho ya registrado</p>', unsafe_allow_html=True)
            for h in res.relacionados:
                st.markdown(f"**{h['fecha_primera_noticia']:%d/%m/%Y} · {h['modalidad']}** — {h['titular']}")
            st.caption("Mismo municipio y hasta 3 días de diferencia en el registro 2025.")
    st.caption(f"Consultas al modelo de lenguaje: {res.consultas} · costo aproximado US$ {res.costo:.3f}")


def ejecutar(titulo, cuerpo, fecha):
    with st.status("Clasificando…", expanded=False) as estado:
        res = clasificar(titulo, cuerpo, fecha, modelo, LLM(cliente), registro())
        estado.update(label="Listo", state="complete")
    st.session_state["resultado"] = res


enlace, texto, varias = st.tabs(["Enlace", "Texto", "Varias (CSV)"])

with enlace:
    with st.form("f_enlace"):
        url = st.text_input("Enlace de la noticia", placeholder="https://…")
        if st.form_submit_button("Clasificar", type="primary", width="stretch") and url:
            with st.spinner("Leyendo la noticia…"):
                leida = leer_url(url.strip())
            if leida is None:
                st.error("No se pudo leer el enlace. Pega el texto en la pestaña **Texto**.")
            else:
                ejecutar(leida["titulo"], leida["cuerpo"], leida["fecha"] or date.today())

with texto:
    with st.form("f_texto"):
        titulo = st.text_input("Titular")
        cuerpo = st.text_area("Texto de la noticia", height=200)
        fecha = st.date_input("Fecha de publicación", value=date.today(), format="DD/MM/YYYY")
        if st.form_submit_button("Clasificar", type="primary", width="stretch"):
            if len(cuerpo.split()) < 20:
                st.error("Pega el texto completo de la noticia (al menos un párrafo).")
            else:
                ejecutar(titulo, cuerpo, fecha)

with varias:
    st.write(f"Sube un archivo CSV con hasta {MAX_CSV} noticias: columnas **titulo**, **texto** y **fecha** (AAAA-MM-DD).")
    plantilla = pd.DataFrame({"titulo": ["Titular de la noticia"], "texto": ["Texto completo de la noticia…"],
                              "fecha": ["2025-04-11"]})
    st.download_button("Descargar plantilla", plantilla.to_csv(index=False).encode("utf-8"), "plantilla_huella.csv",
                       "text/csv")
    archivo = st.file_uploader("Archivo CSV", type="csv")
    if archivo and st.button("Clasificar todas", type="primary", width="stretch"):
        tabla = pd.read_csv(archivo)
        faltan = {"titulo", "texto", "fecha"} - set(tabla.columns)
        if faltan:
            st.error(f"Al archivo le faltan las columnas: {', '.join(sorted(faltan))}.")
        else:
            tabla = tabla.head(MAX_CSV)
            llm, filas, barra = LLM(cliente), [], st.progress(0.0, "Clasificando…")
            for i, f in tabla.iterrows():
                r = clasificar(f["titulo"], f["texto"], pd.to_datetime(f["fecha"], errors="coerce"), modelo, llm)
                filas.append({"titulo": r.titulo, "relevante": "sí" if r.relevante else "no",
                              "descartada_en": "" if r.relevante else r.preguntas[-1]["nombre"],
                              "municipio": r.municipio or "", "mes": r.mes or "", "modalidad": r.modalidad or ""})
                barra.progress((i + 1) / len(tabla), f"Clasificando… {i + 1} de {len(tabla)}")
            barra.empty()
            salida = pd.DataFrame(filas)
            st.dataframe(salida, hide_index=True, width="stretch")
            st.download_button("Descargar resultados", salida.to_csv(index=False).encode("utf-8"),
                               "resultados_huella.csv", "text/csv", type="primary")
            st.caption(f"Consultas al modelo de lenguaje: {llm.consultas} · costo aproximado US$ {llm.costo:.3f}")

if "resultado" in st.session_state:
    st.divider()
    mostrar(st.session_state["resultado"])
