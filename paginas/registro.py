import pandas as pd
import streamlit as st

from comun import registro

st.title("Registro 2025")
st.write("Hechos encontrados en la prensa, por municipio y mes.")

d = registro()
TODOS = "Todos"
c1, c2, c3 = st.columns(3)
mun = c1.selectbox("Municipio", [TODOS] + sorted(d["municipio"].unique()))
meses = sorted(d["mes"].unique())
mes = c2.selectbox("Mes", [TODOS] + meses,
                   format_func=lambda m: m if m == TODOS else pd.Timestamp(m + "-01").strftime("%m/%Y"))
mod = c3.selectbox("Modalidad", [TODOS] + sorted(d["modalidad"].unique()))

f = d
if mun != TODOS:
    f = f[f["municipio"] == mun]
if mes != TODOS:
    f = f[f["mes"] == mes]
if mod != TODOS:
    f = f[f["modalidad"] == mod]

k1, k2, k3 = st.columns(3)
k1.metric("Hechos", len(f))
k2.metric("Noticias", int(f["noticias"].sum()))
k3.metric("Municipios", f.loc[f["municipio"] != "No se menciona", "municipio"].nunique())

if f.empty:
    st.info("No hay hechos con estos filtros.")
    st.stop()

st.subheader("Hechos por municipio")
por_mun = f["municipio"].value_counts().head(12).rename_axis("Municipio").reset_index(name="Hechos")
st.bar_chart(por_mun, x="Municipio", y="Hechos", horizontal=True, sort="-Hechos", color="#2148C0")

st.subheader("Hechos por mes")
por_mes = f["mes"].value_counts().reindex(meses, fill_value=0).rename_axis("Mes").reset_index(name="Hechos")
st.bar_chart(por_mes, x="Mes", y="Hechos", color="#2148C0")

st.subheader("Hechos")
tabla = f.sort_values("fecha_primera_noticia", ascending=False).assign(
    enlace=lambda x: x["urls"].str.split().str[0].str.strip(" ,;|"))
st.dataframe(
    tabla[["fecha_primera_noticia", "municipio", "modalidad", "titular", "noticias", "enlace"]],
    hide_index=True, width="stretch",
    column_config={"fecha_primera_noticia": st.column_config.DateColumn("Fecha", format="DD/MM/YYYY"),
                   "municipio": "Municipio", "modalidad": "Modalidad", "titular": "Titular",
                   "noticias": st.column_config.NumberColumn("Noticias", width="small"),
                   "enlace": st.column_config.LinkColumn("Fuente", display_text="Abrir")})
st.caption("Registro de prueba de concepto: 687 noticias de 2025 de tres medios, procesadas con el sistema de la fase 6.")
