import re
import unicodedata

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from dash import Dash, html, dcc, Input, Output, ALL, ctx, no_update
from analise.analise_redes import carregar_dados


app = Dash(__name__, suppress_callback_exceptions=True)
app.title = "Meu Portfólio"

# =========================================================
# CARREGAMENTO E PREPARAÇÃO DOS DADOS
# =========================================================

df_caged, df_skills = carregar_dados()


def normalizar_nome_coluna(nome):
    """Transforma nomes de colunas em minúsculas, sem acento e com _."""
    nome = unicodedata.normalize("NFKD", str(nome))
    nome = nome.encode("ascii", "ignore").decode("utf-8").lower()
    nome = re.sub(r"[^a-z0-9]+", "_", nome)
    return nome.strip("_")


def normalizar_dataframe(df):
    df = df.copy()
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
    if pd.isna(valor):
        return ""
    valor = str(valor).strip()
    if valor.endswith(".0"):
        valor = valor[:-2]
    return re.sub(r"[^0-9]", "", valor)


def converter_salario(valor):
    if pd.isna(valor):
        return np.nan
    if isinstance(valor, (int, float, np.integer, np.floating)):
        return float(valor)

    valor = str(valor).replace("R$", "").replace(" ", "").strip()
    if "," in valor and "." in valor:
        valor = valor.replace(".", "").replace(",", ".")
    elif "," in valor:
        valor = valor.replace(",", ".")

    try:
        return float(valor)
    except ValueError:
        return np.nan


def classificar_cargo(cargo):

    if pd.isna(cargo):
        return "OUTROS", ""


    texto = (
        str(cargo)
        .strip()
        .upper()
    )


    # =====================================================
    # GERÊNCIA DE TI
    # =====================================================

    if (
        "GERENTE" in texto
        and "PROJETO" in texto
    ):
        return (
            "GERENTE DE PROJETOS DE TECNOLOGIA DA INFORMAÇÃO",
            "142520"
        )


    # =====================================================
    # ENGENHARIA
    # =====================================================

    if (
        "ENGENHEIRO" in texto
        and "REDE" in texto
    ):
        return (
            "ENGENHEIRO DE REDES DE COMUNICAÇÃO",
            "214350"
        )


    if (
        "ENGENHEIRO" in texto
        and (
            "ELETRONICO" in texto
            or "ELETRÔNICO" in texto
        )
    ):
        return (
            "ENGENHEIRO ELETRÔNICO",
            "214310"
        )


    # =====================================================
    # ADMINISTRAÇÃO DE REDES
    # =====================================================

    if (
        "ADMINISTRADOR" in texto
        and "REDE" in texto
    ):
        return (
            "ADMINISTRADOR DE REDES",
            "212310"
        )


    # =====================================================
    # ANALISTA DE SUPORTE
    # Deve vir ANTES do Analista de Redes
    # =====================================================

    if (
        "ANALISTA" in texto
        and "SUPORTE" in texto
    ):
        return (
            "ANALISTA DE SUPORTE COMPUTACIONAL",
            "212420"
        )


    # =====================================================
    # ANALISTA DE TESTES
    # =====================================================

    if (
        "ANALISTA" in texto
        and (
            "TESTE" in texto
            or "QA" in texto
        )
    ):
        return (
            "ANALISTA DE TESTES DE TECNOLOGIA DA INFORMAÇÃO",
            "212430"
        )


    # =====================================================
    # ANALISTA DE REDES
    # =====================================================

    if (
        "ANALISTA" in texto
        and "REDE" in texto
    ):
        return (
            "ANALISTA DE REDES E DE COMUNICAÇÃO DE DADOS",
            "212410"
        )


    # NOC normalmente entra no grupo de redes
    if "NOC" in texto:
        return (
            "ANALISTA DE REDES E DE COMUNICAÇÃO DE DADOS",
            "212410"
        )


    if (
        "ESPECIALISTA" in texto
        and "REDE" in texto
    ):
        return (
            "ANALISTA DE REDES E DE COMUNICAÇÃO DE DADOS",
            "212410"
        )


    if (
        "CONSULTOR" in texto
        and "REDE" in texto
    ):
        return (
            "ANALISTA DE REDES E DE COMUNICAÇÃO DE DADOS",
            "212410"
        )


    # =====================================================
    # TÉCNICO DE REDES
    # =====================================================

    if (
        "TECNICO" in texto
        and "REDE" in texto
    ) or (
        "TÉCNICO" in texto
        and "REDE" in texto
    ):
        return (
            "TÉCNICO DE REDE (TELECOMUNICAÇÕES)",
            "313310"
        )


    # =====================================================
    # HELP DESK / SUPORTE
    # =====================================================

    if (
        "HELPDESK" in texto
        or "HELP DESK" in texto
        or "SERVICE DESK" in texto
        or (
            ("TECNICO" in texto or "TÉCNICO" in texto)
            and "SUPORTE" in texto
        )
    ):
        return (
            "TÉCNICO DE SUPORTE AO USUÁRIO DE TI",
            "317210"
        )


    # =====================================================
    # NÃO CLASSIFICADO
    # =====================================================

    return (
        texto,
        ""
    )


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

