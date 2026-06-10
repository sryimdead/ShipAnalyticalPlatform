from dash import html
import dash_bootstrap_components as dbc


def create_objects_page():
    return html.Div([
        dbc.NavbarSimple(
            brand="Список объектов",
            brand_href="/sap/main",
            color="primary",
            dark=True,
            children=[
                dbc.NavItem(dbc.NavLink("Главная", href="/sap/main")),
                dbc.NavItem(dbc.NavLink("Регрессия", href="/sap/regression")),
                dbc.NavItem(dbc.NavLink("Корреляция", href="/sap/correlation"))
            ]
        ),
        dbc.Container([
            html.H1("Список объектов", className="mt-4 text-center"),

            # Индикатор загрузки (видимый на этой странице)
            html.Div(id='objects-loading', className='text-center mb-4'),

            # Контейнер для отображения результатов (видимый на этой странице)
            html.Div(id='objects-results', className='mt-4')
        ])
    ])