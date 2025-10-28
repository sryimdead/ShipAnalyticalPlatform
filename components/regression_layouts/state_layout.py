from typing import List

from dash import html, dcc
import dash_bootstrap_components as dbc


def create_state_regression_page():
    return html.Div([
        dbc.NavbarSimple(
            brand="Регрессия параметров по состояниям",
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
            html.P("Анализ регрессии между параметрами объекта с выбором фактов состояний",
                   className="text-center text-muted mb-4"),
            dbc.Card([
                dbc.CardHeader("Выбор объекта, параметров и временного интервала"),
                dbc.CardBody([
                    dbc.Form([
                        dbc.Row([
                            dbc.Col([
                                dbc.Label("Выберите объект", html_for="state-regression-object-select"),
                                dcc.Dropdown(
                                    id="state-regression-object-select",
                                    options=[],
                                    placeholder="Выберите объект...",
                                    searchable=True,
                                )
                            ], md=6, className="mb-3"),
                            dbc.Col([
                                dbc.Label("Выберите 2 параметра", html_for="state-regression-params-select"),
                                dcc.Dropdown(
                                    id="state-regression-params-select",
                                    options=[],
                                    disabled=True,
                                    multi=True,
                                    searchable=True,
                                ),
                                html.Div(id="state-regression-params-error-message", className="text-danger mt-2")
                            ], md=6, className="mb-3")
                        ]),
                        dbc.Row([
                            dbc.Col([
                                dbc.Label("Укажите временной интервал", html_for="state-regression-date-select"),
                                dcc.DatePickerRange(
                                    id="state-regression-date-select",
                                    start_date_placeholder_text="Начальная дата",
                                    end_date_placeholder_text="Конечная дата",
                                    display_format='DD-MM-YYYY',
                                    disabled=True,
                                    className="w-100"
                                ),
                            ], md=12, className="mb-3"),
                        ])
                    ])
                ])
            ]),
            html.Div(id="state-regression-modeset"),
            html.Div(id="state-regression-ranges-picker"),
            dbc.Row([
                dbc.Col([
                    dbc.Button(
                        "Построить регрессию",
                        id="build-state-regression-btn",
                        color="primary",
                        className="w-100",
                        disabled=True,
                        size="lg"
                    )
                ], md=12, className="mb-3")
            ]),
            dcc.Loading(
                id='state-regression-result-loading',
                type='circle',
                children=html.Div(id='state-regression-results')
            ),
            dcc.Store(id='facts-store', storage_type='memory'),
            dcc.Store(id='using-state', storage_type='memory'),
            dcc.Store(id='strict-bounds', storage_type='memory'),
            dcc.Store(id='all-facts-picked', storage_type='memory'),
            dcc.Store(id='states-store', storage_type='memory'),
            dcc.Store(id='state-choice', storage_type='memory'),
            dcc.Store(id='regression-results-store', storage_type='memory'),
            dcc.Store(id='parameter-data-store', storage_type='memory'),
            dcc.Download(id="download-regression-csv")

        ])
    ])

def create_state_modeset_card():
    return dbc.Card([
        dbc.CardHeader("Настройки режима построения регрессии"),
        dbc.CardBody([
            dbc.Form([
                dbc.Row([
                    dbc.Col([
                        dbc.Switch(
                            id="states-switch",
                            value=False,
                            label="Использовать состояния",
                            className="mt-2"
                        )
                    ], md=4, className="mb-3"),
                    dbc.Col([
                        dbc.Switch(
                            id="strict-switch",
                            value=False,
                            label="Строгие границы",
                            disabled=True,
                            className="mt-2"
                        )
                    ], md=4, className="mb-3"),
                    dbc.Col([
                        dbc.Label("Выберите состояние", html_for="state-select"),
                        dcc.Dropdown(
                            id="state-select",
                            options=[],
                            disabled=True,
                            multi=False,
                            searchable=True,
                        )
                    ], md=4, className="mb-3")
                ])

            ])
        ])
    ])


def create_state_range_picker(length: int):
    return html.Div([
        dbc.Card([
            dbc.CardHeader([
                html.Div("Выберите факты состояния"),
                dbc.Pagination(
                    id="facts-pagination",
                    max_value=((length + 4) // 5),
                    first_last=True,
                    previous_next=True,
                    fully_expanded=False,
                    size="sm",
                    active_page=1
                )
            ], style={"display": "flex", "justifyContent": "space-between", "alignItems": "center"}),
            html.Div(id="current-page-content"),
            dbc.Row([
                dbc.Col([
                    dbc.Button(
                        "Сортировать по убыванию длительности",
                        id="sort-facts-btn",
                        color="primary",
                        className="w-100",
                        disabled=False,
                        size="lg"
                    )
                ], md=12, className="mb-3")
            ]),
        ])
    ])