from pathlib import Path
import streamlit as st
import joblib

st.set_page_config(
    page_title="Predictor de Retrasos NYC 2023",
    page_icon="✈️",
    layout="wide"
)

BASE_DIR = Path(__file__).resolve().parent.parent  # Para app/app.py
# En los archivos dentro de app/pages/, usa tres .parent:
# BASE_DIR = Path(__file__).resolve().parent.parent.parent

@st.cache_resource
def cargar_artefactos():
    return joblib.load(BASE_DIR / "models" / "artefactos_final.pkl")

art = cargar_artefactos()

st.title("✈️ ¿Saldrá tarde este vuelo? — Sistema Predictivo NYC (2023)")
st.markdown("""
**Asignatura:** EIN092B - Visualización de Datos | **UTFSM**  
**Integrantes:** Joaquín Ojeda, Benjamín García, Matías Pinto
""")

st.divider()

col1, col2, col3, col4 = st.columns(4)
col1.metric("Vuelos Reales Analizados", "424.614", "JFK, LGA, EWR (2023)")
col2.metric("Conjunto de Prueba", f"{art['n_test']:,}", "Oct - Dic 2023")
col3.metric("Clase Positiva (Y = 1)", "Retraso ≥ 15 min", f"Prevalencia prueba: {art['prevalencia_test']:.1%}")
col4.metric("Modelo Seleccionado", "Gradient Boosting", "AP: 0,316 (2,2x azar)")

st.info(
    "👈 **Navegación:** Utiliza el menú lateral para revisar la **Comparación de Rendimiento** "
    "frente a soluciones simples y ejecutar **Predicciones en Vivo** a 1 hora de la salida."
)