# Callback для авторизации
from dash import Input, Output, State, no_update
import dash_bootstrap_components as dbc
from services.auth_service import AuthService

auth_service = AuthService()


def register_auth_callbacks(app):
    @app.callback(
        [Output('login-alert', 'children'),
         Output('auth-session-store', 'data'),
         Output('login-username', 'value'),
         Output('login-password', 'value'),
         Output('login-button', 'disabled'),
         Output('url', 'pathname')],
        Input('login-button', 'n_clicks'),
        [State('login-username', 'value'),
         State('login-password', 'value')],
        prevent_initial_call=True
    )
    def handle_login(n_clicks, username, password):
        if n_clicks is None or n_clicks == 0:
            return no_update, no_update, no_update, no_update, no_update, no_update

        if n_clicks > 0:
            if not username or not password:
                alert = dbc.Alert("Заполните все поля", color="warning")
                return alert, no_update, no_update, no_update, False, no_update

            result = auth_service.authenticate(username, password)

            if result['success']:
                session_id = result.get('session_id')

                alert = dbc.Alert(
                    "Успешный вход в систему!",
                    color="success",
                    dismissable=True,
                    duration=3000
                )

                return alert, {'session_id': session_id}, '', '', False, '/main'

            else:
                alert = dbc.Alert(
                    f"Ошибка авторизации: {result.get('message', 'Неизвестная ошибка')}",
                    color="danger",
                    dismissable=True
                )
                return alert, no_update, username, '', False, no_update

        return no_update, no_update, no_update, no_update, no_update, no_update