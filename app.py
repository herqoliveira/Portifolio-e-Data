import gc
import re
import unicodedata

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from dash import Dash, html, dcc, Input, Output, ALL, ctx, no_update
from analise.analise_redes import carregar_dados


app = Dash(__name__, suppress_callback_exceptions=True)
server = app.server
app.title = "Meu Portfólio"

# =========================================================
# CARREGAMENTO E PREPARAÇÃO DOS DADOS
# =========================================================
#
# Objetivo desta seção:
# - manter apenas as colunas realmente usadas pelo dashboard;
# - evitar cópias gigantes do CAGED;
# - usar tipos compactos (category, float32, bool e uint8);
# - marcar outliers por IQR sem criar um segundo DataFrame de 500k+ linhas.
#
# Isso é importante especialmente no Render Free (512 MB de RAM).


def normalizar_nome_coluna(nome):
    """Transforma nomes de colunas em minúsculas, sem acento e com _."""
    nome = unicodedata.normalize("NFKD", str(nome))
    nome = nome.encode("ascii", "ignore").decode("utf-8").lower()
    nome = re.sub(r"[^a-z0-9]+", "_", nome)
    return nome.strip("_")


def normalizar_colunas_inplace(df):
    """Normaliza somente os nomes das colunas, sem copiar o DataFrame inteiro."""
    df.columns = [normalizar_nome_coluna(coluna) for coluna in df.columns]
    return df


def localizar_coluna(df, candidatos, obrigatoria=True):
    for candidato in candidatos:
        candidato = normalizar_nome_coluna(candidato)
        if candidato in df.columns:
            return candidato

    if obrigatoria:
        raise ValueError(
            "\nNão encontrei nenhuma das colunas esperadas:\n"
            f"{candidatos}\n\n"
            "Colunas encontradas no arquivo:\n"
            f"{df.columns.tolist()}\n"
        )
    return None


def normalizar_cbo(valor):
    """Normalização unitária, usada principalmente na base pequena de vagas."""
    if pd.isna(valor):
        return ""
    valor = str(valor).strip()
    if valor.endswith(".0"):
        valor = valor[:-2]
    return re.sub(r"[^0-9]", "", valor)


def normalizar_serie_cbo(serie):
    """Normaliza uma coluna inteira de CBO de forma vetorizada."""
    if pd.api.types.is_numeric_dtype(serie):
        numeros = pd.to_numeric(serie, errors="coerce").round().astype("Int64")
        return numeros.astype("string").fillna("")

    return (
        serie.astype("string")
        .str.strip()
        .str.replace(r"\.0$", "", regex=True)
        .str.replace(r"[^0-9]", "", regex=True)
        .fillna("")
    )


def converter_serie_salario(serie):
    """Converte a coluna salarial inteira sem apply linha a linha quando possível."""
    if pd.api.types.is_numeric_dtype(serie):
        return pd.to_numeric(serie, errors="coerce")

    texto = (
        serie.astype("string")
        .str.replace("R$", "", regex=False)
        .str.replace(" ", "", regex=False)
        .str.strip()
    )

    # Para os dados usados neste projeto, o formato esperado é brasileiro.
    # Remove pontos de milhar e troca vírgula decimal por ponto.
    texto = texto.str.replace(".", "", regex=False).str.replace(",", ".", regex=False)
    return pd.to_numeric(texto, errors="coerce")


def normalizar_uf(valor):
    if pd.isna(valor):
        return ""

    texto = unicodedata.normalize("NFKD", str(valor))
    texto = texto.encode("ascii", "ignore").decode("utf-8").upper().strip()

    mapa_estados = {
        "ACRE": "AC", "ALAGOAS": "AL", "AMAPA": "AP", "AMAZONAS": "AM",
        "BAHIA": "BA", "CEARA": "CE", "DISTRITO FEDERAL": "DF",
        "ESPIRITO SANTO": "ES", "GOIAS": "GO", "MARANHAO": "MA",
        "MATO GROSSO": "MT", "MATO GROSSO DO SUL": "MS", "MINAS GERAIS": "MG",
        "PARA": "PA", "PARAIBA": "PB", "PARANA": "PR", "PERNAMBUCO": "PE",
        "PIAUI": "PI", "RIO DE JANEIRO": "RJ", "RIO GRANDE DO NORTE": "RN",
        "RIO GRANDE DO SUL": "RS", "RONDONIA": "RO", "RORAIMA": "RR",
        "SANTA CATARINA": "SC", "SAO PAULO": "SP", "SERGIPE": "SE",
        "TOCANTINS": "TO",
    }
    return mapa_estados.get(texto, texto)


def classificar_cargo(cargo):
    """Padroniza os títulos das vagas e associa um CBO compatível."""
    if pd.isna(cargo):
        return "OUTROS", ""

    texto = str(cargo).strip().upper()

    if "GERENTE" in texto and "PROJETO" in texto:
        return "GERENTE DE PROJETOS DE TECNOLOGIA DA INFORMAÇÃO", "142520"

    if "ENGENHEIRO" in texto and "REDE" in texto:
        return "ENGENHEIRO DE REDES DE COMUNICAÇÃO", "214350"

    if "ENGENHEIRO" in texto and ("ELETRONICO" in texto or "ELETRÔNICO" in texto):
        return "ENGENHEIRO ELETRÔNICO", "214310"

    if "ADMINISTRADOR" in texto and "REDE" in texto:
        return "ADMINISTRADOR DE REDES", "212310"

    # Suporte e testes antes da regra genérica de Analista de Redes.
    if "ANALISTA" in texto and "SUPORTE" in texto:
        return "ANALISTA DE SUPORTE COMPUTACIONAL", "212420"

    if "ANALISTA" in texto and ("TESTE" in texto or "QA" in texto):
        return "ANALISTA DE TESTES DE TECNOLOGIA DA INFORMAÇÃO", "212430"

    if "ANALISTA" in texto and "REDE" in texto:
        return "ANALISTA DE REDES E DE COMUNICAÇÃO DE DADOS", "212410"

    if "NOC" in texto:
        return "ANALISTA DE REDES E DE COMUNICAÇÃO DE DADOS", "212410"

    if "ESPECIALISTA" in texto and "REDE" in texto:
        return "ANALISTA DE REDES E DE COMUNICAÇÃO DE DADOS", "212410"

    if "CONSULTOR" in texto and "REDE" in texto:
        return "ANALISTA DE REDES E DE COMUNICAÇÃO DE DADOS", "212410"

    if (("TECNICO" in texto or "TÉCNICO" in texto) and "REDE" in texto):
        return "TÉCNICO DE REDE (TELECOMUNICAÇÕES)", "313310"

    if (
        "HELPDESK" in texto
        or "HELP DESK" in texto
        or "SERVICE DESK" in texto
        or (("TECNICO" in texto or "TÉCNICO" in texto) and "SUPORTE" in texto)
    ):
        return "TÉCNICO DE SUPORTE AO USUÁRIO DE TI", "317210"

    return texto, ""


# =========================================================
# MAPAS E COLUNAS DA ANÁLISE
# =========================================================

MAPA_CBO_PROFISSAO = {
    "212310": "ADMINISTRADOR DE REDES",
    "212410": "ANALISTA DE REDES E DE COMUNICAÇÃO DE DADOS",
    "214350": "ENGENHEIRO DE REDES DE COMUNICAÇÃO",
    "313310": "TÉCNICO DE REDE (TELECOMUNICAÇÕES)",
    "212420": "ANALISTA DE SUPORTE COMPUTACIONAL",
    "317210": "TÉCNICO DE SUPORTE AO USUÁRIO DE TI",
    "212430": "ANALISTA DE TESTES DE TECNOLOGIA DA INFORMAÇÃO",
    "142520": "GERENTE DE PROJETOS DE TECNOLOGIA DA INFORMAÇÃO",
    "214310": "ENGENHEIRO ELETRÔNICO",
}

COLUNAS_CERTIFICACOES = ["ccna", "ccnp", "fortinet", "itil", "devnet"]
COLUNAS_SKILLS = [
    "cisco", "aruba", "huawei", "tcp_ip", "bgp", "ospf", "mpls", "vpn",
    "sdwan", "python", "ansible", "api", "zabbix", "grafana", "cloud",
    "aws", "azure", "gcp", "ingles", "formacao_superior",
]


# =========================================================
# CARREGA OS CSVs
# =========================================================

df_caged, df_skills = carregar_dados()
normalizar_colunas_inplace(df_caged)
normalizar_colunas_inplace(df_skills)

COL_CBO_CAGED = localizar_coluna(df_caged, ["cbo", "cbo_2002", "cbo2002", "codigo_cbo"])
COL_UF_CAGED = localizar_coluna(df_caged, ["uf", "estado", "sigla_uf"])
COL_SALARIO_CAGED = localizar_coluna(
    df_caged,
    ["salario", "salario_mensal", "remuneracao", "remuneracao_media", "vl_remun_media_nom"],
)
COL_CARGO_SKILLS = localizar_coluna(df_skills, ["cargo", "profissao", "ocupacao", "titulo_vaga"])
COL_UF_SKILLS = localizar_coluna(df_skills, ["estado", "uf", "sigla_uf"])


