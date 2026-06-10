# Основной layout приложения
from dash import dcc, html
import dash_bootstrap_components as dbc


def create_main_content():
    return html.Div([
        dbc.Navbar(
            dbc.Container([
                html.A("DOTS - SAP (Ship Analytical Platform)", className="navbar-brand", href="/sap/main"),
                dbc.NavbarToggler(id="navbar-toggler"),
                dbc.Collapse(
                    dbc.Nav([
                        dbc.NavItem(dbc.NavLink("Главная", href="/sap/main")),
                        dbc.NavItem(dbc.NavLink("Объекты", href="/sap/objects")),
                        dbc.NavItem(dbc.NavLink("Регрессия", href="/sap/regression")),
                        dbc.NavItem(dbc.NavLink("Корреляция", href="/sap/correlation")),
                        dbc.NavItem(
                            dbc.Button(
                                "Выйти",
                                id='logout-button',
                                color='outline-light',
                                size='sm',
                                className='ms-2'
                            )
                        )
                    ], className="ms-auto", navbar=True),
                    id="navbar-collapse",
                    navbar=True,
                ),
            ]),
            color="primary",
            dark=True,
        ),
        dbc.Container([
            html.H1("Главная страница", className="mt-4 text-center"),
            html.P("Добро пожаловать в аналитическую платформу DOTS!", className="text-center text-muted mb-5"),

            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader("Быстрый доступ", className="text-center h5"),
                        dbc.CardBody([
                            dbc.ButtonGroup([
                                dbc.Button("Список объектов", href="/sap/objects", color="primary", className="me-2"),
                                dbc.Button("Регрессия", href="/sap/regression", color="success", className="me-2"),
                                dbc.Button("Корреляция", href="/sap/correlation", color="info")
                            ], vertical=True, className="w-100")
                        ])
                    ])
                ], md=6, className="mx-auto")
            ]),

        ])
    ])
