import sys
from io import BytesIO
from pathlib import Path
from uuid import uuid4

import pandas as pd
import plotly.io as pio
import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from config import APP_TITLE
from modules.data_loader import excel_sheets, infer_types, load_csv, load_excel
from modules.data_profiling import missing_table, quality_report
from modules.data_cleaning import (
    drop_missing_columns,
    drop_missing_rows,
    fill_missing,
    remove_duplicates,
    remove_empty_rows,
    handle_outliers,
)
from modules.data_transformation import clean_text, convert_column
from modules.eda import categorical_profile, descriptive_statistics
from modules.visualization import build_chart, build_seaborn_chart
from modules.insights_generator import generate_insights
from modules.report_generator import analysis_pdf, cleaned_csv, cleaned_excel


st.set_page_config(page_title=APP_TITLE, page_icon="📊", layout="wide")


def initialize_state() -> None:
    if "df" not in st.session_state:
        st.session_state.df = None
    if "original_df" not in st.session_state:
        st.session_state.original_df = None
    if "history" not in st.session_state:
        st.session_state.history = []
    if "snapshots" not in st.session_state:
        st.session_state.snapshots = []
    if "charts" not in st.session_state:
        st.session_state.charts = []


def record_operation(result: pd.DataFrame, report: dict) -> None:
    st.session_state.snapshots.append(st.session_state.df.copy())
    st.session_state.df = result
    st.session_state.history.append(report)


def clear_loaded_upload() -> None:
    st.session_state.pop("loaded_upload_signature", None)


def page_import() -> None:
    st.header("1. Importation des données")
    uploaded_files = st.file_uploader(
        "Importer un ou plusieurs fichiers",
        type=["xlsx", "xls", "csv"],
        accept_multiple_files=True,
        key="uploaded_files",
        on_change=clear_loaded_upload,
    )
    if uploaded_files:
        selected_name = st.selectbox("Table à analyser", [f.name for f in uploaded_files])
        uploaded = next(f for f in uploaded_files if f.name == selected_name)
        if uploaded.name.lower().endswith(".csv"):
            sheet = None
        else:
            sheets = excel_sheets(uploaded)
            sheet = st.selectbox("Feuille Excel", sheets)
        upload_signature = (selected_name, uploaded.size, sheet)
        if st.session_state.get("loaded_upload_signature") != upload_signature:
            if sheet is None:
                loaded_df, details = load_csv(uploaded)
                st.session_state.upload_details = details
            else:
                loaded_df = load_excel(uploaded, sheet)
                st.session_state.upload_details = None
            st.session_state.original_df = loaded_df.copy()
            st.session_state.df = loaded_df.copy()
            st.session_state.history = []
            st.session_state.snapshots = []
            st.session_state.loaded_upload_signature = upload_signature
            st.rerun()
        details = st.session_state.get("upload_details")
        if details:
            st.caption(f"Encodage détecté: {details['encoding']} • Séparateur: {details['separator']}")
        st.success(f"{len(st.session_state.df)} lignes × {len(st.session_state.df.columns)} colonnes chargées")

    df = st.session_state.df
    if df is None:
        st.info("Chargez un fichier Excel ou CSV pour commencer.")
        return

    st.subheader("Aperçu et types")
    st.dataframe(df.head(100), use_container_width=True)
    c1, c2 = st.columns(2)
    c1.metric("Lignes", len(df))
    c2.metric("Colonnes", len(df.columns))
    for column in df.columns:
        st.session_state["_type_" + str(column)] = infer_types(df).get(str(column), "categorical")
    type_changes = {}
    for column in df.columns:
        type_changes[column] = st.selectbox(
            f"Type de {column}",
            ["Automatique", "Numeric", "Datetime", "Boolean", "String", "Category"],
            index=0,
            key=f"type_{column}",
        )
    if st.button("Appliquer les types sélectionnés"):
        result = df.copy()
        for column, target in type_changes.items():
            if target != "Automatique":
                result = convert_column(result, column, target)
        record_operation(result, {"operation": "Convert types", "parameters": str(type_changes), "affected": len(df)})
        st.success("Types appliqués.")


