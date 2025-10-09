import logging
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
from utils.regression_utils.step_regression_util import calc_step_regression
from callbacks.correlation_callbacks import utc_options


def register_step_regression_callbacks(app):
    @app.callback(
        [Output('regression-object-select', 'options'),
         Output('regression-object-select', 'value')],
        Input('url', 'pathname'),
        [State('auth-session-store', 'data'),
        State('global-objects-store', 'data')]
    )
    def load_objects_on_step_regression_page(pathname, auth_data, objects_data):
        """Загрузка списка объектов при открытии страницы пошаговой регрессии"""
        if pathname == '/regression/v0' and auth_data and auth_data.get('session_id'):
            ships = objects_data['ships']
            logging.info(f"Число судов: {len(ships)}")
            if ships:
                options = [
                    {'label': f"{ships.get(ship)['name']} (ID: {ship})", 'value': ship}
                    for ship in ships
                ]
                return options, None

            return [], None

        return no_update, no_update

    @app.callback(
        [Output('regression-params-select', 'options'),
         Output('regression-params-select', 'disabled'),
         Output('regression-params-select', 'value'),
         Output('object-loading-spinner', 'children', allow_duplicate=True),
         Output('parameters-store', 'data', allow_duplicate=True)],
        Input('regression-object-select', 'value'),
        State('auth-session-store', 'data'),
        prevent_initial_call=True
    )
    def load_object_parameters(object_id, auth_data):
        if not object_id or not auth_data or not auth_data.get('session_id'):
            return [], True, None, "", {}

        try:
            object_client = ParamsAPIClient(f"{Config.BASE_URL}{Config.PARAMS_URL.format(object_id=object_id)}")
            object_client.set_session_id(auth_data['session_id'])

            # Получаем параметры объекта
            logging.info(f"Запрос на параметры для {object_id}")
            result = object_client.get_object_parameters()

            if result['success']:
                parameters = result['data']['result'].get('data', {})
                logging.info(f"Успешный ответ. Число параметров: {len(parameters)}")

                param_options = [
                    {'label': f"[ {param['number']} ] {param['name']}", 'value': param['id']}
                    for param in parameters
                ]

                param_store = {param['id']: param['name'] for param in parameters}

                # Активируем все элементы управления
                return param_options, False, None, "", param_store
            else:
                error_msg = f"Ошибка загрузки параметров: {result.get('message', 'Неизвестная ошибка')}"
                return [], True, None, error_msg, {}

        except Exception as e:
            error_msg = f"Ошибка: {str(e)}"
            return [], True, None, error_msg, {}

    @app.callback(
        [Output('params-error-message', 'children', allow_duplicate=True),
         Output('date-start', 'disabled'),
         Output('date-step', 'disabled'),
         Output('periods-slider', 'disabled'),
         Output('build-step-regression-btn', 'disabled'),
         Output('regression-params-select', 'disabled', allow_duplicate=True),
         Output('step-time-select', 'disabled'),
         Output('step-utc-select', 'disabled'),
         Output('step-utc-select', 'value'),
         Output('step-utc-select', 'options')
         ],
        Input('regression-params-select', 'value'),
        prevent_initial_call=True
    )
    def validate(selected_params):
        if not selected_params or len(selected_params) != 2:
            error_message = html.Span(
                "⚠️ Выберите ровно 2 параметра",
                style={'fontWeight': 'bold'}
            )
            return error_message, True, True, True, True, False, True, True, no_update, no_update

        success_message = html.Span(
            f"✅ Выбрано 2 параметра",
            style={'color': 'green', 'fontWeight': 'bold'}
        )
        return success_message, False, False, False, False, True, False, False, utc_options[12]['value'], utc_options

    @app.callback(
        Output('periods-value', 'children'),
        Input('periods-slider', 'value')
    )
    def update_periods_value(periods_value):
        return f"Выбрано периодов: {periods_value}"

    @app.callback(
         Output('step-regression-results', 'children'),
        Input('build-step-regression-btn', 'n_clicks'),
        [State('regression-object-select', 'value'),
         State("regression-params-select", "value"),
         State("date-start", 'date'),
         State("date-step", 'value'),
         State('periods-slider', 'value'),
         State('step-time-select', 'value'),
         State('step-utc-select', 'value'),
         State('auth-session-store', 'data'),
         State('parameters-store', 'data')]
    )
    def calculate_step_regression(
            n_clicks,
            object_id,
            selected_params,
            dt_start,
            dt_step,
            periods,
            t_start,
            utc_offset,
            auth_data,
            parameters_store,
    ):
        if n_clicks is None or not all([
            object_id,
            selected_params,
            dt_start,
            dt_step,
            periods,
            t_start,
            utc_offset,
            auth_data,
            parameters_store
        ]):
            return no_update
        date = datetime.strptime(dt_start, "%Y-%m-%d")
        time = datetime.strptime(t_start, "%H:%M:%S")
        dt_start = datetime.combine(date.date(), time.time())

        params_dict = {par : parameters_store.get(par) for par in selected_params}

        result = calc_step_regression(object_id, params_dict, dt_start, dt_step, periods, utc_offset, auth_data)
        return result