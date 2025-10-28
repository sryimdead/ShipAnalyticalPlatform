from dash import html
import dash_bootstrap_components as dbc


def create_correlation_page():
    return html.Div([
        dbc.NavbarSimple(
            brand="Анализ корреляции",
            brand_href="/sap/main",
            color="success",
            dark=True,
            children=[
                dbc.NavItem(dbc.NavLink("Главная", href="/sap/main")),
                dbc.NavItem(dbc.NavLink("Объекты", href="/sap/objects")),
                dbc.NavItem(dbc.NavLink("Регрессия", href="/sap/regression"))
            ]
        ),
        dbc.Container([
            html.H1("Корреляционный анализ", className="mt-4 text-center"),
            html.P("Выберите опцию анализа", className="text-center text-muted mb-5"),

            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            dbc.ButtonGroup([
                                dbc.Button("Корреляция параметров", href="/sap/correlation/v0", color="primary",
                                           className="me-2"),
                                dbc.Button("Поиск параметров с наибольшей корреляцией", href="/sap/correlation/v1", color="primary", className="me-2"),
                            ], vertical=True, className="w-100")
                        ])
                    ])
                ], md=6, className="mx-auto")
            ]),

        ])
    ])