def page_profile() -> None:
    st.header("2. Profiling et qualité")
    df = st.session_state.df
    if df is None:
        st.info("Chargez des données depuis l'importation.")
        return
    report = quality_report(df)
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Lignes", report["rows"])
    k2.metric("Valeurs manquantes", f"{report['missing_pct']:.1f}%")
    k3.metric("Doublons", report["duplicates"])
    k4.metric("Qualité", f"{report['quality_score']:.0f}/100")
    c1, c2 = st.columns(2)
    c1.metric("Colonnes numériques", report["numeric_columns"])
    c2.metric("Colonnes catégorielles", report["categorical_columns"])
    missing = missing_table(df)
    st.subheader("Valeurs manquantes")
    st.dataframe(missing if not missing.empty else pd.DataFrame({"Message": ["Aucune valeur manquante"]}), use_container_width=True)
    st.subheader("Colonnes entièrement vides")
    empty_columns = df.columns[df.isna().all()].tolist()
    st.write(empty_columns or "Aucune")


def page_cleaning() -> None:
    st.header("3. Nettoyage et transformation")
    df = st.session_state.df
    if df is None:
        st.info("Chargez des données depuis l'importation.")
        return

    tab_missing, tab_duplicates, tab_outliers, tab_transform = st.tabs(
        ["Valeurs manquantes", "Doublons", "Aberrantes", "Transformation"]
    )
    with tab_missing:
        column = st.selectbox("Colonne", ["Toutes"] + df.columns.tolist())
        method = st.selectbox("Action", ["Supprimer les lignes", "Supprimer les colonnes", "Remplacer"])
        if method == "Supprimer les lignes" and st.button("Nettoyer les lignes"):
            result, report = (drop_missing_rows(df) if column == "Toutes" else (df.dropna(subset=[column]), {"operation": "Drop missing rows", "column": column, "affected": len(df) - len(df.dropna(subset=[column]))}))
            record_operation(result, report)
            st.success("Nettoyage effectué.")
        elif method == "Supprimer les colonnes":
            threshold = st.slider("Seuil de valeurs manquantes (%)", 1, 100, 50)
            if st.button("Supprimer les colonnes"):
                result, report = drop_missing_columns(df, threshold)
                record_operation(result, report)
                st.success("Colonnes supprimées.")
        elif method == "Remplacer":
            if column == "Toutes":
                st.warning("Sélectionnez une colonne pour remplacer ses valeurs.")
            else:
                strategy = st.selectbox("Stratégie", ["Mean", "Median", "Mode", "Constante"])
                custom = st.text_input("Valeur personnalisée", "Inconnu")
                if st.button("Remplacer les valeurs"):
                    result, report = fill_missing(df, column, strategy, custom)
                    record_operation(result, report)
                    st.success("Valeurs remplacées.")

    with tab_duplicates:
        columns = st.multiselect("Colonnes identifiant les doublons", df.columns.tolist())
        if st.button("Supprimer les doublons"):
            result, report = remove_duplicates(df, columns or None)
            record_operation(result, report)
            st.success("Doublons supprimés.")

    with tab_outliers:
        numeric_columns = df.select_dtypes(include="number").columns.tolist()
        if numeric_columns:
            column = st.selectbox("Colonne numérique", numeric_columns)
            method = st.radio("Méthode", ["IQR", "Z-score"], horizontal=True)
            threshold = st.slider("Seuil", 1.0, 4.0, 1.5, 0.1)
            action = st.selectbox("Action", ["Conserver", "Supprimer", "Plafonner"])
            if st.button("Appliquer le traitement"):
                result, report = handle_outliers(df, column, method, action, threshold)
                record_operation(result, report)
                st.success("Traitement des aberrantes effectué.")
        else:
            st.info("Aucune colonne numérique disponible.")

    with tab_transform:
        c1, c2 = st.columns(2)
        column = c1.selectbox("Colonne à transformer", df.columns.tolist())
        target = c2.selectbox("Nouvelle conversion", ["Numeric", "Datetime", "Boolean", "String", "Category"])
        if st.button("Convertir"):
            record_operation(convert_column(df, column, target), {"operation": "Convert column", "column": column, "parameters": target, "affected": len(df)})
            st.success("Colonne convertie.")

        text_columns = st.multiselect("Colonnes texte", df.select_dtypes(exclude="number").columns.tolist())
        trim = st.checkbox("Supprimer les espaces", True)
        case = st.selectbox("Casse", ["Conserver", "Majuscules", "Minuscules", "Titre"])
        if st.button("Appliquer aux textes"):
            record_operation(clean_text(df, text_columns, trim, case), {"operation": "Clean text", "column": ", ".join(text_columns), "parameters": f"trim={trim}, case={case}", "affected": len(df)})
            st.success("Texte nettoyé.")

        rename_from = st.selectbox("Renommer", df.columns.tolist(), key="rename")
        rename_to = st.text_input("Nouveau nom")
        if st.button("Renommer la colonne") and rename_to:
            result = df.rename(columns={rename_from: rename_to})
            record_operation(result, {"operation": "Rename column", "column": rename_from, "parameters": rename_to, "affected": len(df)})
            st.success("Colonne renommée.")

        to_remove = st.multiselect("Colonnes à supprimer", df.columns.tolist(), key="remove_columns")
        if st.button("Supprimer les colonnes sélectionnées") and to_remove:
            record_operation(df.drop(columns=to_remove), {"operation": "Remove columns", "column": ", ".join(to_remove), "affected": len(to_remove)})
            st.success("Colonnes supprimées.")

    st.subheader("Historique et navigation")
    h1, h2 = st.columns(2)
    if h1.button("Annuler la dernière opération") and st.session_state.snapshots:
        st.session_state.df = st.session_state.snapshots.pop()
        st.session_state.history.pop()
        st.success("Dernière opération annulée.")
    if h2.button("Revenir à l'état initial") and st.session_state.original_df is not None:
        st.session_state.df = st.session_state.original_df.copy()
        st.session_state.history = []
        st.session_state.snapshots = []
        st.success("État initial restauré.")
    st.dataframe(pd.DataFrame(st.session_state.history), use_container_width=True)


