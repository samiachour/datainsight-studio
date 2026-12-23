import pandas as pd


def generate_insights(df: pd.DataFrame) -> list[str]:
    insights: list[str] = []
    numeric = df.select_dtypes(include="number")
    if numeric.shape[1]:
        corr = numeric.corr(numeric_only=True)
        for i, left in enumerate(corr.columns):
            for right in corr.columns[i + 1 :]:
                value = corr.loc[left, right]
                if abs(value) >= 0.7:
                    direction = "positive" if value > 0 else "negative"
                    insights.append(f"Corrélation {direction} forte entre {left} et {right} ({value:.2f}).")
        for column in numeric.columns:
            mean, std = numeric[column].mean(), numeric[column].std()
            if pd.notna(mean) and pd.notna(std) and mean:
                cv = abs(std / mean)
                if cv >= 1:
                    insights.append(f"La variable {column} présente une dispersion élevée (CV = {cv:.2f}).")
    categorical = df.select_dtypes(exclude="number")
    for column in categorical.columns:
        proportions = categorical[column].value_counts(normalize=True, dropna=True)
        if not proportions.empty and proportions.iloc[0] >= 0.8:
            insights.append(f"La modalité dominante représente plus de 80 % de {column}.")
    if not insights:
        insights.append("Aucune tendance statistique forte n'a été détectée automatiquement.")
    return insights