# =========================================================
# PREPARA CAGED DE FORMA COMPACTA
# =========================================================

# CBO em formato textual padronizado.
df_caged["_cbo"] = normalizar_serie_cbo(df_caged[COL_CBO_CAGED])

# O CAGED já usa siglas na base atual; esta operação é vetorizada.
df_caged["_uf"] = (
    df_caged[COL_UF_CAGED]
    .astype("string")
    .str.upper()
    .str.strip()
    .fillna("")
)

# Salário em número.
df_caged["_salario"] = converter_serie_salario(df_caged[COL_SALARIO_CAGED])

# Nome da profissão pelo CBO. Códigos ainda não mapeados continuam visíveis,
# em vez de serem descartados.
profissoes_mapeadas = df_caged["_cbo"].map(MAPA_CBO_PROFISSAO)
mascara_cbo_sem_nome = profissoes_mapeadas.isna()

if mascara_cbo_sem_nome.any():
    fallback_profissao = (
        "CBO "
        + df_caged.loc[mascara_cbo_sem_nome, "_cbo"].astype("string")
    )
    profissoes_mapeadas.loc[mascara_cbo_sem_nome] = fallback_profissao
else:
    # Objeto pequeno apenas para manter o del posterior simples e seguro.
    fallback_profissao = None

df_caged["_profissao"] = profissoes_mapeadas

# Descarta somente linhas realmente inválidas.
mascara_valida = (
    df_caged["_cbo"].ne("")
    & df_caged["_salario"].notna()
    & df_caged["_salario"].gt(0)
)
df_caged = df_caged.loc[
    mascara_valida,
    ["_profissao", "_cbo", "_uf", "_salario"],
].copy()

# Os temporários abaixo ainda apontam para estruturas grandes.
# Apagá-los aqui permite que a memória da base original seja liberada.
del profissoes_mapeadas, fallback_profissao, mascara_cbo_sem_nome, mascara_valida
gc.collect()

# Tipos compactos: uma redução grande de RAM em relação a strings object.
df_caged["_profissao"] = df_caged["_profissao"].astype("category")
df_caged["_cbo"] = df_caged["_cbo"].astype("category")
df_caged["_uf"] = df_caged["_uf"].astype("category")
df_caged["_salario"] = pd.to_numeric(df_caged["_salario"], errors="coerce").astype("float32")
df_caged.reset_index(drop=True, inplace=True)


# =========================================================
# MARCA OUTLIERS POR IQR SEM DUPLICAR O DATAFRAME
# =========================================================

def calcular_mascara_salario_valido_iqr(df):
    """Retorna bool por linha. Frequência usa todos; salários usam True."""
    if df.empty:
        return np.zeros(0, dtype=bool)

    salarios = df["_salario"].to_numpy(dtype=np.float32, copy=False)
    codigos_profissao = df["_profissao"].cat.codes.to_numpy(copy=False)
    valido = np.ones(len(df), dtype=bool)

    for codigo in np.unique(codigos_profissao):
        if codigo < 0:
            continue

        pertence = codigos_profissao == codigo
        valores = salarios[pertence]

        # Não é prudente classificar outlier com amostras muito pequenas.
        if valores.size < 4:
            continue

        q1, q3 = np.quantile(valores, [0.25, 0.75])
        iqr = q3 - q1

        if not np.isfinite(iqr) or iqr <= 0:
            continue

        limite_inferior = max(0.0, float(q1 - 1.5 * iqr))
        limite_superior = float(q3 + 1.5 * iqr)
        valido[pertence] = (
            (valores >= limite_inferior)
            & (valores <= limite_superior)
        )

    return valido


df_caged["_salario_valido"] = calcular_mascara_salario_valido_iqr(df_caged)


# =========================================================
# PREPARA VAGAS / SKILLS
# =========================================================

classificacao_cargos = df_skills[COL_CARGO_SKILLS].apply(classificar_cargo)
df_skills["_profissao"] = classificacao_cargos.apply(lambda item: item[0])
df_skills["_cbo"] = classificacao_cargos.apply(lambda item: item[1])
df_skills["_uf"] = df_skills[COL_UF_SKILLS].apply(normalizar_uf)
del classificacao_cargos

# Converte requisitos para 0/1 já no carregamento. Depois o callback só soma.
def valor_foi_mencionado(valor):
    if pd.isna(valor):
        return 0
    if isinstance(valor, (int, float, np.integer, np.floating)):
        return int(float(valor) > 0)

    texto = str(valor).strip().lower()
    if texto in {"", "0", "0.0", "nao", "não", "false", "none", "nan", "n/a"}:
        return 0
    return 1


for coluna in COLUNAS_SKILLS + COLUNAS_CERTIFICACOES:
    if coluna in df_skills.columns:
        df_skills[coluna] = df_skills[coluna].map(valor_foi_mencionado).astype("uint8")

colunas_vagas_usadas = ["_profissao", "_cbo", "_uf"] + [
    coluna
    for coluna in COLUNAS_SKILLS + COLUNAS_CERTIFICACOES
    if coluna in df_skills.columns
]
df_skills = df_skills.loc[:, colunas_vagas_usadas].copy()
df_skills["_profissao"] = df_skills["_profissao"].astype("category")
df_skills["_cbo"] = df_skills["_cbo"].astype("category")
df_skills["_uf"] = df_skills["_uf"].astype("category")
df_skills.reset_index(drop=True, inplace=True)

# Força a coleta de objetos temporários antes de o servidor começar a atender.
gc.collect()


# =========================================================
# OPÇÕES DOS FILTROS (CALCULADAS UMA VEZ)
# =========================================================

OPCOES_PROFISSAO = [
    {"label": str(valor).title(), "value": str(valor)}
    for valor in sorted(df_caged["_profissao"].cat.categories.tolist())
]
OPCOES_CBO = [
    {"label": str(valor), "value": str(valor)}
    for valor in sorted(df_caged["_cbo"].cat.categories.tolist())
    if str(valor)
]
OPCOES_UF = [
    {"label": str(valor), "value": str(valor)}
    for valor in sorted(df_caged["_uf"].cat.categories.tolist())
    if str(valor)
]


# =========================================================
# FUNÇÕES AUXILIARES DO DASHBOARD
# =========================================================

def formatar_moeda(valor):
    if pd.isna(valor):
        return "—"
    texto = f"{float(valor):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {texto}"


def figura_vazia(mensagem):
    fig = go.Figure()
    fig.add_annotation(
        text=mensagem,
        x=0.5,
        y=0.5,
        xref="paper",
        yref="paper",
        showarrow=False,
        font=dict(size=14, color="#666666"),
    )
    fig.update_layout(
        paper_bgcolor="#ffffff",
        plot_bgcolor="#ffffff",
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
        margin=dict(l=20, r=20, t=20, b=20),
    )
    return fig


def aplicar_tema_figura(fig):
    fig.update_layout(
        paper_bgcolor="#ffffff",
        plot_bgcolor="#ffffff",
        font=dict(family="Inter, Arial, sans-serif", color="#111111"),
        margin=dict(l=45, r=25, t=30, b=60),
        hoverlabel=dict(bgcolor="#111111", font_color="#ffffff", bordercolor="#111111"),
        showlegend=False,
    )
    fig.update_xaxes(gridcolor="#eeeeee", linecolor="#111111", tickfont=dict(size=11))
    fig.update_yaxes(gridcolor="#eeeeee", linecolor="#111111", tickfont=dict(size=11))
    return fig


def construir_mascara(df, profissao=None, cbo=None, uf=None):
    """Cria uma máscara booleana sem copiar o DataFrame inteiro."""
    mascara = np.ones(len(df), dtype=bool)

    for coluna, valor in (("_profissao", profissao), ("_cbo", cbo), ("_uf", uf)):
        if valor is None or valor == "" or valor == []:
            continue
        valores = valor if isinstance(valor, list) else [valor]
        mascara &= df[coluna].isin(valores).to_numpy(copy=False)

    return mascara


def contar_colunas_binarias(dataframe, colunas, limite=12):
    resultados = []

    for coluna in colunas:
        if coluna not in dataframe.columns:
            continue
        resultados.append({
            "item": coluna.upper().replace("_", " "),
            "frequencia": int(dataframe[coluna].sum()),
        })

    if not resultados:
        return pd.DataFrame(columns=["item", "frequencia"])

    return (
        pd.DataFrame(resultados)
        .sort_values("frequencia", ascending=False)
        .head(limite)
    )


# =========================================================
# DIAGNÓSTICO LEVE DE MEMÓRIA
# =========================================================

memoria_caged = df_caged.memory_usage(deep=True).sum() / (1024 ** 2)
memoria_skills = df_skills.memory_usage(deep=True).sum() / (1024 ** 2)
outliers_removidos = int((~df_caged["_salario_valido"]).sum())