def page_eda() -> None:
    st.header("4. Analyse exploratoire")
    df = st.session_state.df
    if df is None:
        st.info("Chargez des données depuis l'importation.")
        return
    tab1, tab2, tab3 = st.tabs(["Univariée", "Bivariée", "Multivariée"])
    with tab1:
        st.subheader("Statistiques numériques")
        st.dataframe(descriptive_statistics(df), use_container_width=True)
        st.subheader("Profil catégoriel")
        st.dataframe(categorical_profile(df), use_container_width=True)
    with tab2:
        numeric = df.select_dtypes(include="number")
        if not numeric.empty:
            st.subheader("Corrélations")
            st.dataframe(numeric.corr(numeric_only=True), use_container_width=True)
            x = st.selectbox("X", numeric.columns.tolist())
            y = st.selectbox("Y", numeric.columns.tolist(), index=min(1, len(numeric.columns) - 1))
            import plotly.express as px
            st.plotly_chart(px.scatter(df, x=x, y=y), use_container_width=True)
    with tab3:
        numeric = df.select_dtypes(include="number")
        if len(numeric.columns) >= 2:
            import plotly.express as px
            st.plotly_chart(px.imshow(numeric.corr(numeric_only=True), text_auto=".2f", aspect="auto"), use_container_width=True)
        else:
            st.info("Au moins deux variables numériques sont nécessaires.")


