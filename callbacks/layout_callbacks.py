from typing import Dict, Any, Optional

import dash_bootstrap_components as dbc
from dash import (
    Input,
    State,
    Output,
    html,
    no_update,
)

from components.correlation_layouts.best_corr_layout import create_best_correlation_page
from components.layout import create_main_content
from components.login_form import create_login_form
from components.objects_layout import create_objects_page
from components.correlation_layouts.correlation_layout import create_base_correlation_page
from components.correlation_layouts.main_layout import create_correlation_page
from components.regression_layouts.main_layout import create_regression_page
from components.regression_layouts.state_layout import create_state_regression_page
from components.regression_layouts.step_layout import create_step_regression_page
from components.regression_layouts.cloud_layout import create_cloud_regression_page
from components.regression_layouts.confidence_layout import create_confidence_interval_page


def register_layout_callbacks(app):
    """
    Регистрация коллбэков для основной страницы приложения
    Args:
        app: экземпляр приложения
    """
    @app.callback(
        Output('page-content', 'children'),
        Input('url', 'pathname'),
        State('auth-session-store', 'data'),
        prevent_initial_call=False
    )
    def display_page(pathname: str, auth_data: Dict[str, Any]):
        if not auth_data or not auth_data.get('session_id'):
            return create_login_form()

        if pathname in ('/sap/main', '/sap/'):
            return create_main_content()
        elif pathname == '/sap/objects':
            return create_objects_page()
        elif pathname == '/sap/regression':
            return create_regression_page()
        elif pathname == '/sap/regression/v0':
            return create_step_regression_page()
        elif pathname == '/sap/regression/v1':
            return create_cloud_regression_page()
        elif pathname == '/sap/regression/v2':
            return create_confidence_interval_page()
        elif pathname == '/sap/regression/v3':
            return create_state_regression_page()
        elif pathname == '/sap/correlation':
            return create_correlation_page()
        elif pathname == '/sap/correlation/v0':
            return create_base_correlation_page()
        elif pathname == '/sap/correlation/v1':
            return create_best_correlation_page()

        elif pathname == '/sap/profile':
            return create_main_content()  # временно
        return html.Div([
            html.H1("404 - Страница не найдена"),
            html.P(f"Путь {pathname} не существует"),
            dbc.Button("На главную", href="/sap/main", color="primary")
        ])

    @app.callback(
        [Output('auth-session-store', 'data', allow_duplicate=True),
         Output('url', 'pathname', allow_duplicate=True)],
        Input('logout-button', 'n_clicks'),
        State('auth-session-store', 'data'),
        prevent_initial_call=True
    )
    def logout(n_clicks: Optional[int], auth_data: Dict[str, Any]):
        if n_clicks:
            return {'session_id': None}, '/sap/main'
        return auth_data, no_update