def remover_outliers_salario(df):
    grupos = []

    for profissao, grupo in df.groupby("_profissao"):

        q1 = grupo["_salario"].quantile(0.25)
        q3 = grupo["_salario"].quantile(0.75)

        iqr = q3 - q1

        limite_inferior = q1 - 1.5 * iqr
        limite_superior = q3 + 1.5 * iqr

        grupo_limpo = grupo[
            (grupo["_salario"] >= limite_inferior)
            & (grupo["_salario"] <= limite_superior)
        ].copy()

        grupos.append(grupo_limpo)

    return pd.concat(
        grupos,
        ignore_index=True
    )

# Normaliza os nomes das colunas antes de procurá-las.
df_caged = normalizar_dataframe(df_caged)
df_skills = normalizar_dataframe(df_skills)

# ---------------------------------------------------------
# Colunas reais do CAGED
# ---------------------------------------------------------
COL_CBO_CAGED = localizar_coluna(df_caged, ["cbo", "cbo_2002", "cbo2002", "codigo_cbo"])
COL_UF_CAGED = localizar_coluna(df_caged, ["uf", "estado", "sigla_uf"])
COL_SALARIO_CAGED = localizar_coluna(
    df_caged,
    ["salario", "salario_mensal", "remuneracao", "remuneracao_media", "vl_remun_media_nom"],
)
COL_IDADE_CAGED = localizar_coluna(df_caged, ["idade", "idade_trabalhador"], obrigatoria=False)
COL_ESCOLARIDADE_CAGED = localizar_coluna(
    df_caged,
    ["grau_instrucao", "grau_de_instrucao", "escolaridade", "nivel_escolaridade"],
    obrigatoria=False,
)

# ---------------------------------------------------------
# Colunas reais da base de vagas
# ---------------------------------------------------------
COL_CARGO_SKILLS = localizar_coluna(df_skills, ["cargo", "profissao", "ocupacao", "titulo_vaga"])
COL_UF_SKILLS = localizar_coluna(df_skills, ["estado", "uf", "sigla_uf"])

COLUNAS_CERTIFICACOES = ["ccna", "ccnp", "fortinet", "itil", "devnet"]
COLUNAS_SKILLS = [
    "cisco", "aruba", "huawei", "tcp_ip", "bgp", "ospf", "mpls", "vpn",
    "sdwan", "python", "ansible", "api", "zabbix", "grafana", "cloud",
    "aws", "azure", "gcp", "ingles", "formacao_superior",
]

# ---------------------------------------------------------
# PREPARA CAGED
# ---------------------------------------------------------

# =========================================================
# CBO -> NOME DA PROFISSÃO
# =========================================================

MAPA_CBO_PROFISSAO = {

    # ---------------------------------------------
    # REDES / INFRAESTRUTURA
    # ---------------------------------------------

    "212310":
        "ADMINISTRADOR DE REDES",

    "212410":
        "ANALISTA DE REDES E DE COMUNICAÇÃO DE DADOS",

    "214350":
        "ENGENHEIRO DE REDES DE COMUNICAÇÃO",

    "313310":
        "TÉCNICO DE REDE (TELECOMUNICAÇÕES)",


    # ---------------------------------------------
    # SUPORTE / INFRAESTRUTURA DE TI
    # ---------------------------------------------

    "212420":
        "ANALISTA DE SUPORTE COMPUTACIONAL",

    "317210":
        "TÉCNICO DE SUPORTE AO USUÁRIO DE TI",


    # ---------------------------------------------
    # OUTRAS OCUPAÇÕES DE TI ENCONTRADAS NA BASE
    # ---------------------------------------------

    "212430":
        "ANALISTA DE TESTES DE TECNOLOGIA DA INFORMAÇÃO",

    "142520":
        "GERENTE DE PROJETOS DE TECNOLOGIA DA INFORMAÇÃO",

    "214310":
        "ENGENHEIRO ELETRÔNICO",

}


