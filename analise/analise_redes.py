import pandas as pd


def carregar_dados():

    df_caged = pd.read_csv(
        "dados/dados_caged_redes.csv"
    )

    df_skills = pd.read_csv(
        "dados/skills_vagas_redes_1000.csv"
    )

    return df_caged, df_skills