def page_visualization() -> None:
    st.header("5. Visualisation interactive")
    df = st.session_state.df
    if df is None:
        st.info("Chargez des données depuis l'importation.")
        return
    charts = st.session_state.charts
    chart_ids = [chart["id"] for chart in charts]
    chart_labels = {
        chart["id"]: f"{index + 1}. {chart.get('title') or chart['chart_type']}"
        for index, chart in enumerate(charts)
    }
    selected_id = st.selectbox(
        "Graphique à modifier",
        ["new"] + chart_ids,
        format_func=lambda chart_id: "Créer un graphique" if chart_id == "new" else chart_labels[chart_id],
        key="visualization_selected_chart",
    )
    selected_chart = next((chart for chart in charts if chart["id"] == selected_id), None)
    editor_id = selected_id
    default_library = selected_chart.get("library", "Plotly") if selected_chart else "Plotly"
    libraries = ["Plotly", "Seaborn"]
    library = st.selectbox(
        "Bibliothèque",
        libraries,
        index=libraries.index(default_library),
        key=f"visualization_library_{editor_id}",
    )
    chart_types = (
        ["Bar", "Line", "Pie", "Donut", "Histogram", "Scatter", "Box", "Violin", "Heatmap", "Area", "Treemap"]
        if library == "Plotly"
        else ["Bar", "Line", "Histogram", "Scatter", "Box", "Violin", "Heatmap"]
    )
    default_chart_type = selected_chart.get("chart_type") if selected_chart else "Bar"
    if default_chart_type not in chart_types:
        default_chart_type = chart_types[0]
    c1, c2, c3 = st.columns(3)
    chart_type = c1.selectbox(
        "Type",
        chart_types,
        index=chart_types.index(default_chart_type),
        key=f"visualization_type_{editor_id}_{library}",
    )
    axis_options = [None] + df.columns.tolist()
    default_x = selected_chart.get("x") if selected_chart else None
    default_y = selected_chart.get("y") if selected_chart else None
    default_color = selected_chart.get("color") if selected_chart else None
    if default_x not in axis_options:
        default_x = None
    if default_y not in axis_options:
        default_y = None
    if default_color not in axis_options:
        default_color = None
    x = c1.selectbox(
        "X",
        axis_options,
        index=axis_options.index(default_x),
        key=f"visualization_x_{editor_id}",
    )
    y = c2.selectbox(
        "Y",
        axis_options,
        index=axis_options.index(default_y),
        key=f"visualization_y_{editor_id}",
    )
    c1, c2, c3 = st.columns(3)
    color = c1.selectbox(
        "Regroupement",
        axis_options,
        index=axis_options.index(default_color),
        key=f"visualization_color_{editor_id}",
    )
    aggregations = ["Count", "Sum", "Average", "Min", "Max"]
    default_aggregation = selected_chart.get("aggregation", "Count") if selected_chart else "Count"
    if default_aggregation not in aggregations:
        default_aggregation = "Count"
    aggregation = c2.selectbox(
        "Agrégation",
        aggregations,
        index=aggregations.index(default_aggregation),
        key=f"visualization_aggregation_{editor_id}",
    )
    title = c3.text_input(
        "Titre",
        value=selected_chart.get("title", "") if selected_chart else "",
        key=f"visualization_title_{editor_id}",
    )
    chart_settings = {
        "library": library,
        "chart_type": chart_type,
        "x": x,
        "y": y,
        "color": color,
        "aggregation": aggregation,
        "title": title,
    }
    if selected_chart is None:
        if st.button("Ajouter le graphique", type="primary"):
            st.session_state.charts.append({"id": uuid4().hex, **chart_settings})
            st.rerun()
    else:
        save_column, delete_column = st.columns(2)
        if save_column.button("Enregistrer les modifications", type="primary"):
            selected_chart.update(chart_settings)
            st.rerun()
        if delete_column.button("Supprimer ce graphique"):
            st.session_state.charts = [
                chart for chart in st.session_state.charts if chart["id"] != selected_id
            ]
            st.rerun()

    st.subheader("Graphiques enregistrés")
    if not st.session_state.charts:
        st.info("Créez un graphique avec les paramètres ci-dessus.")
        return

    for index, chart in enumerate(st.session_state.charts):
        chart_title = chart.get("title") or chart["chart_type"]
        st.markdown("---")
        st.subheader(chart_title)
        st.caption(f"{chart['library']} · {chart['chart_type']}")
        selected_columns = (chart["x"], chart["y"], chart["color"])
        if any(column is not None and column not in df.columns for column in selected_columns):
            st.warning("Une ou plusieurs colonnes de ce graphique ne sont plus disponibles. Modifiez-le pour continuer.")
            continue

        if chart["library"] == "Plotly":
            fig = build_chart(
                df,
                chart["chart_type"],
                chart["x"],
                chart["y"],
                chart["color"],
                chart["aggregation"],
                chart["title"],
            )
            st.plotly_chart(fig, use_container_width=True)
            st.download_button(
                "Télécharger HTML",
                fig.to_html().encode("utf-8"),
                f"graphique_{index + 1}.html",
                "text/html",
                key=f"download_html_{chart['id']}",
            )
            try:
                st.download_button(
                    "Télécharger PNG",
                    fig.to_image(format="png"),
                    f"graphique_{index + 1}.png",
                    "image/png",
                    key=f"download_png_{chart['id']}",
                )
            except Exception:
                st.caption("Export PNG indisponible: installez kaleido.")
        else:
            import matplotlib.pyplot as plt

            required_fields = {
                "Bar": chart["x"] is not None or chart["y"] is not None,
                "Line": chart["x"] is not None and chart["y"] is not None,
                "Histogram": chart["x"] is not None,
                "Scatter": chart["x"] is not None and chart["y"] is not None,
                "Box": chart["x"] is not None or chart["y"] is not None,
                "Violin": chart["x"] is not None or chart["y"] is not None,
            }
            if chart["chart_type"] in required_fields and not required_fields[chart["chart_type"]]:
                st.info("Sélectionnez les colonnes requises pour ce type de graphique.")
                continue
            fig = build_seaborn_chart(
                df,
                chart["chart_type"],
                chart["x"],
                chart["y"],
                chart["color"],
                chart["aggregation"],
                chart["title"],
            )
            st.pyplot(fig, use_container_width=True)
            png = BytesIO()
            fig.savefig(png, format="png", bbox_inches="tight")
            st.download_button(
                "Télécharger PNG",
                png.getvalue(),
                f"graphique_{index + 1}.png",
                "image/png",
                key=f"download_png_{chart['id']}",
            )
            plt.close(fig)