# =========================================================
# NORMALIZA CBO
# =========================================================

df_caged["_cbo"] = (
    df_caged[COL_CBO_CAGED]
    .apply(normalizar_cbo)
)


# =========================================================
# NORMALIZA UF
# =========================================================

df_caged["_uf"] = (
    df_caged[COL_UF_CAGED]
    .apply(normalizar_uf)
)


# =========================================================
# NORMALIZA SALÁRIO
# =========================================================

df_caged["_salario"] = (
    df_caged[COL_SALARIO_CAGED]
    .apply(converter_salario)
)


# =========================================================
# CRIA NOME DA PROFISSÃO
# =========================================================

df_caged["_profissao"] = (
    df_caged["_cbo"]
    .map(MAPA_CBO_PROFISSAO)
)
df_caged["_profissao"] = (
    df_caged["_profissao"]
    .fillna(
        "CBO " + df_caged["_cbo"]
    )
)


# IMPORTANTE:
# Não apagamos mais CBOs que não estão no mapa.
#
# Caso exista algum CBO ainda não cadastrado,
# ele continua no DataFrame e será identificado
# pelo próprio código.

df_caged["_profissao"] = (
    df_caged["_profissao"]
    .fillna(
        "CBO " + df_caged["_cbo"]
    )
)


# =========================================================
# REMOVE SOMENTE REGISTROS REALMENTE INVÁLIDOS
# =========================================================

df_caged = df_caged[
    df_caged["_cbo"] != ""
].copy()


df_caged = df_caged.dropna(
    subset=["_salario"]
)


df_caged = df_caged[
    df_caged["_salario"] > 0
].copy()

df_analise = remover_outliers_salario(
    df_caged
)

# =========================================================
# IDADE
# =========================================================

if COL_IDADE_CAGED:

    df_caged["_idade"] = pd.to_numeric(
        df_caged[COL_IDADE_CAGED],
        errors="coerce"
    )

else:

    df_caged["_idade"] = np.nan


# =========================================================
# ESCOLARIDADE
# =========================================================

if COL_ESCOLARIDADE_CAGED:

    df_caged["_escolaridade"] = (
        df_caged[COL_ESCOLARIDADE_CAGED]
        .astype(str)
        .str.strip()
    )

else:

    df_caged["_escolaridade"] = ""


# =========================================================
# DIAGNÓSTICO
# =========================================================

print("\n==========================================")
print("DIAGNÓSTICO DO CAGED")
print("==========================================")

print(
    "\nCBOs encontrados:"
)

print(
    df_caged["_cbo"]
    .value_counts()
    .sort_index()
)

print(
    "\nProfissões encontradas:"
)

print(
    df_caged["_profissao"]
    .value_counts()
)

print(
    "\nTotal de CBOs diferentes:",
    df_caged["_cbo"].nunique()
)

print(
    "Total de profissões diferentes:",
    df_caged["_profissao"].nunique()
)

print("==========================================\n")

# ---------------------------------------------------------
# Prepara vagas / skills
# ---------------------------------------------------------
classificacao_cargos = df_skills[COL_CARGO_SKILLS].apply(classificar_cargo)
df_skills["_profissao"] = classificacao_cargos.apply(lambda item: item[0])
df_skills["_cbo"] = classificacao_cargos.apply(lambda item: item[1])
df_skills["_uf"] = df_skills[COL_UF_SKILLS].apply(normalizar_uf)

# ---------------------------------------------------------
# União pedida na atividade: profissão + CBO + UF
# ---------------------------------------------------------
# Agregamos as vagas antes do merge para não multiplicar registros salariais.
resumo_vagas = (
    df_skills[df_skills["_cbo"] != ""]
    .groupby(["_profissao", "_cbo", "_uf"], dropna=False)
    .size()
    .reset_index(name="quantidade_vagas")
)

df_unificado = pd.merge(
    df_caged,
    resumo_vagas,
    on=["_profissao", "_cbo", "_uf"],
    how="left",
)
df_unificado["quantidade_vagas"] = df_unificado["quantidade_vagas"].fillna(0).astype(int)