print("\n==========================================")
print("DADOS DO DASHBOARD")
print("==========================================")
print(f"Registros CAGED: {len(df_caged):,}")
print(f"CAGED em memória: {memoria_caged:.2f} MB")
print(f"Vagas em memória: {memoria_skills:.2f} MB")
print(f"CBOs encontrados: {df_caged['_cbo'].nunique()}")
print(f"Profissões encontradas: {df_caged['_profissao'].nunique()}")
print(f"Outliers salariais marcados por IQR: {outliers_removidos:,}")
print("==========================================\n")

# =========================================================
# SIDEBAR
# =========================================================

sidebar = html.Aside(

    className="sidebar",

    children=[

        html.Div(
            className="logo-area",
            children=[
                html.Div("</ Henrique >", className="logo-box"),
            ]
        ),

        html.Nav(

            className="navigation",

            children=[

                html.Button(
                    [
                        html.Span(className="menu-icon"),
                        html.Span("QUEM SOU EU")
                    ],
                    id="btn-sobre",
                    className="nav-button active"
                ),

                html.Button(
                    [
                        html.Span(className="menu-icon"),
                        html.Span("QUALIFICAÇÕES")
                    ],
                    id="btn-qualificacoes",
                    className="nav-button"
                ),

                html.Button(
                    [
                        html.Span(className="menu-icon"),
                        html.Span("PROJETOS")
                    ],
                    id="btn-skills",
                    className="nav-button"
                ),

                html.Button(
                    [
                        html.Span(className="menu-icon"),
                        html.Span("ANÁLISE DE DADOS")
                    ],
                    id="btn-dashboard",
                    className="nav-button"
                ),
            ]
        ),

        html.Div(
            className="sidebar-footer",
            children=[
                "PORTFÓLIO • 2026"
            ]
        )
    ]
)


# =========================================================
# PÁGINA - QUEM SOU EU
# =========================================================

sobre = html.Div(

    className="page-content",

    children=[

        html.Section(

            className="hero",

            children=[

                html.Div(
                    className="profile-photo",
                ),

                html.Div(

                    className="hero-text",

                    children=[

                        html.P(
                            "SOFTWARE ENGINEERING",
                            className="eyebrow"
                        ),

                        html.H1(
                            [
                                "Olá, eu sou ",
                                html.Span(
                                    "Henrique.",
                                    className="highlight"
                                )
                            ]
                        ),

                        html.P(
                            """
                            Estudante de Engenharia de Software e professor particular de matemática,
                            interessado em desenvolvimento de sistemas, redes de computadores e
                            ciência de dados.
                            """,
                            className="section-description"
                        ),

                        html.Div(

                            className="social-buttons",

                            children=[

                                html.A(
                                    "GITHUB ↗",
                                    href="https://github.com/herqoliveira",
                                    className="social-button"
                                ),

                                html.A(
                                    "LINKEDIN ↗",
                                    href="https://www.linkedin.com/in/henrique-de-oliveira-gomes-a34891300/",
                                    className="social-button outline"
                                )

                            ]
                        )
                    ]
                )
            ]
        ),


        html.Div(className="section-line"),


        html.Section(

            className="qualification-preview",

            children=[

                html.Div(

                    children=[

                        html.P(
                            "01 / PERFIL",
                            className="section-number"
                        ),

                        html.H2("Um pouco sobre mim"),

                        html.P(
                            """
                            Me chamo Henrique de Oliveira Gomes, sou estudante de Engenharia de Software na FIAP, formado em 
                            técnico em Desenvolvimento de Sistemas na ETEC Basilides de Godoy, técnico em Manutenção e Suporte
                            de Computadores no SENAC, concluinte de Inglês e Matemática pelo Kumon.
                            """,
                            className="section-description"
                        ),
                        html.P(
                            """
                            Ao longo dos anos, com o conhecimento que acumulei e vivenciei, comecei a dar aulas particulares de matemática, 
                            ação essa que se deve à experiência que absorvi ao trabalhar no Kumon por quase 2 anos.
                            """,
                            className="section-description"
                        ),
                        html.P(
                            """
                            Dedicar minha vida ao estudo matemático por cerca de 4 anos me induziu a desenvolver um pensamento cartesiano 
                            que me ajudou muito em todas as minhas formações, me ajudando a abrir o horizonte de contatos e me permitindo à 
                            atuar em diferentes tipos de projetos.
                            """,
                            className="section-description"
                        )
                    ]
                ),

                html.Div(
                    className="color-block"
                )
            ]
        )
    ]
)

# =========================================================
# DADOS DAS QUALIFICAÇÕES
# =========================================================

QUALIFICACOES = [
     {
        "titulo": "Engenharia de Software FIAP",
        "data": "4º Semestre atualmente",
        "imagem": "imgs/fiap.png",

        "resumo": (
            "Graduação voltada ao desenvolvimento de software, "
            "arquitetura de sistemas e tecnologia."
        ),

        "descricao": (
            "Graduação em Engenharia de Software. "
            "Durante o curso desenvolvo conhecimentos relacionados "
            "a desenvolvimento web, banco de dados, engenharia de software, "
            "arquitetura de sistemas, inteligência artificial, análise de dados e redes de computadores."
        ),

        "tipo": "FORMAÇÃO ACADÊMICA",
    },

    {
        "titulo": "Técnico em Desenvolvimento de Sistemas",
        "data": "2023 — 2024",

        "imagem": "imgs/basilides.webp",

        "resumo": (
            "Estudos voltados ao desenvolvimentos de sistemas web e aplicativos."

        ),

        "descricao": (
            "Curso voltado à programação onde aprendi diversas linguagens como PHP, HTML, CSS, JavaScript, Java, XML... alguns "
            "frameworks como ASPNET CORE e ASPNET MVC. Além de realizar diversos projetos em grupo, aprendendo como organizar um "
            "projeto em equipe até a conclusão do TCC, que foi apresentado por todos do grupo."
        ),

        "tipo": "TECNOLOGIA",
        "certificado": "imgs/certificado-etc.jpeg",
    },

    {
        "titulo": "Técnico em Manutenção e Suporte de Computadores",
        "data": "2024 — 2025",

        "imagem": "imgs/senac.jpg",

        "resumo": (
            "Curso voltado aos ensinamentos básicos de Hardware e estudos avançados de Redes de Computadores e Gestão de Projeto."
        ),

        "descricao": (
            "Curso divido em 3 módulos. O primeiro envolve noções de hardware para montagem e manutenção de computadores e de diferentes sistemas operacionais. "
            "O Segundo módulo refere-se ao conhecimentos de Redes de Computadores, apredendo com equipamentos reais e simuladores da Cisco, criação de diversos projetos "
            "trabalhados em cada detalhe, envolvendo IPv4, Switchs, Firewalls, Roteadores e configurações em terminais de cada dispositivo, além disso, aprendemos como "
            "configurar servidores Windows e Linux. O terceiro e último módulo envolvia Gestão de Projetos de TI, envolvendo normas, orçamentos, organização "
            "e trabalho em grupo, também desenvolvendo projetos de TELECOM, esquematizando fluxos de telecominações e estruturando projetos usando VOIP, PABX e telefonia fixa."
        ),

        "tipo": "TECNOLOGIA",

        "certificado": "imgs/certificado-senac.jpeg",
    },

    {
        "titulo": "Kumon Inglês",
        "data": "2022 — 2025",

        "imagem": "imgs/kumon.png",

        "resumo": (
            "Curso de capacitação em Inglês, do básico ao avançado."
        ),

        "descricao": (
            "Escola na qual conclui o curso de Inglês, e fiz todos os estágios do curso de matemática, além de ter trabalhado por quase dois anos como Auxiliar."
        ),

        "tipo": "Linguagem e Matemática",
        "certificado": "imgs/certificado-kumon.jpeg",
    },
]

def criar_card_qualificacao(qualificacao, index):

    return html.Div(

        id={
            "type": "qualification-card",
            "index": index
        },

        n_clicks=0,

        className="qualification-project-card",

        children=[

            # IMAGEM
            html.Div(

                className="qualification-card-image",

                style={
                    "backgroundImage": (
                        f"url('{app.get_asset_url(qualificacao['imagem'])}')"
                    )
                },

                children=[

                    html.Div(
                        qualificacao["tipo"],
                        className="qualification-card-tag"
                    )

                ]
            ),


            # CONTEÚDO
            html.Div(

                className="qualification-card-content",

                children=[

                    html.H3(
                        qualificacao["titulo"]
                    ),

                    html.P(
                        qualificacao["resumo"],
                        className="qualification-card-summary"
                    ),

                    html.Div(

                        className="qualification-card-footer",

                        children=[

                            html.Span(
                                "VER MAIS  ↗",
                                className="qualification-card-more"
                            ),

                            html.Span(
                                qualificacao["data"],
                                className="qualification-card-date"
                            )

                        ]
                    )

                ]
            )

        ]
    )

# =========================================================
# PÁGINA - QUALIFICAÇÕES
# =========================================================

