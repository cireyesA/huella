# Huella · Violencia armada en el Cauca desde la prensa

App web que clasifica noticias sobre violencia armada en el Cauca: dice si la noticia reporta un hecho del
conflicto, en qué municipio y mes ocurrió y de qué modalidad es, según las definiciones del CNMH.
Usa el sistema de la fase 6 del proyecto (CRISP-DM): cuatro preguntas con Naive Bayes y reglas, y un modelo
de lenguaje (Claude) para los casos dudosos, el municipio cuando el diccionario no lo resuelve y la modalidad.

Prototipo académico · Universidad del Cauca.

## Páginas

| Página | Qué hace | ¿Usa el modelo de lenguaje? |
|---|---|---|
| Inicio | Qué es la app y cómo funciona | No |
| Clasificar | Clasifica una noticia por enlace o texto, o varias con un CSV (máximo 30) | Sí |
| Registro 2025 | Los 251 hechos de 2025 con filtros, gráficas y enlaces a las fuentes | No |

## Estructura

```
app.py                  entrada de la app y menú
comun.py                estilo, carga del modelo, del registro y de la clave
paginas/                inicio.py · clasificar.py · registro.py
nucleo/                 el proceso de la fase 6
  texto.py              limpieza del texto
  reglas.py             preguntas 1 a 4, municipio y mes (reglas y diccionarios de la fase 4)
  instrucciones.py      instrucciones del LLM (relevancia v4, modalidad m1, municipio u1)
  llm.py                consultas al LLM con cita verificada y costo
  sistema.py            clasificación de una noticia, paso a paso
  lector.py             lectura de una noticia desde su enlace
modelo/modelo_nb.joblib Naive Bayes de la pregunta 1 (se genera en Colab)
datos/registro_hechos.csv  registro de hechos de 2025 (fase 6)
colab/exportar_modelo.py   celda de Colab que genera el modelo
.streamlit/config.toml  colores y tipografía
```

## Publicarla

1. **Modelo.** En Colab, pega y corre `colab/exportar_modelo.py`. Descarga `modelo_nb.joblib` de Drive y ponlo en
   la carpeta `modelo/`. `requirements.txt` ya tiene la versión con la que se entrenó (scikit-learn 1.6.1).
2. **GitHub.** Crea un repositorio llamado `huella` y sube todos los archivos (Add file → Upload files).
3. **Streamlit Community Cloud.** En share.streamlit.io, entra con GitHub → Create app → elige el repositorio,
   la rama `main` y el archivo `app.py`.
4. **Secretos.** En la app: Settings → Secrets, pega:
   ```
   ANTHROPIC_API_KEY = "sk-ant-..."
   CLAVE_APP = "una-contraseña"
   ```
   `CLAVE_APP` es opcional: si existe, la página Clasificar pide esa contraseña antes de usar el modelo de lenguaje.
   La clave de Anthropic nunca va en el código ni en GitHub.

## Correrla en tu computador

```
pip install -r requirements.txt
streamlit run app.py
```
Para la clave, crea `.streamlit/secrets.toml` con las mismas líneas del paso 4 (este archivo no se sube: está en `.gitignore`).

## Costo

Entre 0 y 4 consultas a Claude por noticia; alrededor de US$ 0,01 por noticia relevante. La app muestra el costo de
cada clasificación.

## Limitaciones

El recall no está confirmado (0,742 en la prueba de la fase 4) y el registro se construyó con tres medios.
La búsqueda de hechos ya registrados usa solo la regla (mismo municipio y hasta 3 días), sin consultar al LLM.