def page_insights() -> None:
    st.header("6. Analyse automatique")
    df = st.session_state.df
    if df is None:
        st.info("Chargez des données depuis l'importation.")
        return
    for insight in generate_insights(df):
        st.info(insight)


def page_export() -> None:
    st.header("7. Exportation")
    df = st.session_state.df
    if df is None:
        st.info("Chargez des données depuis l'importation.")
        return
    c1, c2 = st.columns(2)
    c1.download_button("Télécharger Excel nettoyé", cleaned_excel(df), "donnees_nettoyees.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    c2.download_button("Télécharger CSV nettoyé", cleaned_csv(df), "donnees_nettoyees.csv", "text/csv")
    report = quality_report(df)
    pdf = analysis_pdf(report, st.session_state.history, generate_insights(df))
    st.download_button("Télécharger rapport PDF", pdf, "rapport_datainsight.pdf", "application/pdf")
    html = f"<html><body><h1>DataInsight Studio</h1>{pd.DataFrame([report]).to_html(index=False)}</body></html>"
    st.download_button("Télécharger rapport HTML", html.encode("utf-8"), "rapport.html", "text/html")


initialize_state()
pages = [st.Page(page_import, title="Importation")]
if st.session_state.df is not None:
    pages.extend(
        [
            st.Page(page_profile, title="Profiling"),
            st.Page(page_cleaning, title="Nettoyage"),
            st.Page(page_eda, title="EDA"),
            st.Page(page_visualization, title="Visualisation"),
            st.Page(page_insights, title="Insights"),
            st.Page(page_export, title="Export"),
        ]
    )
st.navigation(pages, position="top").run()
