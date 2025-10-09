import logging
from datetime import datetime

import dash_bootstrap_components as dbc
from dash import (
    ALL,
    Input,
    State,
    Output,
    dcc,
    html,
    no_update,
)

from config import Config
from services.api_client import ParamsAPIClient
from utils.regression_utils.cloud_regression_util import calc_cloud_regression


def register_cloud_regression_callbacks(app):
    @app.callback(
        [Output('cloud-regression-object-select', 'options'),
         Output('cloud-regression-object-select', 'value')],
        Input('url', 'pathname'),
        State('auth-session-store', 'data'),
        State('global-objects-store', 'data'),
    )
    def load_objects_on_cloud_regression_page(pathname, auth_data, objects_store):
        if pathname == '/regression/v1' and auth_data and auth_data.get('session_id'):
            ships = objects_store['ships']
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
        [Output('cloud-regression-params-select', 'options'),
         Output('cloud-regression-params-select', 'disabled'),
         Output('cloud-regression-params-select', 'value'),
         Output('object-loading-spinner', 'children', allow_duplicate=True),
         Output('parameters-store', 'data', allow_duplicate=True)],
        Input('cloud-regression-object-select', 'value'),
        State('auth-session-store', 'data'),
        prevent_initial_call=True
    )
    def load_cloud_object_parameters(object_id, auth_data):
        if not object_id or not auth_data or not auth_data.get('session_id'):
            return [], True, None, "", {}

        try:
            object_client = ParamsAPIClient(f"{Config.BASE_URL}{Config.PARAMS_URL.format(object_id=object_id)}")
            object_client.set_session_id(auth_data['session_id'])

            # Получаем параметры объекта
            result = object_client.get_object_parameters()

            if result['success']:
                parameters = result['data']['result'].get('data', {})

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
        [Output('intervals-num','disabled'),
         Output('cloud-params-error-message', 'children'),
         Output({'type': 'interval', 'index': 0}, 'disabled'),
         Output('cloud-regression-params-select', 'disabled', allow_duplicate=True)],
        Input("cloud-regression-params-select", "value"),
        prevent_initial_call=True
    )
    def validate_params(selected_params):
        if not selected_params or len(selected_params) != 2:
            error_message = html.Span(
                "⚠️ Выберите ровно 2 параметра",
                style={'fontWeight': 'bold'}
            )
            return True, error_message, True, False

        success_message = html.Span(
            f"✅ Выбрано 2 параметра",
            style={'color': 'green', 'fontWeight': 'bold'}
        )
        return False, success_message, False, True

    @app.callback(
        Output("intervals-pickers", "children"),
        Input("intervals-num", "value")
    )
    def create_intervals_pickers(intervals_num):
        pickers = []
        for i in range(intervals_num):
            pickers.append(dbc.Col([
                dbc.Label(f"Интервал {i+1}", html_for=f"interval{i}"),
                dbc.Row(dcc.DatePickerRange(
                id={'type': 'interval', 'index': i},
                start_date_placeholder_text="Начальная дата",
                end_date_placeholder_text="Конечная дата",
                display_format='YYYY-MM-DD',
                className='w-100'
                ))
            ], className="mb-3"))

        return pickers

    @app.callback(
        Output('build-cloud-regression-btn', 'disabled'),
        [Input({'type': 'interval', 'index': ALL}, 'start_date'),
        Input({'type': 'interval', 'index': ALL}, 'end_date')],
        State('intervals-num', 'value')
    )
    def validate_intervals(starts, ends, intervals_num):
        if len(starts) < intervals_num or len(ends) < intervals_num:
            return True
        for start, end in zip(starts, ends):
            if not start or not end:
                return True

        return False


    @app.callback(
        Output('cloud-regression-results', 'children'),
        Input('build-cloud-regression-btn', 'n_clicks'),
        [State('cloud-regression-object-select', 'value'),
         State('cloud-regression-params-select', 'value'),
         State({'type': 'interval', 'index': ALL}, 'start_date'),
         State({'type': 'interval', 'index': ALL}, 'end_date'),
         State('auth-session-store', 'data'),
         State('parameters-store', 'data')]
    )
    def calculate_cloud_regression(n_clicks, object_id, selected_params, starts, ends, auth_data, parameters_store):
        if n_clicks is None:
            return no_update

        dt_starts = [datetime.strptime(start, "%Y-%m-%d") for start in starts]
        dt_ends = [datetime.strptime(end, "%Y-%m-%d") for end in ends]
        params_dict = {par:parameters_store.get(par) for par in selected_params}
        return calc_cloud_regression(object_id, params_dict, dt_starts, dt_ends, auth_data)