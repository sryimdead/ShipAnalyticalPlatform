from dash import html
import dash_bootstrap_components as dbc


def create_regression_page():
    return html.Div([
        dbc.NavbarSimple(
            brand="Анализ регрессии",
            brand_href="/sap/main",
            color="success",
            dark=True,
            children=[
                dbc.NavItem(dbc.NavLink("Главная", href="/sap/main")),
                dbc.NavItem(dbc.NavLink("Объекты", href="/sap/objects")),
                dbc.NavItem(dbc.NavLink("Корреляция", href="/sap/correlation"))
            ]
        ),
        dbc.Container([
            html.H1("Регрессионный анализ", className="mt-4 text-center"),
            html.P("Выберите опцию анализа", className="text-center text-muted mb-5"),

            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            dbc.ButtonGroup([
                                dbc.Button("Регрессия по состояниям", href="/sap/regression/v3", color="primary",
                                           className="me-2"),
                                dbc.Button("Пошаговая регрессия", href="/sap/regression/v0", color="primary", className="me-2"),
                                dbc.Button("Облачная регрессия", href="/sap/regression/v1", color="primary", className="me-2"),
                                dbc.Button("Доверительный интервал", href="/sap/regression/v2", color="primary", className="me-2"),
                            ], vertical=True, className="w-100")
                        ])
                    ])
                ], md=6, className="mx-auto")
            ]),

        ])
    ])