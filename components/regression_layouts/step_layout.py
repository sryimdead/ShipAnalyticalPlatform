from dash import dcc, html
import dash_bootstrap_components as dbc


def create_step_regression_page():
    return html.Div([
        dbc.NavbarSimple(
            brand="Регрессия периодов",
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
                        dbc.CardHeader("Выбор объекта, параметров, начальной даты и шага"),
                        dbc.CardBody([
                            dbc.Form([
                                dbc.Row([
                                    dbc.Col([
                                        dbc.Label("Выберите объект", html_for="regression-object-select"),
                                        dcc.Dropdown(
                                            id="regression-object-select",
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
                                                  html_for="regression-params-select"),
                                        dcc.Dropdown(
                                            id="regression-params-select",
                                            options=[],
                                            placeholder="Сначала выберите объект",
                                            disabled=True,
                                            multi=True,
                                            searchable=True,
                                        ),
                                        html.Div(id="params-error-message", className="text-danger mt-2")
                                    ], md=6, className="mb-3")

                                ]),

                                dbc.Row([
                                    dbc.Col([
                                        dbc.Label("Дата начала", html_for="date_start"),
                                        dcc.DatePickerSingle(
                                            id="date-start",
                                            placeholder="Введите начальную дату",
                                            display_format="YYYY-MM-DD",
                                            disabled=True,
                                            className="w-100",
                                        )
                                    ], md=4, className="mb-3"),
                                    dbc.Col([
                                        dbc.Label("Время начала временного интервала", html_for="end-time-select"),
                                        dbc.Input(
                                            id="step-time-select",
                                            type="time",
                                            value="00:00:00",
                                            step="1",
                                            disabled=True,
                                            className="form-control"
                                        ),
                                    ], md=4, className="mb-3"),
                                    dbc.Col([
                                        dbc.Label("Шаг", html_for="date_step"),
                                        dcc.Dropdown(
                                            id="date-step",
                                            placeholder="Выберите временной шаг",
                                            options=[
                                                {'label': '1 час', 'value': 3600},
                                                {'label': '1 день', 'value': 86400},
                                                {'label': '1 неделя', 'value': 604800},
                                                {'label': '30 дней', 'value': 2592000},
                                            ],
                                            value=3600,
                                            disabled=True,
                                        )
                                    ], md=4, className="mb-3")
                                ]),

                                dbc.Row([
                                    dbc.Col([
                                        dbc.Label("Количество шагов", html_for="periods-slider"),
                                        dcc.Slider(
                                            id="periods-slider",
                                            min=0,
                                            max=30,
                                            step=1,
                                            value=10,
                                            marks={
                                                0: '0',
                                                5: '5',
                                                10: '10',
                                                15: '15',
                                                20: '20',
                                                25: '25',
                                                30: '30'
                                            },
                                            disabled=True,
                                            tooltip={"placement": "bottom", "always_visible": True}
                                        ),
                                        html.Div(id="periods-value", className="text-center text-muted mt-2",
                                                 children="Выбрано периодов: 10")
                                    ], md=8, className="mb-3"),
                                    dbc.Col([
                                        dbc.Label("UTC", html_for="utc-select"),
                                        dcc.Dropdown(
                                            id="step-utc-select",
                                            options=[],
                                            disabled=True,
                                        )
                                    ], md=4, className="mb-3")
                                ]),

                                dbc.Row([
                                    dbc.Col([
                                        dbc.Button(
                                            "Построить регрессию",
                                            id="build-step-regression-btn",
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
                        children=html.Div(id='step-regression-results')
                    )
                ], md=12, className="mb-3")
            ])
        ])
    ])