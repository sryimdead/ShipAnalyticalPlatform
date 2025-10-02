from datetime import datetime

from dash import (
    Input,
    State,
    Output,
    html,
    no_update,
)

from config import Config
from services.api_client import ParamsAPIClient
from services.objects_service import objects_service
from services.parameter_service import parameter_service
from utils.regression_utils.confidence_interval_util import calc_confidence_interval


def register_confidence_interval_callbacks(app):
    @app.callback(
        [Output("confidence-interval-object-select", 'options'),
         Output("confidence-interval-object-select", 'value')],
        Input('url', 'pathname'),
        State('auth-session-store', 'data')
    )
    def load_objects_on_confidence_interval_page(pathname, auth_data):
        """Загрузка списка объектов при открытии страницы пошаговой регрессии"""
        if pathname == '/regression/v2' and auth_data and auth_data.get('session_id'):
            ships = objects_service.get_ships()

            if ships:
                options = [
                    {'label': f"{ship['name']} (ID: {ship['id']})", 'value': ship['id']}
                    for ship in ships
                ]
                return options, None

            return [], None

        return no_update, no_update

    @app.callback(
        [Output("confidence-interval-params-select", 'options'),
         Output("confidence-interval-params-select", 'disabled'),
         Output("confidence-interval-params-select", 'value'),
         Output("confidence-object-loading-spinner", 'children')],
        Input('confidence-interval-object-select', 'value'),
        State('auth-session-store', 'data')
    )
    def load_confidence_object_parameters(object_id, auth_data):
        if not object_id or not auth_data or not auth_data.get('session_id'):
            return [], True, None, ""

        try:
            object_client = ParamsAPIClient(f"{Config.BASE_URL}{Config.PARAMS_URL.format(object_id=object_id)}")
            object_client.set_session_id(auth_data['session_id'])

            # Получаем параметры объекта
            result = object_client.get_object_parameters()

            if result['success']:
                parameters = result['data']['result'].get('data', {})
                parameter_service.set_parameters_data(parameters)
                param_options = [
                    {'label': f"[ {param['number']} ] {param['name']}", 'value': param['id']}
                    for param in parameters
                ]

                # Активируем все элементы управления
                return param_options, False, None, ""
            else:
                error_msg = f"Ошибка загрузки параметров: {result.get('message', 'Неизвестная ошибка')}"
                return [], True, None, error_msg

        except Exception as e:
            error_msg = f"Ошибка: {str(e)}"
            return [], True, None, error_msg

    @app.callback(
        [Output('confidence-params-error-message', 'children'),
         Output('confidence-date-select', 'disabled'),
         Output('confidence-slider', 'disabled'),
         Output('build-confidence-btn', 'disabled'),
         Output("confidence-interval-params-select", 'disabled', allow_duplicate=True)],
        Input("confidence-interval-params-select", 'value'),
        prevent_initial_call=True
    )
    def validate(selected_params):
        if not selected_params or len(selected_params) != 2:
            error_message = html.Span(
                "⚠️ Выберите ровно 2 параметра",
                style={'fontWeight': 'bold'}
            )
            return error_message, True, True, True, False

        success_message = html.Span(
            f"✅ Выбрано 2 параметра",
            style={'color': 'green', 'fontWeight': 'bold'}
        )
        return success_message, False, False, False, True

    @app.callback(
        Output("confidence-interval-results", 'children'),
        Input("build-confidence-btn", 'n_clicks'),
        [State("confidence-interval-object-select", 'value'),
         State("confidence-interval-params-select", "value"),
         State("confidence-date-select", 'start_date'),
         State("confidence-date-select", 'end_date'),
         State("confidence-slider", 'value'),
         State('auth-session-store', 'data')]
    )
    def calculate_confidence_interval(n_clicks, object_id, selected_params, start, finish, confidence, auth_data):
        if n_clicks is None or not all([
            object_id,
            selected_params,
            start,
            finish,
            confidence,
            auth_data
        ]):
            return no_update

        dt_start = datetime.strptime(start, "%Y-%m-%d")
        dt_finish = datetime.strptime(finish, "%Y-%m-%d")
        return calc_confidence_interval(object_id, selected_params, dt_start, dt_finish, confidence, auth_data)