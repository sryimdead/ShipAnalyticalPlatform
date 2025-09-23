# correlation_layout.py
from dash import dcc, html
import dash_bootstrap_components as dbc


def create_correlation_page():
    return html.Div([
        dbc.NavbarSimple(
            brand="Корреляционный анализ",
            brand_href="/main",
            color="info",
            dark=True,
            children=[
                dbc.NavItem(dbc.NavLink("Главная", href="/main")),
                dbc.NavItem(dbc.NavLink("Объекты", href="/objects")),
                dbc.NavItem(dbc.NavLink("Регрессия", href="/regression"))
            ]
        ),
        dbc.Container([
            html.H1("Корреляционный анализ", className="mt-4 text-center"),
            html.P("Анализ корреляции между параметрами объектов за выбранный период",
                  className="text-center text-muted mb-4"),

            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader("Выбор объекта, параметров и интервала дат"),
                        dbc.CardBody([
                            dbc.Form([
                                dbc.Row([
                                    dbc.Col([
                                        dbc.Label("Выберите объект", html_for="correlation-object-select"),
                                        dcc.Dropdown(
                                            id="correlation-object-select",
                                            options=[],
                                            placeholder="Выберите объект...",
                                            searchable=True,
                                        ),
                                        html.Div(
                                            dbc.Spinner(color="primary", size="sm", spinner_class_name="mt-2"),
                                            id="object-loading-spinner"
                                        )
                                    ], md=6, className="mb-3"),

                                    dbc.Col([
                                        dbc.Label("Выберите параметры для анализа (минимум 2)",
                                                 html_for="correlation-params-select"),
                                        dcc.Dropdown(
                                            id="correlation-params-select",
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
                                        dbc.Label("Интервал дат", html_for="date-range-select"),
                                        dcc.DatePickerRange(
                                            id="date-range-select",
                                            start_date_placeholder_text="Начальная дата",
                                            end_date_placeholder_text="Конечная дата",
                                            display_format='YYYY-MM-DD',
                                            disabled=True,
                                            className="w-100"
                                        ),
                                        dbc.FormText("Выберите период для анализа данных")
                                    ], md=6, className="mb-3"),

                                    dbc.Col([
                                        dbc.Label("Метод корреляции"),
                                        dbc.Select(
                                            id="correlation-method",
                                            options=[
                                                {"label": "Пирсон", "value": "pearson"},
                                                {"label": "Спирмен", "value": "spearman"},
                                                {"label": "Кендалл", "value": "kendall"}
                                            ],
                                            value="pearson",
                                            disabled=True
                                        ),
                                        dbc.FormText("Выберите метод расчета корреляции")
                                    ], md=6, className="mb-3")
                                ]),

                                dbc.Row([
                                    dbc.Col([
                                        dbc.Label("Время начала", html_for="start-time-select"),
                                        dbc.Input(
                                            id="start-time-select",
                                            type="time",
                                            value="00:00:00",
                                            step="1",
                                            disabled=True,
                                            className="form-control"
                                        ),
                                        dbc.FormText("Время начала дня (по умолчанию 00:00:00)")
                                    ], md=4, className="mb-3"),

                                    dbc.Col([
                                        dbc.Label("Время окончания", html_for="end-time-select"),
                                        dbc.Input(
                                            id="end-time-select",
                                            type="time",
                                            value="00:00:00",
                                            step="1",
                                            disabled=True,
                                            className="form-control"
                                        ),
                                        dbc.FormText("Время окончания дня (по умолчанию 00:00:00)")
                                    ], md=4, className="mb-3"),

                                    dbc.Col([
                                        dbc.Label("UTC", html_for="utc-select"),
                                        dcc.Dropdown(
                                            id="utc-select",
                                            options=[],
                                            disabled=True,
                                        )
                                    ], md=4, className="mb-3"),
                                ]),

                                dbc.Row([
                                    dbc.Col([
                                        dbc.Button(
                                            "Выполнить корреляционный анализ",
                                            id="calculate-correlation-btn",
                                            color="primary",
                                            className="w-100",
                                            disabled=True
                                        )
                                    ], md=12)
                                ])
                            ])
                        ])
                    ], className="mb-4"),

                    html.Div(id="progress-container", style={'display': 'none'}, children=[
                        dcc.Interval(id='progress-update', interval=100, disabled=False),
                        dbc.Progress(id="correlation-progress", value=0, striped=True, animated=True,
                                     className="mb-3", style={'height': '20px'}),
                        html.Div(id="progress-status", className="text-center mb-3")
                    ]),

                    dbc.Card([
                        dbc.CardHeader("Результаты корреляции"),
                        dbc.CardBody([
                            html.Div(id="date-range-info", className="mb-3"),
                            dcc.Loading(
                                id='loading-1',
                                type='circle',
                                children=html.Div(id='correlation-results')
                            ),
                            html.Div(id="correlation-matrix"),
                            html.Div(id="correlation-plot")
                        ])
                    ])
                ], md=12)
            ], justify="center")
        ])
    ])