qualificacoes = html.Div(

    className="page-content",

    children=[

        html.P(
            "02 / QUALIFICAÇÕES",
            className="eyebrow"
        ),

        html.H1("Minha formação."),

        html.P(
            """
            Formação acadêmica, cursos, experiências e conhecimentos
            que fazem parte da minha trajetória profissional.
            """,
            className="page-intro"
        ),

        html.Div(

            className="qualification-cards-grid",

            children=[

                criar_card_qualificacao(qualificacao, index)

                for index, qualificacao
                in enumerate(QUALIFICACOES)

            ]
        )

    ]
)
# =========================================================
# DADOS DAS SKILLS
# =========================================================


SKILLS = [
    {
        "titulo": "Site Livraria Prisma",

        "categoria": "TCC",

        "imagem": "imgs/livraria-prisma.jpg",

        "resumo": (
            "Desenvolvida durante o TCC do curso de Desenvolvimento de Sistemas da ETEC Prof. Basilides de Godoy, "
            "a Prisma se trata de uma empresa ficticia com a necessidade de um site (desenvolvido em asp.net) para catalogar e vender seus livros."
        ),

        "descricao": (
            "A proposta do projeto foi atender uma livraria ficcional chamada de Prisma com a sua necessidade "
            "de um site para vender seus produtos de forma online. O site foi desenvolvido inteiramente em html, "
            "css, js e c#, e utilizando a ferramenta MVC, conseguimos otimizar e organizar o projeto."
            "Entre as diversas funcionalidades construídas para atender a proposta podemos encontrar a integração com "
            "um banco de dados editável em MySQL, que possibilitou explorarmos o sistema de carrinho, de compras e cadastros."

        ),

        "imagens": [
            "imgs/livraria1.png",
            "imgs/livraria2.png",
            "imgs/livraria3.png"
        ],

        "links": [
            {
                "texto": "GITHUB",
                "url": "https://github.com/m-zanqueta/prisma_site"
            },
            {
                "texto": "LINKEDIN",
                "url": "https://lnkd.in/p/dPWbkhBe"
            }
        ]
    },

    {
        "titulo": "Maya 3D - SkyPost",

        "categoria": "3D",

        "imagem": "imgs/3d.png",

        "resumo": (
            "Modelagem 3D do projeto SkyPost desenvolvido na Global Solution no primeiro semestre de 2026, consultas e integração de aplicações."
        ),

        "descricao": (
            "Conhecimentos em modelagem de dados, SQL e integração de "
            "aplicações com bancos relacionais. Experiência com PostgreSQL "
            "e outros sistemas de gerenciamento de banco de dados."
        ),

        "imagens": [
            "imgs/maya-img.jpeg",
            "imgs/maya-img-1.jpeg",
            "imgs/maya-img-2.jpeg"
        ],

        "links": []
    },


    {
        "titulo": "CineBox",

        "categoria": "AI",

        "imagem": "imgs/cinebox.png",

        "resumo": (
            "Catálogos de filmes em streaming."
        ),

        "descricao": (
            "O CineBox é uma aplicação web desenvolvida com React + Vite que exibe um catálogo de filmes consumindo uma API mockada em JSON. O usuário pode visualizar título, capa, ano, gênero, descrição, duração e avaliações, tudo em uma interface leve e responsiva."
        ),

        "imagens": [
            "imgs/cine-box-1.jpeg",
            "imgs/cine-box-2.jpeg"
        ],

        "links": [
            {
                "texto": "VER REPOSITÓRIO",
                "url": "https://github.com/1IMperaDOR0/cinebox.github.io"
            },
            {
                "texto": "Site do projeto",
                "url": "https://1imperador0.github.io/cinebox.github.io/"
            }
        ]
    },

    {
        "titulo": "Projeto Integrador",

        "categoria": "Conclusão de Curso",

        "imagem": "imgs/senac-capa.png",

        "resumo": (
            "Modelagem, consultas e integração de aplicações "
            "com bancos de dados relacionais."
        ),

        "descricao": (
            "O Senac divide sua grade curricular em 3 qualificações profissionais, e no final de cada uma delas a gente desenvolve uma empresa que utiliza das tecnologias que aprendemos ao longo da qualificação. A minha empresa criada foi a Livraria Quartzo, que usei ao longo das qualificações. Nela, desenvolvemos toda a arquitetura de Redes de Computadores, contagem de IPs, utilização de protocolos, entroncamento entre os 5 switchs para comunicação entre as VLANs, sistema de monitoramento com Zabbix, SLA com sistema próprio, implantação de roteador e firewall. Desenvolvemos também toda a arquitetura de telefonia para ramal e VOIP, além de termos desenvolvido uma planta baixa para cada uma das arquitetura junto de uma planta baixa de elétrica."
        ),

        "imagens": [
            "imgs/pi.jpeg"
        ],

        "links": [
        ]
    },

    {
        "titulo": "Melodia - Viva a Música",

        "categoria": "DATABASE",

        "imagem": "imgs/melodia.png",

        "resumo": (
            "Modelagem, consultas e integração de aplicações "
            "com bancos de dados relacionais."
        ),

        "descricao": (
            "A melodia é uma plataforma digital de música que conecta artistas e ouvintes, oferecendo playlists exclusivas, descoberta de novos talentos e experiências sonoras únicas. O objetivo é criar um espaço vibrante para quem deseja explorar novos estilos, acompanhar turnês, participar de eventos e construir uma jornada musical personalizada."
        ),

        "imagens": [
            "imgs/melodia-1.jpeg",
            "imgs/melodia-2.jpeg"
        ],

        "links": [
            {
                "texto": "Ver Repositório",
                "url": "https://github.com/1IMperaDOR0/melodia.github.io"
            },
            {
                "texto": "Site do Projeto",
                "url": "https://1imperador0.github.io/melodia.github.io/"
            }
        ]
    },

    {
        "titulo": "Enamed - Das fardas às renomadas",

        "categoria": "DATA SCIENCE",

        "imagem": "imgs/enamed-capa.jpeg",

        "resumo": (
            "O trabalho analisa os resultados do ENAMED 2025, identificando diferenças de desempenho entre instituições e regiões do Brasil."
        ),

        "descricao": (
            "A apresentação explora dados de proficiência, comparando faculdades públicas e privadas e destacando as instituições com melhores e piores resultados. Também aponta fatores relacionados ao desempenho, como infraestrutura, corpo docente, currículo, pesquisa e preparação dos alunos."

        ),

        "imagens": [
            "imgs/enamed-1.jpeg",
            "imgs/enamed-2.jpeg"
        ],

        "links": [
            {
                "texto": "Ver Apresentação",
                "url": "https://canva.link/fmtxm4t279bun4y"
            }
        ]
    },

    {
        "titulo": "Construção Civil",

        "categoria": "DATA SCIENCE",

        "imagem": "imgs/c-civil-capa.jpeg",

        "resumo": (
            "projeto consistiu no desenvolvimento de uma aplicação em Streamlit para realizar uma análise comparativa de cinco obras distintas, utilizando dados relacionados às suas avaliações."
        ),

        "descricao": (
            "O projeto teve como objetivo analisar e comparar as avaliações de cinco obras diferentes por meio de técnicas de análise de dados e visualização gráfica. "
            "Para isso, foi desenvolvida uma aplicação interativa utilizando Python e Streamlit, permitindo apresentar os resultados de maneira organizada, visual e de fácil interpretação. A análise foi baseada principalmente na utilização de Boxplots, gráficos que possibilitam observar a distribuição das avaliações de cada obra."        ),

        "imagens": [
            "imgs/c-civil-1.jpeg",
            "imgs/c-civil-2.jpeg",
            "imgs/c-civil-3.jpeg",
            "imgs/c-civil-4.jpeg"
        ],

        "links": [
            {
                "texto": "Ver Apresentação",
                "url": "https://canva.link/j3q3c37qhs9ju2v"
            }
        ]
    },
]

def criar_skill_card(skill, index):

    return html.Div(

        id={
            "type": "skill-card",
            "index": index
        },

        n_clicks=0,

        className="skill-project-card",

        children=[

            html.Div(

                className="skill-card-image",

                style={
                    "backgroundImage": (
                        f"url('{app.get_asset_url(skill['imagem'])}')"
                    )
                },

                children=[

                    html.Div(
                        skill["categoria"],
                        className="skill-card-tag"
                    )

                ]
            ),


            html.Div(

                className="skill-card-content",

                children=[

                    html.H3(
                        skill["titulo"]
                    ),

                    html.P(
                        skill["resumo"],
                        className="skill-card-summary"
                    ),

                    html.Div(

                        className="skill-card-footer",

                        children=[

                            html.Span(
                                "VER MAIS  ↗",
                                className="skill-card-more"
                            )

                        ]
                    )

                ]
            )

        ]

    )


# =========================================================
# PÁGINA - SKILLS
# =========================================================

skills = html.Div(

    className="page-content",

    children=[

        html.P(
            "03 / SKILLS",
            className="eyebrow"
        ),

        html.H1(
            "Tecnologias que utilizo."
        ),

        html.P(
            """
            Linguagens, frameworks, ferramentas e tecnologias que fazem
            parte dos projetos que desenvolvo. Selecione um card para
            visualizar exemplos e mais informações.
            """,
            className="page-intro"
        ),

        html.Div(

            className="skill-cards-grid",

            children=[

                criar_skill_card(skill, index)

                for index, skill in enumerate(SKILLS)

            ]
        )

    ]
)


