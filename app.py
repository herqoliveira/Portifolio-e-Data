from dash import Dash, html, dcc, Input, Output, ALL, ctx, no_update
import plotly.express as px
import pandas as pd


app = Dash(
    __name__,
    suppress_callback_exceptions=True
)

app.title = "Meu Portfólio"


# =========================================================
# DADOS TEMPORÁRIOS
# Depois substituiremos pela pesquisa real.
# =========================================================

dados_exemplo = pd.DataFrame({
    "Tecnologia": [
        "Python",
        "JavaScript",
        "Java",
        "C#",
        "SQL"
    ],
    "Quantidade": [
        42,
        35,
        28,
        22,
        31
    ]
})


grafico_exemplo = px.bar(
    dados_exemplo,
    x="Tecnologia",
    y="Quantidade"
)

grafico_exemplo.update_layout(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",

    font_color="#DAF1DE",

    margin=dict(
        l=20,
        r=20,
        t=30,
        b=20
    ),

    xaxis=dict(
        gridcolor="rgba(142,182,155,0.15)",
        zerolinecolor="rgba(142,182,155,0.25)"
    ),

    yaxis=dict(
        gridcolor="rgba(142,182,155,0.15)",
        zerolinecolor="rgba(142,182,155,0.25)"
    )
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
                        html.Span("SKILLS")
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
                            className="description"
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
                            ação essa que se deve à experiência que absorvi ao trabalhar na escola japonesa Kumon por quase 2 anos.
                            """,
                            className="section-description"
                        ),
                        html.P(
                            """
                            Dedicar minha vida ao estudo matemático por cerca de 4 anos me ajudou a desenvolver um pensamento cartesiano 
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
            Selecione um card para visualizar mais informações.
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
# PÁGINA - SKILLS
# =========================================================

skills = html.Div(

    className="page-content",

    children=[

        html.P(
            "03 / SKILLS",
            className="eyebrow"
        ),

        html.H1("Tecnologias que utilizo."),

        html.P(
            """
            Linguagens, ferramentas, frameworks e competências
            desenvolvidas durante minha formação.
            """,
            className="page-intro"
        ),

        html.Div(

            className="skills-grid",

            children=[

                html.Div("PYTHON", className="skill-card"),
                html.Div("JAVASCRIPT", className="skill-card"),
                html.Div("JAVA", className="skill-card"),
                html.Div("SQL", className="skill-card"),
                html.Div("GIT", className="skill-card"),
                html.Div("DATA SCIENCE", className="skill-card"),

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

        html.P(
            "04 / DATA SCIENCE",
            className="eyebrow"
        ),

        html.H1("Análise de dados."),

        html.P(
            """
            Esta área será substituída pela pesquisa que escolhermos.
            O gráfico abaixo utiliza apenas dados demonstrativos para
            construirmos a interface.
            """,
            className="page-intro"
        ),


        html.Div(

            className="metrics",

            children=[

                html.Div(
                    [
                        html.P("REGISTROS"),
                        html.H2("158")
                    ],
                    className="metric-card"
                ),

                html.Div(
                    [
                        html.P("CATEGORIAS"),
                        html.H2("05")
                    ],
                    className="metric-card green"
                ),

                html.Div(
                    [
                        html.P("MAIOR VALOR"),
                        html.H2("42")
                    ],
                    className="metric-card blue"
                ),

            ]
        ),


        html.Div(

            className="dashboard-grid",

            children=[

                html.Div(

                    className="chart-card",

                    children=[

                        html.H3(
                            "Distribuição por tecnologia"
                        ),

                        dcc.Graph(
                            figure=grafico_exemplo,
                            config={
                                "displayModeBar": False
                            }
                        )
                    ]
                ),

                html.Div(

                    className="insight-card",

                    children=[

                        html.P(
                            "INSIGHT 01",
                            className="section-number"
                        ),

                        html.H2(
                            "Principal descoberta"
                        ),

                        html.P(
                            """
                            Aqui entraremos com uma interpretação
                            estatística dos dados apresentados no
                            dashboard.
                            """
                        )
                    ]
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

    ]
)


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
# EXECUÇÃO
# =========================================================

if __name__ == "__main__":
    app.run(debug=True)