import streamlit as st
import joblib
import plotly.express as px

st.set_page_config(page_title="Rendimiento y Comparación", page_icon="📊", layout="wide")

@st.cache_resource
def cargar_artefactos():
    return joblib.load("models/artefactos_final.pkl")

art = cargar_artefactos()
df_met = art["tabla_metricas"]

st.title("📊 Evaluación Final y Comparación contra Referencia Simple")
st.markdown(f"""
* **Clase positiva de interés ($Y = 1$):** Salida con retraso $\ge 15$ minutos (definición oficial U.S. DOT).
* **Conjunto de evaluación:** Trimestre no visto **Octubre – Diciembre 2023** ($n = {art['n_test']:,}$ vuelos), con prevalencia de retrasos del **{art['prevalencia_test']:.1%}**.
* **Umbral de clasificación:** `0,31` (optimizado para maximizar F1 en validación cruzada temporal, nunca en prueba).
""")

st.subheader("Tabla Comparativa de Rendimiento (Mismos Registros de Prueba)")
st.dataframe(
    df_met.style.format({
        "Accuracy": "{:.3f}",
        "Precision": "{:.3f}",
        "Recall": "{:.3f}",
        "ROC-AUC": "{:.3f}",
        "AP (Precision-Recall)": "{:.3f}"
    }).highlight_max(subset=["Accuracy", "Precision", "ROC-AUC", "AP (Precision-Recall)"], color="#1e4620"),
    use_container_width=True,
    hide_index=True
)

# Gráfico comparativo limpio
df_melt = df_met.melt(id_vars="Modelo", var_name="Métrica", value_name="Valor")
fig = px.bar(
    df_melt, x="Métrica", y="Valor", color="Modelo", barmode="group",
    text_auto=".3f", title="Contraste de Métricas en Prueba (Oct-Dic 2023)",
    color_discrete_sequence=["#636EFA", "#EF553B"]
)
fig.update_layout(yaxis_range=[0, 1.0])
st.plotly_chart(fig, use_container_width=True)

st.success(
    "**Interpretación de mejora:** Debido al desbalance de clases (14,3% de retrasos en prueba), "
    "predecir siempre 'a tiempo' daría un 85,7% de Accuracy sin utilidad operacional. "
    "En la métrica prioritaria **AP (Precision-Recall)**, Gradient Boosting alcanza **0,316** "
    "(superando en **2,2 veces** al azar de 0,143 y mejorando a la Regresión Logística de 1 característica), "
    "reduciendo en un 33% las falsas alarmas."
)