# =========================================================
# PÁGINA - DASHBOARD
# =========================================================

dashboard = html.Div(

    className="page-content",

    children=[

        # =====================================================
        # CABEÇALHO
        # =====================================================

        html.P(
            "04 / DATA SCIENCE",
            className="eyebrow"
        ),

        html.H1(
            "Mercado de Redes."
        ),

        html.P(
            """
            Análise do mercado de trabalho de profissionais de
            Redes de Computadores no Brasil, considerando frequência
            das profissões, remuneração média, dispersão salarial,
            distribuição regional e competências requisitadas.
            """,
            className="page-intro"
        ),


        # =====================================================
        # FILTROS
        # =====================================================

        html.Div(

            className="dashboard-filters",

            children=[

                # PROFISSÃO
                html.Div(

                    className="filter-box",

                    children=[

                        html.Label(
                            "PROFISSÃO"
                        ),

                        dcc.Dropdown(
                            id="filtro-profissao",
                            options=[],
                            value=None,
                            placeholder="Todas as profissões",
                            clearable=True
                        )

                    ]
                ),


                # CBO
                html.Div(

                    className="filter-box",

                    children=[

                        html.Label(
                            "CBO"
                        ),

                        dcc.Dropdown(
                            id="filtro-cbo",
                            options=[],
                            value=None,
                            placeholder="Todos os CBOs",
                            clearable=True
                        )

                    ]
                ),


                # UF
                html.Div(

                    className="filter-box",

                    children=[

                        html.Label(
                            "ESTADO / UF"
                        ),

                        dcc.Dropdown(
                            id="filtro-uf",
                            options=[],
                            value=None,
                            placeholder="Todos os estados",
                            clearable=True
                        )

                    ]
                )

            ]
        ),


        # =====================================================
        # INDICADORES PRINCIPAIS
        # =====================================================

        html.Div(

            className="metrics dashboard-metrics",

            children=[

                # QUANTIDADE
                html.Div(

                    className="metric-card",

                    children=[

                        html.P(
                            "REGISTROS"
                        ),

                        html.H2(
                            id="kpi-profissionais",
                            children="—"
                        ),

                        html.Span(
                            "profissionais analisados",
                            className="metric-description"
                        )

                    ]
                ),


                # SALÁRIO MÉDIO
                html.Div(

                    className="metric-card green",

                    children=[

                        html.P(
                            "SALÁRIO MÉDIO"
                        ),

                        html.H2(
                            id="kpi-salario",
                            children="R$ —"
                        ),

                        html.Span(
                            "remuneração média",
                            className="metric-description"
                        )

                    ]
                ),


                # DESVIO PADRÃO
                html.Div(

                    className="metric-card blue",

                    children=[

                        html.P(
                            "DESVIO PADRÃO"
                        ),

                        html.H2(
                            id="kpi-desvio",
                            children="R$ —"
                        ),

                        html.Span(
                            "dispersão salarial",
                            className="metric-description"
                        )

                    ]
                ),


                # PROFISSÕES
                html.Div(

                    className="metric-card",

                    children=[

                        html.P(
                            "PROFISSÕES"
                        ),

                        html.H2(
                            id="kpi-profissoes",
                            children="—"
                        ),

                        html.Span(
                            "cargos encontrados",
                            className="metric-description"
                        )

                    ]
                )

            ]
        ),


        # =====================================================
        # SEÇÃO 01
        # MERCADO
        # =====================================================

        html.Div(
            className="dashboard-section-header",
            children=[

                html.P(
                    "01 / MERCADO",
                    className="section-number"
                ),

                html.H2(
                    "Quais profissionais aparecem com maior frequência?"
                )

            ]
        ),

 # =====================================================
        # METODOLOGIA
        # =====================================================

        html.Div(
            className="methodology-card",
            children=[

                html.P(
                    "METODOLOGIA",
                    className="section-number"
                ),

                html.H2(
                    "Como os dados foram analisados?"
                ),

                html.P(
                    """
                    A análise utiliza duas fontes de dados complementares.
                    A base do CAGED é utilizada para estudar a frequência
                    das ocupações, remuneração e distribuição regional dos
                    profissionais. A base de vagas é utilizada para analisar
                    competências técnicas e certificações demandadas pelo
                    mercado.
                    """,
                    className="methodology-text"
                ),

                html.P(
                    """
                    Para permitir a comparação entre as duas estruturas,
                    cargos, códigos CBO e Unidades Federativas foram
                    padronizados. Dessa forma, os dados podem ser relacionados
                    pelas dimensões profissão, CBO e UF sem alterar a
                    interpretação original de cada fonte.
                    """,
                    className="methodology-text"
                ),

                html.P(
                    """
                    Na análise salarial, valores extremos são identificados
                    pelo método do intervalo interquartil (IQR). A frequência
                    das profissões considera todos os registros válidos,
                    enquanto média, desvio-padrão e visualizações salariais
                    utilizam o conjunto tratado. Essa separação reduz a
                    influência de outliers sem distorcer a representação da
                    frequência das ocupações.
                    """,
                    className="methodology-text"
                )

            ]
        ),


        # =====================================================
        # PRIMEIRA LINHA DE GRÁFICOS
        # =====================================================

        html.Div(

            className="dashboard-grid",

            children=[

                # FREQUÊNCIA DAS PROFISSÕES
                html.Div(

                    className="chart-card",

                    children=[

                        html.Div(

                            className="chart-header",

                            children=[

                                html.P(
                                    "DISTRIBUIÇÃO"
                                ),

                                html.H3(
                                    "Frequência das profissões"
                                )

                            ]
                        ),

                        dcc.Loading(

                            type="circle",

                            children=[

                                dcc.Graph(
                                    id="grafico-frequencia",

                                    config={
                                        "displayModeBar": False,
                                        "responsive": True
                                    },

                                    style={
                                        "height": "380px"
                                    }
                                )

                            ]
                        ),

                        html.P(
                            """
                            Este gráfico apresenta a frequência das profissões
                            presentes na base do CAGED. O gráfico de barras foi
                            escolhido porque profissão é uma variável categórica,
                            permitindo comparar diretamente a quantidade de
                            registros entre as ocupações. Todos os registros
                            válidos são considerados nesta contagem, pois valores
                            salariais extremos não alteram a classificação
                            profissional do trabalhador.
                            """,
                            className="analysis-note"
                        )

                    ]
                ),


                # SALÁRIO MÉDIO POR PROFISSÃO
                html.Div(

                    className="chart-card",

                    children=[

                        html.Div(

                            className="chart-header",

                            children=[

                                html.P(
                                    "REMUNERAÇÃO"
                                ),

                                html.H3(
                                    "Salário médio ± desvio padrão"
                                )

                            ]
                        ),

                        dcc.Loading(

                            type="circle",

                            children=[

                                dcc.Graph(
                                    id="grafico-salario-profissao",

                                    config={
                                        "displayModeBar": False,
                                        "responsive": True
                                    },

                                    style={
                                        "height": "380px"
                                    }
                                )

                            ]
                        ),

                        html.P(
                            """
                            A remuneração de cada profissão é representada pela
                            média salarial. As barras de erro correspondem a um
                            desvio-padrão abaixo e acima da média, indicando a
                            dispersão dos salários. Quanto maior o desvio-padrão,
                            maior a variabilidade salarial observada. Para reduzir
                            a influência de valores extremos, esta análise utiliza
                            tratamento estatístico pelo método IQR.
                            """,
                            className="analysis-note"
                        )

                    ]
                )

            ]
        ),


        # =====================================================
        # SEÇÃO 02
        # DISTRIBUIÇÃO DOS SALÁRIOS
        # =====================================================

        html.Div(
            className="dashboard-section-header",
            children=[

                html.P(
                    "02 / SALÁRIOS",
                    className="section-number"
                ),

                html.H2(
                    "Como os salários estão distribuídos?"
                )

            ]
        ),


        # =====================================================
        # HISTOGRAMA
        # =====================================================

        html.Div(

            className="chart-card chart-card-full",

            children=[

                html.Div(

                    className="chart-header",

                    children=[

                        html.P(
                            "HISTOGRAMA"
                        ),

                        html.H3(
                            "Distribuição salarial"
                        ),

                        html.P(
                            """
                            O histograma mostra a frequência das diferentes
                            faixas salariais encontradas na base.
                            """,
                            className="chart-description"
                        )

                    ]
                ),

                dcc.Loading(

                    type="circle",

                    children=[

                        dcc.Graph(
                            id="grafico-histograma",

                            config={
                                "displayModeBar": False,
                                "responsive": True
                            },

                            style={
                                "height": "430px"
                            }
                        )

                    ]
                ),

                html.P(
                    """
                    O histograma representa a distribuição dos salários em
                    faixas de remuneração e permite identificar onde ocorre a
                    maior concentração de registros. Essa visualização é
                    adequada porque salário é uma variável quantitativa. Antes
                    da construção do gráfico, os valores extremos são tratados
                    pelo método IQR para evitar que observações muito distantes
                    prejudiquem a interpretação da distribuição.
                    """,
                    className="analysis-note"
                )

            ]
        ),


        # =====================================================
        # SEÇÃO 03
        # ANÁLISE REGIONAL
        # =====================================================

        html.Div(
            className="dashboard-section-header",
            children=[

                html.P(
                    "03 / ANÁLISE REGIONAL",
                    className="section-number"
                ),

                html.H2(
                    "Como a remuneração varia entre os estados?"
                )

            ]
        ),


        # =====================================================
        # UF + HEATMAP
        # =====================================================

        html.Div(

            className="dashboard-grid",

            children=[

                # SALÁRIO POR UF
                html.Div(

                    className="chart-card",

                    children=[

                        html.Div(

                            className="chart-header",

                            children=[

                                html.P(
                                    "ESTADOS"
                                ),

                                html.H3(
                                    "Salário médio por UF"
                                )

                            ]
                        ),

                        dcc.Loading(

                            type="circle",

                            children=[

                                dcc.Graph(
                                    id="grafico-salario-uf",

                                    config={
                                        "displayModeBar": False,
                                        "responsive": True
                                    },

                                    style={
                                        "height": "420px"
                                    }
                                )

                            ]
                        ),

                        html.P(
                            """
                            O gráfico compara a remuneração média entre as
                            Unidades Federativas presentes na base. O objetivo é
                            verificar diferenças regionais no mercado de trabalho
                            analisado. As médias utilizam os registros salariais
                            válidos do recorte selecionado após o tratamento de
                            valores extremos.
                            """,
                            className="analysis-note"
                        )

                    ]
                ),


                # HEATMAP
                html.Div(

                    className="chart-card",

                    children=[

                        html.Div(

                            className="chart-header",

                            children=[

                                html.P(
                                    "COMPARAÇÃO"
                                ),

                                html.H3(
                                    "Profissão × UF × salário"
                                )

                            ]
                        ),

                        dcc.Loading(

                            type="circle",

                            children=[

                                dcc.Graph(
                                    id="grafico-heatmap",

                                    config={
                                        "displayModeBar": False,
                                        "responsive": True
                                    },

                                    style={
                                        "height": "420px"
                                    }
                                )

                            ]
                        ),

                        html.P(
                            """
                            O mapa de calor relaciona profissão, Unidade
                            Federativa e salário médio. Cada célula representa a
                            remuneração média de uma profissão em determinada UF,
                            enquanto a intensidade da cor facilita a comparação
                            entre regiões e ocupações. Assim, é possível observar
                            diferenças salariais regionais sem perder a distinção
                            entre as profissões.
                            """,
                            className="analysis-note"
                        )

                    ]
                )

            ]
        ),


        # =====================================================
        # SEÇÃO 04
        # SKILLS
        # =====================================================

        html.Div(
            className="dashboard-section-header",
            children=[

                html.P(
                    "04 / SKILLS",
                    className="section-number"
                ),

                html.H2(
                    "Quais competências são mais requisitadas?"
                )

            ]
        ),


        html.Div(

            className="dashboard-grid",

            children=[

                # SKILLS
                html.Div(

                    className="chart-card",

                    children=[

                        html.Div(

                            className="chart-header",

                            children=[

                                html.P(
                                    "COMPETÊNCIAS"
                                ),

                                html.H3(
                                    "Skills mais requisitadas"
                                )

                            ]
                        ),

                        dcc.Loading(

                            type="circle",

                            children=[

                                dcc.Graph(
                                    id="grafico-skills",

                                    config={
                                        "displayModeBar": False,
                                        "responsive": True
                                    },

                                    style={
                                        "height": "420px"
                                    }
                                )

                            ]
                        ),

                        html.P(
                            """
                            As competências técnicas são obtidas a partir da base
                            de vagas. Cada coluna indica a presença ou ausência de
                            determinada tecnologia ou conhecimento no anúncio.
                            O gráfico contabiliza as vagas em que cada competência
                            foi mencionada, permitindo identificar os conhecimentos
                            mais recorrentes na amostra analisada.
                            """,
                            className="analysis-note"
                        )

                    ]
                ),


                # CERTIFICAÇÕES
                html.Div(

                    className="chart-card",

                    children=[

                        html.Div(

                            className="chart-header",

                            children=[

                                html.P(
                                    "CERTIFICAÇÕES"
                                ),

                                html.H3(
                                    "Certificações mais requisitadas"
                                )

                            ]
                        ),

                        dcc.Loading(

                            type="circle",

                            children=[

                                dcc.Graph(
                                    id="grafico-certificacoes",

                                    config={
                                        "displayModeBar": False,
                                        "responsive": True
                                    },

                                    style={
                                        "height": "420px"
                                    }
                                )

                            ]
                        ),

                        html.P(
                            """
                            Este gráfico apresenta a frequência com que
                            certificações profissionais são mencionadas nas vagas.
                            Ele não representa quantos profissionais possuem cada
                            certificação, mas a demanda observada nos anúncios.
                            Certificações mais frequentes indicam requisitos ou
                            diferenciais mais recorrentes na amostra de vagas.
                            """,
                            className="analysis-note"
                        )

                    ]
                )

            ]
        ),


        # =====================================================
        # SEÇÃO 05
        # ESTATÍSTICAS
        # =====================================================

        html.Div(
            className="dashboard-section-header",
            children=[

                html.P(
                    "05 / ESTATÍSTICA",
                    className="section-number"
                ),

                html.H2(
                    "Resumo estatístico por profissão"
                )

            ]
        ),


        # =====================================================
        # TABELA
        # =====================================================

        html.Div(

            className="dashboard-table-container",

            children=[

                html.Div(

                    className="table-header",

                    children=[

                        html.H3(
                            "Salários por profissão"
                        ),

                        html.P(
                            """
                            A tabela resume as principais estatísticas descritivas
                            de cada profissão. Além da média e do desvio-padrão,
                            são apresentados os limites de média menos um
                            desvio-padrão e média mais um desvio-padrão, os valores
                            mínimo e máximo e o número de observações. Essas
                            medidas permitem comparar o nível de remuneração e a
                            dispersão salarial entre as ocupações analisadas.
                            """
                        )

                    ]
                ),

                html.Div(
                    id="tabela-estatisticas"
                )

            ]
        ),


        # =====================================================
        # INSIGHT FINAL
        # =====================================================

        html.Div(

            className="dashboard-insight",

            children=[

                html.P(
                    "INSIGHT",
                    className="section-number"
                ),

                html.H2(
                    "O que os dados mostram?"
                ),

                html.P(
                    id="insight-principal",

                    children=(
                        "Os principais insights da análise "
                        "serão apresentados aqui."
                    )
                )

            ]
        )

    ]
)


