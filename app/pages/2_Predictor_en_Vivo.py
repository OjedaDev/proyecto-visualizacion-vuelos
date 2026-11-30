import streamlit as st
import joblib
import pandas as pd

st.set_page_config(page_title="Predictor en Vivo", page_icon="🛫", layout="wide")

@st.cache_resource
def cargar_artefactos():
    return joblib.load("models/artefactos_final.pkl")

art = cargar_artefactos()
clf = art["clf"]
feature_cols = art["feature_cols"]
medianas = art["medianas_default"]
mapeos = art["mapeos_categoricos"]

st.title("🛫 Simulador de Predicción Operacional (1 Hora Antes)")
st.markdown("Configura las condiciones del vuelo conocidas **1 hora antes de la salida programada** para estimar el riesgo de retraso $\ge 15$ min.")

with st.form("form_prediccion"):
    col1, col2, col3 = st.columns(3)

    with col1:
        st.subheader("1. Itinerario")
        aerolineas = sorted(list(mapeos.get("carrier", {}).get("map", {"B6": 0.28, "DL": 0.18, "UA": 0.22, "AA": 0.20, "YX": 0.15}).keys()))
        origenes = sorted(list(mapeos.get("origin", {}).get("map", {"JFK": 0.23, "LGA": 0.20, "EWR": 0.24}).keys()))
        destinos = sorted(list(mapeos.get("dest", {}).get("map", {"ORD": 0.22, "ATL": 0.19, "LAX": 0.21, "FLL": 0.25, "RDU": 0.20}).keys()))

        carrier_sel = st.selectbox("Aerolínea (Código IATA)", aerolineas, index=aerolineas.index("B6") if "B6" in aerolineas else 0)
        origin_sel = st.selectbox("Aeropuerto Origen (NYC)", origenes, index=origenes.index("JFK") if "JFK" in origenes else 0)
        dest_sel = st.selectbox("Aeropuerto Destino", destinos, index=0)
        hora_sel = st.slider("Hora Programada de Salida (Local)", min_value=5, max_value=23, value=17)

    with col2:
        st.subheader("2. Propagación y Arrastre")
        arrastre_aerop = st.slider("% Vuelos Retrasados Previos (Mismo Aeropuerto)", 0, 100, 45, help="Vuelos retrasados entre 3h y 1h15m antes") / 100.0
        arrastre_nyc = st.slider("% Vuelos Retrasados Previos (Todo NYC)", 0, 100, 35) / 100.0
        distancia = st.number_input("Distancia de Ruta (millas)", min_value=50, max_value=5000, value=1069, step=50)

    with col3:
        st.subheader("3. Clima en Origen (NOAA)")
        viento = st.slider("Velocidad del Viento (mph)", 0.0, 50.0, 14.0, step=0.5)
        visibilidad = st.slider("Visibilidad (millas)", 0.0, 10.0, 8.0, step=0.5)
        precip = st.number_input("Precipitación (in/h)", min_value=0.0, max_value=2.0, value=0.0, step=0.01)

    submit = st.form_submit_button("🚀 Ejecutar Predicción en Vivo", use_container_width=True)

if submit:
    # Construir vector de entrada de 18 columnas respetando el orden exacto de entrenamiento
    fila = medianas.copy()

    # Asignar tasas históricas codificadas según selección del usuario
    if "carrier" in mapeos:
        fila[mapeos["carrier"]["enc_col"]] = mapeos["carrier"]["map"].get(carrier_sel, medianas.get(mapeos["carrier"]["enc_col"], 0.21))
    if "origin" in mapeos:
        fila[mapeos["origin"]["enc_col"]] = mapeos["origin"]["map"].get(origin_sel, medianas.get(mapeos["origin"]["enc_col"], 0.21))
    if "dest" in mapeos:
        fila[mapeos["dest"]["enc_col"]] = mapeos["dest"]["map"].get(dest_sel, medianas.get(mapeos["dest"]["enc_col"], 0.21))

    # Asignar variables numéricas dinámicas buscando coincidencia por nombre de columna
    for col in feature_cols:
        cl = col.lower()
        if "hour" in cl or "hora" in cl:
            fila[col] = hora_sel
        elif ("prev" in cl or "arrastre" in cl) and ("nyc" in cl or "all" in cl or "total" in cl):
            fila[col] = arrastre_nyc
        elif "prev" in cl or "arrastre" in cl:
            fila[col] = arrastre_aerop
        elif "wind" in cl or "viento" in cl:
            fila[col] = viento
        elif "visib" in cl:
            fila[col] = visibilidad
        elif "precip" in cl:
            fila[col] = precip
        elif "dist" in cl:
            fila[col] = distancia

    X_live = pd.DataFrame([fila])[feature_cols]
    prob = float(clf.predict_proba(X_live)[0, 1])
    umbral = 0.31
    es_retraso = prob >= umbral

    st.divider()
    res_col1, res_col2 = st.columns([1, 2])

    with res_col1:
        st.metric("Probabilidad de Retraso ≥ 15 min", f"{prob:.1%}", f"Umbral alerta: {umbral:.0%}")
        if es_retraso:
            st.error("🚨 **CLASE PREDICHA: RETRASO (Y = 1)**")
        else:
            st.success("✅ **CLASE PREDICHA: A TIEMPO (Y = 0)**")

    with res_col2:
        st.subheader("Interpretación Operacional y Limitaciones")
        if es_retraso:
            st.write(
                f"Con un **{prob:.1%}** de riesgo estimado (superando el umbral operativo del 31%), "
                f"la aerolínea **{carrier_sel}** en **{origin_sel}** debe activar protocolos preventivos: "
                "notificar a pasajeros con vuelos de conexión, revisar disponibilidad de puertas y priorizar embarque."
            )
        else:
            st.write(
                f"El riesgo estimado (**{prob:.1%}**) se mantiene bajo el umbral de alerta. "
                "Las condiciones actuales de congestión previa y horario permiten operar bajo itinerario normal."
            )
        st.caption(
            "⚠️ **Limitación de uso:** Este modelo captura congestión sistémica y clima del aeropuerto, "
            "pero no rastrea fallas mecánicas puntuales ni el retraso del vuelo entrante por matrícula específica del avión."
        )