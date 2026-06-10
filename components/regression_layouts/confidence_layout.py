from dash import dcc, html
import dash_bootstrap_components as dbc


def create_confidence_interval_page():
    return html.Div([
        dbc.NavbarSimple(
            brand="Доверительный интервал для регрессии",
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
            html.P("Анализ принадлежности точек регрессии доверительному интервалу",
                   className="text-center text-muted mb-4"),
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader("Выбор объекта, параметров, временного интервала и степени доверия"),
                        dbc.CardBody([
                            dbc.Form([
                                dbc.Row([
                                    dbc.Col([
                                        dbc.Label("Выберите объект", html_for="confidence_interval_object_select"),
                                        dcc.Dropdown(
                                            id="confidence-interval-object-select",
                                            options=[],
                                            placeholder="Выберите объект...",
                                            searchable=True
                                        ),
                                        html.Div(
                                            dbc.Spinner(color="primary", size="sm", spinner_class_name="mt-2"),
                                            id="confidence-object-loading-spinner"
                                        )
                                    ], md=6, className="mb-3"),
                                    dbc.Col([
                                        dbc.Label("Выберите 2 параметра для анализа",
                                                  html_for="cloud-regression-params-select"),
                                        dcc.Dropdown(
                                            id="confidence-interval-params-select",
                                            options=[],
                                            placeholder="Сначала выберите объект",
                                            disabled=True,
                                            multi=True,
                                            searchable=True,
                                        ),
                                        html.Div(id="confidence-params-error-message", className="text-danger mt-2")
                                    ], md=6, className="mb-3")
                                ]),
                                dbc.Row([
                                    dbc.Col([
                                        dbc.Label("Временной интервал", html_for="confidence-date-select"),
                                        dcc.DatePickerRange(
                                            id="confidence-date-select",
                                            start_date_placeholder_text="Начальная дата",
                                            end_date_placeholder_text="Конечная дата",
                                            display_format='YYYY-MM-DD',
                                            disabled=True,
                                            className="w-100"
                                        ),
                                    ], md=6, className="mb-3"),
                                    dbc.Col([
                                        dbc.Label("Степень доверия", html_for="confidence-slider"),
                                        dcc.Slider(
                                            id="confidence-slider",
                                            min=0,
                                            max=100,
                                            step=1,
                                            value=75,
                                            marks={
                                                i*10: f'{i*10}' for i in range(0, 10)
                                            },
                                            disabled=True,
                                            tooltip={"placement": "bottom", "always_visible": True}
                                        ),
                                    ], md=6, className="mb-3")
                                ]),
                                dbc.Row([
                                    dbc.Col([
                                        dbc.Button(
                                            "Построить регрессию",
                                            id="build-confidence-btn",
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
                        children=html.Div(id='confidence-interval-results')
                    )
                ], md=12, className="mb-3")
            ])
        ])
    ])