# =========================================================
# LAYOUT
# =========================================================

app.layout = html.Div(

    className="app-container",

    children=[

        sidebar,

        html.Main(
            id="page-container",
            className="main-content",
            children=sobre
        ),


        # =================================================
        # MODAL DE QUALIFICAÇÕES
        # =================================================

        html.Div(

            id="qualification-modal",

            className="modal-overlay hidden",

            children=[

                html.Div(

                    className="qualification-modal",

                    children=[

                        html.Button(
                            "×",
                            id="close-modal",
                            className="modal-close",
                            n_clicks=0
                        ),

                        html.Div(
                            id="modal-content"
                        )

                    ]

                )

            ]

        )

        ,

        # =================================================
        # MODAL DE SKILLS (incluído no layout)
        # =================================================

        html.Div(

            id="skill-modal",

            className="modal-overlay hidden",

            children=[

                html.Div(

                    className="skill-modal",

                    children=[

                        html.Button(
                            "×",
                            id="close-skill-modal",
                            className="modal-close",
                            n_clicks=0
                        ),

                        html.Div(
                            id="skill-modal-content"
                        )

                    ]

                )

            ]

        )

    ]
)

# =================================================
# MODAL DE SKILLS
# =================================================


# =========================================================
# NAVEGAÇÃO
# =========================================================

@app.callback(
    Output("page-container", "children"),
    Input("btn-sobre", "n_clicks"),
    Input("btn-qualificacoes", "n_clicks"),
    Input("btn-skills", "n_clicks"),
    Input("btn-dashboard", "n_clicks"),
    prevent_initial_call=True
)
def trocar_pagina(
    sobre_click,
    qualificacoes_click,
    skills_click,
    dashboard_click
):

    from dash import ctx

    botao = ctx.triggered_id

    if botao == "btn-qualificacoes":
        return qualificacoes

    if botao == "btn-skills":
        return skills

    if botao == "btn-dashboard":
        return dashboard

    return sobre
# =========================================================
# MODAL DE QUALIFICAÇÕES
# =========================================================

