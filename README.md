# DataInsight Studio

Application Streamlit pour importer, profiler, nettoyer, analyser et exporter des données Excel/CSV.

## Installation

```bash
cd datainsight-studio
python -m pip install -r requirements.txt
streamlit run app.py
```

## Fonctionnalités

- Import Excel/CSV avec détection de feuille, encodage et séparateur
- Diagnostic de qualité et valeurs manquantes
- Nettoyage interactif, gestion des doublons et des valeurs aberrantes
- Transformations de colonnes et historique d'opérations avec annulation
- Statistiques descriptives, corrélations et graphiques Plotly
- Insights statistiques locaux
- Exports Excel, CSV, HTML et PDF

## Tests

```bash
pytest -q
```