# =========================================================
# FUNÇÕES AUXILIARES DO DASHBOARD
# =========================================================

def formatar_moeda(valor):
    if pd.isna(valor):
        return "—"
    texto = f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {texto}"


def aplicar_filtro(df, coluna, valor):
    if valor is None or valor == "" or valor == []:
        return df
    valores = valor if isinstance(valor, list) else [valor]
    return df[df[coluna].isin(valores)]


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


def valor_foi_mencionado(valor):
    """Converte campos 0/1, sim/não ou texto preenchido em uma menção binária."""
    if pd.isna(valor):
        return 0
    if isinstance(valor, (int, float, np.integer, np.floating)):
        return int(float(valor) > 0)

    texto = str(valor).strip().lower()
    if texto in {"", "0", "0.0", "nao", "não", "false", "none", "nan", "n/a"}:
        return 0
    return 1


def contar_colunas_binarias(dataframe, colunas, limite=12):
    resultados = []
    for coluna in colunas:
        if coluna not in dataframe.columns:
            continue
        quantidade = int(dataframe[coluna].apply(valor_foi_mencionado).sum())
        resultados.append({"item": coluna.upper().replace("_", " "), "frequencia": quantidade})

    if not resultados:
        return pd.DataFrame(columns=["item", "frequencia"])

    return (
        pd.DataFrame(resultados)
        .sort_values("frequencia", ascending=False)
        .head(limite)
    )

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
            "Participação e desenvolvimento de projetos utilizando tecnologias "
            "como Python, React, JavaScript, APIs REST, PostgreSQL e Git. "
            "Os projetos envolvem desde aplicações acadêmicas até sistemas "
            "voltados para problemas reais."
        ),

        "tipo": "TECNOLOGIA",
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
            "projeto consistiu no desenvolvimento de uma aplicação em Streamlit para realizar uma análise comparativa de cinco obras distintas, utilizando dados relacionados às suas avaliações."
        ),

        "descricao": (
            "O projeto teve como objetivo analisar e comparar as avaliações de cinco obras diferentes por meio de técnicas de análise de dados e visualização gráfica. "
            "Para isso, foi desenvolvida uma aplicação interativa utilizando Python e Streamlit, permitindo apresentar os resultados de maneira organizada, visual e de fácil interpretação. A análise foi baseada principalmente na utilização de Boxplots, gráficos que possibilitam observar a distribuição das avaliações de cada obra."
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
            "O trabalho analisa os resultados do ENAMED 2025, identificando diferenças de desempenho entre instituições e regiões do Brasil."
        ),

        "descricao": (
            "A apresentação explora dados de proficiência, comparando faculdades públicas e privadas e destacando as instituições com melhores e piores resultados. Também aponta fatores relacionados ao desempenho, como infraestrutura, corpo docente, currículo, pesquisa e preparação dos alunos."
        ),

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
                            Média salarial, desvio padrão, valores
                            mínimos e máximos observados na base.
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
    # Opções dos filtros, baseadas no CAGED tratado.
    opcoes_profissao = [
        {"label": valor.title(), "value": valor}
        for valor in sorted(df_caged["_profissao"].dropna().unique())
    ]
    opcoes_cbo = [
        {"label": valor, "value": valor}
        for valor in sorted(df_caged["_cbo"].dropna().unique())
        if valor
    ]
    opcoes_uf = [
        {"label": valor, "value": valor}
        for valor in sorted(df_caged["_uf"].dropna().unique())
        if valor
    ]

    # Aplica os mesmos filtros às duas bases.
    dados = df_analise.copy()
    vagas = df_skills.copy()
    for coluna, valor in (("_profissao", profissao), ("_cbo", cbo), ("_uf", uf)):
        dados = aplicar_filtro(dados, coluna, valor)
        vagas = aplicar_filtro(vagas, coluna, valor)

    if dados.empty:
        vazio = figura_vazia("Nenhum dado encontrado para os filtros selecionados.")
        return (
            opcoes_profissao, opcoes_cbo, opcoes_uf,
            "0", "—", "—", "0",
            vazio, vazio, vazio, vazio, vazio, vazio, vazio,
            html.P("Nenhum registro encontrado."),
            "Não existem dados para os filtros selecionados.",
        )

    # =====================================================
    # KPIs
    # =====================================================
    total_registros = len(dados)
    salario_medio = dados["_salario"].mean()
    desvio_padrao = dados["_salario"].std()
    total_profissoes = dados["_profissao"].nunique()

    # =====================================================
    # Frequência das profissões
    # =====================================================
    frequencia = (
        dados.groupby("_profissao")
        .size()
        .reset_index(name="frequencia")
        .sort_values("frequencia", ascending=True)
    )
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
    # Média salarial e desvio-padrão por profissão
    # =====================================================
    estatisticas_profissao = (
        dados.groupby("_profissao")
        .agg(
            salario_medio=("_salario", "mean"),
            desvio_padrao=("_salario", "std"),
            minimo=("_salario", "min"),
            maximo=("_salario", "max"),
            quantidade=("_salario", "count"),
        )
        .reset_index()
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
    # Histograma dos salários
    # =====================================================
    quantidade_bins = max(10, min(35, int(np.sqrt(len(dados)))))
    fig_histograma = px.histogram(
        dados,
        x="_salario",
        nbins=quantidade_bins,
        labels={"_salario": "Salário"},
        color_discrete_sequence=["#00d9ff"],
    )
    fig_histograma.update_layout(bargap=0.04)
    fig_histograma.update_traces(
        hovertemplate="Faixa salarial: %{x}<br>Frequência: %{y}<extra></extra>"
    )
    fig_histograma = aplicar_tema_figura(fig_histograma)

    # =====================================================
    # Salário médio por UF
    # =====================================================
    salario_uf = (
        dados.groupby("_uf")
        .agg(salario_medio=("_salario", "mean"), quantidade=("_salario", "count"))
        .reset_index()
        .sort_values("salario_medio", ascending=False)
    )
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
        dados.groupby(["_profissao", "_uf"])["_salario"]
        .mean()
        .reset_index()
    )
    matriz = heatmap_dados.pivot(index="_profissao", columns="_uf", values="_salario")

    if matriz.empty:
        fig_heatmap = figura_vazia("Dados insuficientes para o mapa de calor.")
    else:
        fig_heatmap = go.Figure(
            data=go.Heatmap(
                z=matriz.values,
                x=matriz.columns,
                y=matriz.index,
                colorscale=[[0, "#f2f2f2"], [0.45, "#00d9ff"], [1, "#765cff"]],
                colorbar=dict(title="Salário"),
                hovertemplate=(
                    "<b>%{y}</b><br>UF: %{x}<br>Salário médio: R$ %{z:,.2f}<extra></extra>"
                ),
            )
        )
        fig_heatmap = aplicar_tema_figura(fig_heatmap)

    # =====================================================
    # Skills e certificações — colunas 0/1 da base de vagas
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
    for _, row in estatisticas_profissao.iterrows():
        media = row["salario_medio"]
        desvio = row["desvio_padrao"]
        limite_inferior = max(0, media - desvio)
        limite_superior = media + desvio
        linhas.append(
            html.Tr([
                html.Td(str(row["_profissao"]).title()),
                html.Td(formatar_moeda(media)),
                html.Td(formatar_moeda(desvio)),
                html.Td(formatar_moeda(limite_inferior)),
                html.Td(formatar_moeda(limite_superior)),
                html.Td(formatar_moeda(row["minimo"])),
                html.Td(formatar_moeda(row["maximo"])),
                html.Td(int(row["quantidade"])),
            ])
        )

    tabela = html.Table([cabecalho, html.Tbody(linhas)], className="data-table")

    # =====================================================
    # Insight automático
    # =====================================================
    profissao_mais_frequente = frequencia.sort_values("frequencia", ascending=False).iloc[0]
    maior_salario = estatisticas_profissao.iloc[0]
    melhor_uf = salario_uf.iloc[0]

    insight = (
        f"No recorte selecionado, {profissao_mais_frequente['_profissao'].title()} "
        f"é a profissão com maior frequência ({int(profissao_mais_frequente['frequencia'])} registros). "
        f"A maior remuneração média por profissão é de "
        f"{maior_salario['_profissao'].title()}, com {formatar_moeda(maior_salario['salario_medio'])}. "
        f"A UF com maior salário médio é {melhor_uf['_uf']}, com "
        f"{formatar_moeda(melhor_uf['salario_medio'])}. "
        f"A média salarial geral do recorte é {formatar_moeda(salario_medio)}, "
        f"com desvio-padrão de {formatar_moeda(desvio_padrao)}."
    )

    return (
        opcoes_profissao,
        opcoes_cbo,
        opcoes_uf,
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
