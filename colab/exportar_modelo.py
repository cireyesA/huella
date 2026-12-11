# Celda para correr UNA vez en Colab: entrena Naive Bayes igual que la Celda 3 de la fase 6 y lo guarda
# en Drive como modelo_nb.joblib, para subirlo al repositorio en la carpeta modelo/.

import re, joblib, sklearn
import pandas as pd
from google.colab import drive
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.naive_bayes import ComplementNB, MultinomialNB

drive.mount('/content/drive')
CARPETA = "/content/drive/MyDrive/proyecto_bioinformatica"
EXCLUIR = ["N0165"]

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

p = pd.read_csv(f"{CARPETA}/particion.csv")
v2 = pd.read_csv(f"{CARPETA}/fragmentos_v2.csv")
etiq = p[~p["id"].isin(EXCLUIR)].merge(v2[["url", "fragmento_v2"]], on="url", how="left")
etiq["texto"] = etiq["fragmento_v2"].map(quitar_ruido)

nb = pd.read_csv(f"{CARPETA}/fase4/resultados_cv_relevancia.csv").iloc[0]
V = CountVectorizer if nb["vectorizador"] == "Count" else TfidfVectorizer
kw = {"sublinear_tf": True} if V is TfidfVectorizer else {}
Mdl = ComplementNB if nb["modelo"] == "ComplementNB" else MultinomialNB
modelo_nb = Pipeline([("vect", V(lowercase=True, strip_accents="unicode", ngram_range=eval(nb["ngramas"]),
                                 min_df=int(nb["min_df"]), **kw)),
                      ("clf", Mdl(alpha=float(nb["alpha"])))]).fit(etiq["texto"], etiq["relevante"])

joblib.dump(modelo_nb, f"{CARPETA}/modelo_nb.joblib")
print(f"Guardado: {CARPETA}/modelo_nb.joblib | entrenado con {len(etiq)} noticias")
print(f"En requirements.txt escribe: scikit-learn=={sklearn.__version__}")
