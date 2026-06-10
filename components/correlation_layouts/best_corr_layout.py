from dash import html, dcc
import dash_bootstrap_components as dbc

def create_best_correlation_page():
    return html.Div([
        dbc.NavbarSimple(
            brand="Корреляционный анализ",
            brand_href="/sap/correlation",
            color="info",
            dark=True,
            children=[
                dbc.NavItem(dbc.NavLink("Главная", href="/sap/main")),
                dbc.NavItem(dbc.NavLink("Объекты", href="/sap/objects")),
                dbc.NavItem(dbc.NavLink("Регрессия", href="/sap/regression"))
            ]
        ),
        dbc.Container([
            html.H1("Корреляционный анализ", className="mt-4 text-center"),
            html.P("Поиск наибольшей корреляции между параметрами объекта за выбранный период",
                   className="text-center text-muted mb-4"),

            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader("Выбор объекта и интервала дат"),
                        dbc.CardBody([
                            dbc.Form([
                                dbc.Row([
                                    dbc.Col([
                                        dbc.Label("Выберите объект", html_for="best-corr-object-select"),
                                        dcc.Dropdown(
                                            id="best-corr-object-select",
                                            options=[],
                                            placeholder="Выберите объект...",
                                            searchable=True,
                                            disabled=True
                                        )
                                    ], md=6, className="mb-3"),

                                    dbc.Col([
                                        dbc.Label("Укажите интервал дат", html_for="best-corr-date-range"),
                                        dcc.DatePickerRange(
                                            id="best-corr-date-range",
                                            start_date_placeholder_text="Начальная дата",
                                            end_date_placeholder_text="Конечная дата",
                                            display_format="DD-MM-YYYY",
                                            disabled=True,
                                            className="w-100"
                                        )
                                    ], md=6, className="mb-3"),
                                ]),

                                dbc.Row([
                                    dbc.Col([
                                        dbc.Button(
                                            "Расчитать корреляцию параметров",
                                            id="calc-best-corr-btn",
                                            color="primary",
                                            className="w-100",
                                            disabled=True
                                        )
                                    ], md=12)
                                ])
                            ])
                        ])
                    ], className="mb-4"),

                    html.Div(id="best-corr-results"),
                    dbc.Progress(
                        id="all-cors-progress",
                        value=0,
                        max=100,
                        color="success",
                        striped=True,
                        animated=True,
                        style={
                            'height': '25px',
                            'margin': '10px 0',
                            'border-radius': '10px',
                            'visibility': 'hidden'
                        }
                    ),

                    dcc.Store(id="params-dict-store", storage_type="memory"),
                    dcc.Store(id="all-coefs-store", storage_type="memory"),
                    dcc.Store(id='all-picked', storage_type="memory"),
                    dcc.Store(id='sorting', storage_type="memory"),
                    dcc.Store(id='threshold-value', storage_type="memory"),

                ])
            ]),

            dbc.Row([
                dbc.Col([
                    dbc.Button(
                        "Расчитать корреляцию",
                        id="calc-base-corr-btn",
                        color="primary",
                        className="w-100",
                        disabled=True
                    )
                ], md=12)
            ]),
            dbc.Progress(
                id="best-corr-progress",
                value=0,
                max=100,
                color="success",
                striped=True,
                animated=True,
                style={
                    'height': '25px',
                    'margin': '10px 0',
                    'border-radius': '10px',
                    'visibility': 'hidden'
                }
            ),
            html.Div(id="best-corr-calculation-results")
        ])
    ])

def create_coefs_card(length: int):
    return html.Div([
        dbc.Card([
            dbc.CardHeader([
                html.Div("Выберите пары параметров"),
                dbc.Input(id="best-corr-search", placeholder="поиск параметров"),
                dbc.Pagination(
                    id="corr-pagination",
                    max_value=((length + 4) // 10),
                    first_last=True,
                    previous_next=True,
                    fully_expanded=False,
                    size="sm",
                    active_page=1
                )
            ], style={"display": "flex", "justifyContent": "space-between", "alignItems": "center"}),
            html.Div(id="coefs-page-content")
        ])
    ])