# Callback'ы для управления layout
from dash import Input, Output, State, html, no_update
import dash_bootstrap_components as dbc
from components.layout import create_main_content
from components.objects_layout import create_objects_page
from components.regression_layouts.cloud_layout import create_cloud_regression_page
from components.regression_layouts.confidence_layout import create_confidence_interval_page
from components.regression_layouts.main_layout import create_regression_page

from components.correlation_layout import create_correlation_page
from components.login_form import create_login_form
from components.regression_layouts.step_layout import create_step_regression_page


def register_layout_callbacks(app):
    @app.callback(
        Output('page-content', 'children'),
        Input('url', 'pathname'),
        State('auth-session-store', 'data'),
        prevent_initial_call=False
    )
    def display_page(pathname, auth_data):
        # Проверяем авторизацию
        if not auth_data or not auth_data.get('session_id'):
            return create_login_form()

        # Роутинг для авторизованных пользователей
        if pathname == '/main' or pathname == '/':
            return create_main_content()
        elif pathname == '/objects':
            return create_objects_page()
        elif pathname == '/regression':
            return create_regression_page()
        elif pathname == '/regression/v0':
            return create_step_regression_page()
        elif pathname == '/regression/v1':
            return create_cloud_regression_page()
        elif pathname == '/regression/v2':
            return create_confidence_interval_page()
        elif pathname == '/correlation':
            return create_correlation_page()
        elif pathname == '/profile':
            return create_main_content()  # временно
        else:
            return html.Div([
                html.H1("404 - Страница не найдена"),
                html.P(f"Путь {pathname} не существует"),
                dbc.Button("На главную", href="/main", color="primary")
            ])

    @app.callback(
        [Output('auth-session-store', 'data', allow_duplicate=True),
         Output('url', 'pathname', allow_duplicate=True)],
        Input('logout-button', 'n_clicks'),
        State('auth-session-store', 'data'),
        prevent_initial_call=True
    )
    def logout(n_clicks, auth_data):
        if n_clicks:
            return {'session_id': None}, '/main'
        return auth_data, no_update