# Avance 3 — Rendimiento y explicabilidad

Archivos para agregar al repositorio (respetan la estructura actual):

| Archivo | Qué hace |
|---|---|
| `notebooks/02_modelado.ipynb` | Pipeline completo: datos → EDA → 2 modelos → métricas y curvas → SHAP global y local. Genera todas las figuras en `figures/`. |
| `src/rda.py` | Lector de archivos `.rda` de R sin dependencias (para leer nycflights23). |
| `src/features.py` | Lista de variables X y codificación por tasa histórica ajustada solo en entrenamiento. |
| `src/treeshap.py` | TreeSHAP exacto para `HistGradientBoostingClassifier` (verifica aditividad). |

## Cómo correrlo

```bash
git clone --depth 1 https://github.com/moderndive/nycflights23.git data/raw/nycflights23
pip install scikit-learn pandas numpy matplotlib
jupyter notebook notebooks/02_modelado.ipynb   # ~4 min en total
```

Agregar `scikit-learn>=1.3` a `requirements.txt`.

## Importante

`src/clean_data.py` (usado por la app de Streamlit en los avances 1–2) **genera datos sintéticos**:
el retraso se calcula como `hora×1.5 + viento×1.2 − visibilidad×2 + ruido`. Por eso el viento
siempre "producía" retraso. El Avance 3 usa los datos reales de la BTS 2023 (vuelos desde JFK, LGA y EWR).
Conviene actualizar la app para que cargue estos datos antes del próximo avance.

## Resultados (prueba Oct–Dic 2023, n = 104.245)

| Métrica | Regresión logística | Gradient Boosting |
|---|---|---|
| ROC-AUC | 0,689 | **0,709** |
| AP (prioritaria) | 0,291 | **0,316** |
| Accuracy | 0,800 | 0,826 |
| Precision | 0,320 | 0,365 |
| Recall | 0,356 | 0,288 |
| Umbral (validación) | 0,27 | 0,31 |