@app.callback(

    Output("qualification-modal", "className"),
    Output("modal-content", "children"),

    Input(
        {
            "type": "qualification-card",
            "index": ALL
        },
        "n_clicks"
    ),

    Input("close-modal", "n_clicks"),

    prevent_initial_call=True
)
def controlar_modal(card_clicks, close_click):

    triggered = ctx.triggered_id


    # FECHAR MODAL
    if triggered == "close-modal":

        return "modal-overlay hidden", no_update


    # ABRIR MODAL
    if isinstance(triggered, dict):

        index = triggered["index"]

        # Ignorar ativações iniciais onde n_clicks == 0
        try:
            if not card_clicks or card_clicks[index] == 0:
                return "modal-overlay hidden", no_update
        except Exception:
            return "modal-overlay hidden", no_update

        qualificacao = QUALIFICACOES[index]


        conteudo = html.Div(

            children=[

                html.Div(

                    className="modal-image",

                    style={
                        "backgroundImage": (
                            f"url('{app.get_asset_url(qualificacao['imagem'])}')"
                        )
                    }

                ),


                html.Div(

                    className="modal-information",

                    children=[

                        html.P(
                            qualificacao["tipo"],
                            className="modal-category"
                        ),

                        html.H2(
                            qualificacao["titulo"]
                        ),

                        html.P(
                            qualificacao["data"],
                            className="modal-date"
                        ),

                        html.Div(
                            className="modal-divider"
                        ),

                        html.P(
                            qualificacao["descricao"],
                            className="modal-description"
                        ),

                        html.Div(
                            className="certificate-section",
                            children=[

                                html.P(
                                    "CERTIFICADO",
                                    className="certificate-label"
                                ),

                                html.Img(
                                    src=app.get_asset_url(
                                        qualificacao["certificado"]
                                    ),
                                    className="certificate-image"
                                )

                            ]
                        ) if qualificacao.get("certificado") else None

                    ]

                )

            ]

        )


        return "modal-overlay", conteudo


    return "modal-overlay hidden", no_update


# =========================================================
# MODAL DE SKILLS
# =========================================================

@app.callback(

    Output("skill-modal", "className"),
    Output("skill-modal-content", "children"),

    Input(
        {
            "type": "skill-card",
            "index": ALL
        },
        "n_clicks"
    ),

    Input(
        "close-skill-modal",
        "n_clicks"
    ),

    prevent_initial_call=True

)
def controlar_skill_modal(card_clicks, close_click):

    triggered = ctx.triggered_id


    # =====================================================
    # FECHAR
    # =====================================================

    if triggered == "close-skill-modal":

        return "modal-overlay hidden", no_update


    # =====================================================
    # ABRIR
    # =====================================================

    if isinstance(triggered, dict):

        index = triggered["index"]

        # Ignorar ativações iniciais onde n_clicks == 0
        try:
            if not card_clicks or card_clicks[index] == 0:
                return "modal-overlay hidden", no_update
        except Exception:
            return "modal-overlay hidden", no_update

        skill = SKILLS[index]


        # =================================================
        # GALERIA DE IMAGENS
        # =================================================

        galeria = [

            html.Img(
                src=app.get_asset_url(imagem),
                className="skill-gallery-image"
            )

            for imagem in skill.get("imagens", [])

        ]


        # =================================================
        # LINKS
        # =================================================

        links = [

            html.A(

                [
                    link["texto"],
                    html.Span(
                        " ↗",
                        className="skill-link-arrow"
                    )
                ],

                href=link["url"],

                target="_blank",

                className="skill-modal-link"

            )

            for link in skill.get("links", [])

        ]


        # =================================================
        # CONTEÚDO
        # =================================================

        conteudo = html.Div(

            children=[


                # IMAGEM PRINCIPAL

                html.Div(

                    className="skill-modal-hero",

                    style={
                        "backgroundImage": (
                            f"url('{app.get_asset_url(skill['imagem'])}')"
                        )
                    }

                ),


                # INFORMAÇÕES

                html.Div(

                    className="skill-modal-information",

                    children=[

                        html.P(
                            skill["categoria"],
                            className="modal-category"
                        ),

                        html.H2(
                            skill["titulo"]
                        ),

                        html.Div(
                            className="modal-divider"
                        ),

                        html.P(
                            skill["descricao"],
                            className="modal-description"
                        ),


                        # =================================
                        # GALERIA
                        # =================================

                        html.Div(

                            className="skill-gallery-section",

                            children=[

                                html.P(
                                    "PROJETOS E EXEMPLOS",
                                    className="skill-section-label"
                                ),

                                html.Div(
                                    galeria,
                                    className="skill-gallery-grid"
                                )

                            ]

                        ) if galeria else None,


                        # =================================
                        # LINKS
                        # =================================

                        html.Div(

                            className="skill-links-section",

                            children=[

                                html.P(
                                    "LINKS",
                                    className="skill-section-label"
                                ),

                                html.Div(
                                    links,
                                    className="skill-links-container"
                                )

                            ]

                        ) if links else None

                    ]

                )

            ]

        )


        return "modal-overlay", conteudo


    return "modal-overlay hidden", no_update

# =========================================================
# EXECUÇÃO
# =========================================================

# =========================================================
# CALLBACK - DASHBOARD DE REDES
# =========================================================

