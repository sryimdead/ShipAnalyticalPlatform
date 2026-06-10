from dash import dcc, html
import dash_bootstrap_components as dbc


def create_cloud_regression_page():
    return html.Div([
        dbc.NavbarSimple(
            brand="Облачная регрессия",
            brand_href="/sap/regression",
            color="info",
            dark=True,
            children=[
                dbc.NavItem(dbc.NavLink("Главная", href="/sap/main")),
                dbc.NavItem(dbc.NavLink("Объекты", href="/sap/objects")),
                dbc.NavItem(dbc.NavLink("Корреляция", href="/sap/correlation"))
            ]
        ),
        dbc.Container([
            html.P("Анализ регрессии между параметрами объекта за выбранные периоды",
                   className="text-center text-muted mb-4"),
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader("Выбор объекта, параметров и временных интервалов"),
                        dbc.CardBody([
                            dbc.Form([
                                dbc.Row([
                                    dbc.Col([
                                        dbc.Label("Выберите объект", html_for="cloud-regression-object-select"),
                                        dcc.Dropdown(
                                            id="cloud-regression-object-select",
                                            options=[],
                                            placeholder="Выберите объект...",
                                            searchable=True
                                        ),
                                        html.Div(
                                            dbc.Spinner(color="primary", size="sm", spinner_class_name="mt-2"),
                                            id="object-loading-spinner"
                                        )
                                    ], md=6, className="mb-3"),

                                    dbc.Col([
                                        dbc.Label("Выберите 2 параметра для анализа",
                                                  html_for="cloud-regression-params-select"),
                                        dcc.Dropdown(
                                            id="cloud-regression-params-select",
                                            options=[],
                                            placeholder="Сначала выберите объект",
                                            disabled=True,
                                            multi=True,
                                            searchable=True,
                                        ),
                                        html.Div(id="cloud-params-error-message", className="text-danger mt-2")
                                    ], md=6, className="mb-3")
                                ]),

                                dbc.Row([
                                    dbc.Col([
                                        dbc.Label("Количество интервалов", html_for="intervals-num"),
                                        dcc.Slider(
                                            id="intervals-num",
                                            min=1,
                                            max=5,
                                            step=1,
                                            value=1,
                                            disabled=True,
                                        )
                                    ], md=6, className="mb-3")
                                ]),

                                html.Div(id="intervals-pickers", className="mb-3"),
                                dbc.Row([
                                    dbc.Col([
                                        dbc.Button(
                                            "Построить регрессию",
                                            id="build-cloud-regression-btn",
                                            color="primary",
                                            className="w-100",
                                            disabled=True,
                                            size="lg"
                                        )
                                    ], md=12, className="mb-3")
                                ])
                            ])
                        ])
                    ])
                ])
            ]),

            dbc.Row([
                dbc.Col([
                    dcc.Loading(
                        id='loading-1',
                        type='circle',
                        children=html.Div(id='cloud-regression-results')
                    )
                ], md=12, className="mb-3")
            ])
        ])
    ])