@app.callback(
    Output("filtro-profissao", "options"),
    Output("filtro-cbo", "options"),
    Output("filtro-uf", "options"),
    Output("kpi-profissionais", "children"),
    Output("kpi-salario", "children"),
    Output("kpi-desvio", "children"),
    Output("kpi-profissoes", "children"),
    Output("grafico-frequencia", "figure"),
    Output("grafico-salario-profissao", "figure"),
    Output("grafico-histograma", "figure"),
    Output("grafico-salario-uf", "figure"),
    Output("grafico-heatmap", "figure"),
    Output("grafico-skills", "figure"),
    Output("grafico-certificacoes", "figure"),
    Output("tabela-estatisticas", "children"),
    Output("insight-principal", "children"),
    Input("filtro-profissao", "value"),
    Input("filtro-cbo", "value"),
    Input("filtro-uf", "value"),
)
def atualizar_dashboard_redes(profissao, cbo, uf):
    # -----------------------------------------------------
    # Máscaras: nenhuma cópia integral de df_caged é criada.
    # -----------------------------------------------------
    mascara_mercado = construir_mascara(df_caged, profissao, cbo, uf)

    # Frequência/quantidade usam todos os registros válidos de mercado.
    total_registros = int(mascara_mercado.sum())

    if total_registros == 0:
        vazio = figura_vazia("Nenhum dado encontrado para os filtros selecionados.")
        return (
            OPCOES_PROFISSAO, OPCOES_CBO, OPCOES_UF,
            "0", "—", "—", "0",
            vazio, vazio, vazio, vazio, vazio, vazio, vazio,
            html.P("Nenhum registro encontrado."),
            "Não existem dados para os filtros selecionados.",
        )

    # Estatísticas salariais usam o mesmo recorte, mas excluem somente
    # os outliers marcados pelo método IQR por profissão.
    mascara_salarios = mascara_mercado & df_caged["_salario_valido"].to_numpy(copy=False)

    # Em situações extremas, se o IQR removesse tudo, voltamos ao recorte bruto
    # para que a página não quebre.
    if not mascara_salarios.any():
        mascara_salarios = mascara_mercado.copy()

    # Base de vagas é pequena (1000 linhas), então este recorte custa muito pouco.
    mascara_vagas = construir_mascara(df_skills, profissao, cbo, uf)
    vagas = df_skills.loc[mascara_vagas]

    # =====================================================
    # KPIs
    # =====================================================
    salarios = df_caged.loc[mascara_salarios, "_salario"]
    salario_medio = float(salarios.mean())
    desvio_padrao = float(salarios.std()) if len(salarios) > 1 else 0.0
    total_profissoes = int(df_caged.loc[mascara_mercado, "_profissao"].nunique())

    # =====================================================
    # Frequência das profissões - base de mercado completa
    # =====================================================
    frequencia = (
        df_caged.loc[mascara_mercado, "_profissao"]
        .value_counts(sort=False)
        .rename_axis("_profissao")
        .reset_index(name="frequencia")
    )
    frequencia = frequencia[frequencia["frequencia"] > 0].sort_values("frequencia", ascending=True)

    fig_frequencia = px.bar(
        frequencia,
        x="frequencia",
        y="_profissao",
        orientation="h",
        labels={"frequencia": "Quantidade", "_profissao": "Profissão"},
        color_discrete_sequence=["#bdff00"],
    )
    fig_frequencia.update_traces(
        hovertemplate="<b>%{y}</b><br>Registros: %{x}<extra></extra>"
    )
    fig_frequencia = aplicar_tema_figura(fig_frequencia)

    # =====================================================
    # Estatísticas salariais por profissão - dados tratados
    # =====================================================
    dados_salariais = df_caged.loc[
        mascara_salarios,
        ["_profissao", "_uf", "_salario"],
    ]

    estatisticas_profissao = (
        dados_salariais.groupby("_profissao", observed=True)["_salario"]
        .agg(["mean", "std", "min", "max", "count"])
        .reset_index()
        .rename(columns={
            "mean": "salario_medio",
            "std": "desvio_padrao",
            "min": "minimo",
            "max": "maximo",
            "count": "quantidade",
        })
    )
    estatisticas_profissao["desvio_padrao"] = estatisticas_profissao["desvio_padrao"].fillna(0)
    estatisticas_profissao = estatisticas_profissao.sort_values("salario_medio", ascending=False)

    fig_salario_profissao = px.bar(
        estatisticas_profissao,
        x="_profissao",
        y="salario_medio",
        error_y="desvio_padrao",
        labels={"_profissao": "Profissão", "salario_medio": "Salário médio"},
        color_discrete_sequence=["#765cff"],
    )
    fig_salario_profissao.update_traces(
        hovertemplate="<b>%{x}</b><br>Salário médio: R$ %{y:,.2f}<extra></extra>"
    )
    fig_salario_profissao.update_layout(xaxis_tickangle=-25)
    fig_salario_profissao = aplicar_tema_figura(fig_salario_profissao)

    # =====================================================
    # Histograma otimizado
    # =====================================================
    # O Plotly recebe somente ~10-35 barras, e não centenas de milhares
    # de salários individuais. Isso reduz muito RAM e tráfego de rede.
    salarios_array = salarios.to_numpy(dtype=np.float32, copy=False)

    if salarios_array.size == 0:
        fig_histograma = figura_vazia("Não existem salários para o recorte selecionado.")
    else:
        quantidade_bins = max(10, min(35, int(np.sqrt(salarios_array.size))))
        frequencias_hist, limites_hist = np.histogram(salarios_array, bins=quantidade_bins)
        centros_hist = (limites_hist[:-1] + limites_hist[1:]) / 2
        larguras_hist = np.diff(limites_hist)

        fig_histograma = go.Figure(
            data=[
                go.Bar(
                    x=centros_hist,
                    y=frequencias_hist,
                    width=larguras_hist,
                    marker_color="#00d9ff",
                    hovertemplate=(
                        "Salário aproximado: R$ %{x:,.2f}"
                        "<br>Frequência: %{y}"
                        "<extra></extra>"
                    ),
                )
            ]
        )
        fig_histograma.update_layout(
            bargap=0.04,
            xaxis_title="Salário",
            yaxis_title="Frequência",
        )
        fig_histograma = aplicar_tema_figura(fig_histograma)

    # =====================================================
    # Salário médio por UF
    # =====================================================
    dados_regionais = dados_salariais[
        ~dados_salariais["_uf"].astype("string").isin(["", "NAO IDENTIFICADA", "NÃO IDENTIFICADA"])
    ]

    salario_uf = (
        dados_regionais.groupby("_uf", observed=True)["_salario"]
        .agg(["mean", "count"])
        .reset_index()
        .rename(columns={"mean": "salario_medio", "count": "quantidade"})
        .sort_values("salario_medio", ascending=False)
    )

    if salario_uf.empty:
        fig_salario_uf = figura_vazia("Não há UFs identificadas para o recorte selecionado.")
    else:
        fig_salario_uf = px.bar(
            salario_uf,
            x="_uf",
            y="salario_medio",
            labels={"_uf": "UF", "salario_medio": "Salário médio"},
            color_discrete_sequence=["#bdff00"],
        )
        fig_salario_uf.update_traces(
            hovertemplate="<b>%{x}</b><br>Salário médio: R$ %{y:,.2f}<extra></extra>"
        )
        fig_salario_uf = aplicar_tema_figura(fig_salario_uf)

    # =====================================================
    # Heatmap profissão x UF x salário
    # =====================================================
    heatmap_dados = (
        dados_regionais.groupby(["_profissao", "_uf"], observed=True)["_salario"]
        .mean()
        .reset_index()
    )

    if heatmap_dados.empty:
        fig_heatmap = figura_vazia("Dados insuficientes para o mapa de calor.")
    else:
        matriz = heatmap_dados.pivot(index="_profissao", columns="_uf", values="_salario")
        fig_heatmap = go.Figure(
            data=go.Heatmap(
                z=matriz.values,
                x=matriz.columns.astype(str),
                y=matriz.index.astype(str),
                colorscale=[[0, "#f2f2f2"], [0.45, "#00d9ff"], [1, "#765cff"]],
                colorbar=dict(title="Salário"),
                hovertemplate=(
                    "<b>%{y}</b><br>UF: %{x}<br>Salário médio: R$ %{z:,.2f}<extra></extra>"
                ),
            )
        )
        fig_heatmap = aplicar_tema_figura(fig_heatmap)

    # =====================================================
    # Skills e certificações - base pequena / uint8
    # =====================================================
    contagem_skills = contar_colunas_binarias(vagas, COLUNAS_SKILLS, limite=12)
    if contagem_skills.empty or contagem_skills["frequencia"].sum() == 0:
        fig_skills = figura_vazia("Não há skills para o recorte selecionado.")
    else:
        contagem_skills = contagem_skills.sort_values("frequencia", ascending=True)
        fig_skills = px.bar(
            contagem_skills,
            x="frequencia",
            y="item",
            orientation="h",
            labels={"frequencia": "Menções", "item": "Skill"},
            color_discrete_sequence=["#00d9ff"],
        )
        fig_skills = aplicar_tema_figura(fig_skills)

    contagem_certificacoes = contar_colunas_binarias(vagas, COLUNAS_CERTIFICACOES, limite=12)
    if contagem_certificacoes.empty or contagem_certificacoes["frequencia"].sum() == 0:
        fig_certificacoes = figura_vazia("Não há certificações para o recorte selecionado.")
    else:
        contagem_certificacoes = contagem_certificacoes.sort_values("frequencia", ascending=True)
        fig_certificacoes = px.bar(
            contagem_certificacoes,
            x="frequencia",
            y="item",
            orientation="h",
            labels={"frequencia": "Menções", "item": "Certificação"},
            color_discrete_sequence=["#765cff"],
        )
        fig_certificacoes = aplicar_tema_figura(fig_certificacoes)

    # =====================================================
    # Tabela estatística
    # =====================================================
    cabecalho = html.Thead(
        html.Tr([
            html.Th("PROFISSÃO"),
            html.Th("MÉDIA"),
            html.Th("DESVIO PADRÃO"),
            html.Th("MÉDIA - DP"),
            html.Th("MÉDIA + DP"),
            html.Th("MÍNIMO"),
            html.Th("MÁXIMO"),
            html.Th("N"),
        ])
    )

    linhas = []
    for (
        nome_profissao,
        media,
        desvio,
        minimo,
        maximo,
        quantidade,
    ) in estatisticas_profissao[
        [
            "_profissao",
            "salario_medio",
            "desvio_padrao",
            "minimo",
            "maximo",
            "quantidade",
        ]
    ].itertuples(index=False, name=None):
        media = float(media)
        desvio = float(desvio)
        limite_inferior = max(0.0, media - desvio)
        limite_superior = media + desvio

        linhas.append(
            html.Tr([
                html.Td(str(nome_profissao).title()),
                html.Td(formatar_moeda(media)),
                html.Td(formatar_moeda(desvio)),
                html.Td(formatar_moeda(limite_inferior)),
                html.Td(formatar_moeda(limite_superior)),
                html.Td(formatar_moeda(minimo)),
                html.Td(formatar_moeda(maximo)),
                html.Td(int(quantidade)),
            ])
        )

    tabela = html.Table([cabecalho, html.Tbody(linhas)], className="data-table")

    # =====================================================
    # Insight automático
    # =====================================================
    profissao_mais_frequente = frequencia.sort_values("frequencia", ascending=False).iloc[0]
    maior_salario = estatisticas_profissao.iloc[0]

    if salario_uf.empty:
        trecho_uf = "Não há UF identificada suficiente para comparar a remuneração regional. "
    else:
        melhor_uf = salario_uf.iloc[0]
        trecho_uf = (
            f"A UF com maior salário médio é {melhor_uf['_uf']}, com "
            f"{formatar_moeda(melhor_uf['salario_medio'])}. "
        )

    insight = (
        f"No recorte selecionado, {str(profissao_mais_frequente['_profissao']).title()} "
        f"é a profissão com maior frequência ({int(profissao_mais_frequente['frequencia'])} registros). "
        f"A maior remuneração média por profissão é de "
        f"{str(maior_salario['_profissao']).title()}, com {formatar_moeda(maior_salario['salario_medio'])}. "
        f"{trecho_uf}"
        f"A média salarial geral do recorte é {formatar_moeda(salario_medio)}, "
        f"com desvio-padrão de {formatar_moeda(desvio_padrao)}. "
        "As estatísticas salariais utilizam tratamento de valores extremos pelo método IQR."
    )

    # Libera referências grandes do callback assim que possível.
    del dados_salariais, dados_regionais, salarios, salarios_array

    return (
        OPCOES_PROFISSAO,
        OPCOES_CBO,
        OPCOES_UF,
        f"{total_registros:,}".replace(",", "."),
        formatar_moeda(salario_medio),
        formatar_moeda(desvio_padrao),
        str(total_profissoes),
        fig_frequencia,
        fig_salario_profissao,
        fig_histograma,
        fig_salario_uf,
        fig_heatmap,
        fig_skills,
        fig_certificacoes,
        tabela,
        insight,
    )


if __name__ == "__main__":
    app.run(debug=True)
