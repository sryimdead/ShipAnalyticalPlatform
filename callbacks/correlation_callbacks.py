# correlation_callbacks.py
import logging
import threading
from queue import Queue
from datetime import datetime

import pandas as pd
import dash_bootstrap_components as dbc
from dash import (
    Input,
    State,
    Output,
    html,
    no_update,
)

from config import Config
from utils.base_util import prepare_historical_data
from services.objects_service import objects_service
from services.parameter_service import parameter_service
from services.api_client import ParamsAPIClient, ParameterDataAPIClient
from utils.correlation_util import (
    create_matrix_display,
    create_results_display,
    create_correlation_heatmap,
    generate_correlation_report,
    calculate_correlation_matrix,
)

utc_options = [
    {'label': f'UTC {zone}','value': f'{zone * 3600}'} for zone in range(-12, 14)
]

progress_values_queue = Queue()
progress_statuses_queue = Queue()
progress_values_queue.put(0)
progress_statuses_queue.put("Начало загрузки...")
global_results = None
global_matrix = None
global_plot = None
global_error = None


def register_correlation_callbacks(app):
    """
    Регистрация коллбэков для страницы вычисления корреляции
    Args:
        app: экземпляр приложения
    """

    @app.callback(
        [Output('correlation-object-select', 'options'),
         Output('correlation-object-select', 'value')],
        Input('url', 'pathname'),
        State('auth-session-store', 'data')
    )
    def load_objects_on_correlation_page(pathname, auth_data):
        """Загрузка списка объектов при открытии страницы корреляции"""
        if pathname == '/correlation' and auth_data and auth_data.get('session_id'):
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
        [Output('correlation-params-select', 'options'),
         Output('correlation-params-select', 'disabled'),
         Output('correlation-params-select', 'placeholder'),
         Output('date-range-select', 'disabled'),
         Output('correlation-method', 'disabled'),
         Output('object-loading-spinner', 'children', allow_duplicate=True),
         Output('params-error-message', 'children'),
         Output('calculate-correlation-btn', 'disabled')],
        Input('correlation-object-select', 'value'),
        State('auth-session-store', 'data'),
        prevent_initial_call=True
    )
    def load_object_parameters(object_id, auth_data):
        """Загрузка параметров выбранного объекта и настройка дат"""
        if not object_id or not auth_data or not auth_data.get('session_id'):
            return [], True, "Сначала выберите объект", True, True, "", "", True

        objects_service.get_object_by_id(object_id)
        try:
            object_client = ParamsAPIClient(f"{Config.BASE_URL}{Config.PARAMS_URL.format(object_id=object_id)}")
            object_client.set_session_id(auth_data['session_id'])

            # Получаем параметры объекта
            logging.info(f"Запрос на параметры для {object_id}")
            result = object_client.get_object_parameters()

            if result['success']:
                parameters = result['data']['result'].get('data', {})
                logging.info(f"Успешный ответ. Число параметров: {len(parameters)}")
                parameter_service.set_parameters_data(parameters)
                logging.info(f"Записаны параметры, количество: {len(parameter_service.parameters_data)}")
                param_options = [
                    {'label': f"[ {param['number']} ] {param['name']}", 'value': param['id']}
                    for param in parameters
                ]

                return param_options, False, None, False, False, "", "", True
            error_msg = f"Ошибка загрузки параметров: {result.get('message', 'Неизвестная ошибка')}"
            logging.critical(error_msg)
            return [], True, None, True, True, error_msg, "", True

        except Exception as e:
            error_msg = f"Ошибка во время загрузки параметров: {str(e)}"
            logging.critical(error_msg)
            return [], True, None, True, True, error_msg, "", True

    @app.callback(
        [Output('params-error-message', 'children', allow_duplicate=True),
         Output('calculate-correlation-btn', 'disabled', allow_duplicate=True),
         Output('start-time-select', 'disabled'),
         Output('end-time-select', 'disabled'),
         Output('utc-select', 'disabled'),
         Output('utc-select', 'value'),
         Output('utc-select', 'options'),],
        [Input('correlation-params-select', 'value'),
         Input('date-range-select', 'start_date'),
         Input('date-range-select', 'end_date')],
        prevent_initial_call=True
    )
    def validate_inputs(selected_params,  start_date, end_date):
        """Валидация выбранных параметров и дат"""

        if selected_params is None or len(selected_params) < 2:
            error_message = html.Span(
                "⚠️ Выберите минимум 2 параметра для анализа корреляции",
                style={'fontWeight': 'bold'}
            )
            return error_message, True, True, True, True, None, []

        if not start_date or not end_date:
            error_message = html.Span(
                "⚠️ Выберите интервал дат",
                style={'fontWeight': 'bold'}
            )
            return error_message, True, True, True, True, None, []

        try:
            start_dt = datetime.strptime(start_date, '%Y-%m-%d')
            end_dt = datetime.strptime(end_date, '%Y-%m-%d')

            if start_dt > end_dt:
                error_message = html.Span(
                    "⚠️ Начальная дата не может быть позже конечной",
                    style={'fontWeight': 'bold'}
                )
                return error_message, True, True, True, True, None, []

            if (end_dt - start_dt).days < 1:
                error_message = html.Span(
                    "⚠️ Интервал должен быть не менее 1 дня",
                    style={'fontWeight': 'bold'}
                )
                return error_message, True, True, True, True, None, []

        except ValueError:
            error_message = html.Span(
                "⚠️ Неверный формат даты",
                style={'fontWeight': 'bold'}
            )
            return error_message, True, True, True, True, None, []

        success_message = html.Span(
            f"✅ Выбрано {len(selected_params)} параметров, период: {start_date} - {end_date}",
            style={'color': 'green', 'fontWeight': 'bold'}
        )
        return success_message, False, False, False, False, utc_options[12]['value'], utc_options

    @app.callback(
        Output('date-range-info', 'children'),
        [Input('date-range-select', 'start_date'),
         Input('date-range-select', 'end_date')]
    )
    def update_date_range_info(start_date, end_date):
        """Обновление информации о выбранном интервале дат"""
        if start_date and end_date:
            try:
                start_dt = datetime.strptime(start_date, '%Y-%m-%d')
                end_dt = datetime.strptime(end_date, '%Y-%m-%d')
                days_count = (end_dt - start_dt).days + 1

                return dbc.Alert(
                    f"Выбран период: {start_date} - {end_date} ({days_count} дней)",
                    color="info",
                    className="mb-3"
                )
            except ValueError:
                return no_update
        return no_update

    @app.callback(
        [Output('progress-container', 'style', allow_duplicate=True),
         Output('progress-status', 'children'),
         Output('correlation-progress', 'value'),
         Output('progress-update', 'disabled')],
        [Input('progress-update', 'n_intervals'),
         Input('calculate-correlation-btn', 'n_clicks')],
        prevent_initial_call=True
    )
    def update_progress(n_intervals, n_clicks):
        global global_error
        if progress_values_queue.empty() or progress_statuses_queue.empty() or not n_clicks:
            return no_update, no_update, no_update, True

        progress_value = progress_values_queue.get()
        progress_status = progress_statuses_queue.get()

        if progress_value == 100 or global_error:

            return {'display': 'none'}, '', '', True

        return {'display': 'block'}, progress_status, progress_value, False


    @app.callback(
        [Output('correlation-results', 'children'),
         Output('correlation-matrix', 'children'),
         Output('correlation-plot', 'children'),
         Output('progress-container', 'style', allow_duplicate=True)],
        Input('calculate-correlation-btn', 'n_clicks'),
        [State('correlation-object-select', 'value'),
         State('correlation-params-select', 'value'),
         State('date-range-select', 'start_date'),
         State('date-range-select', 'end_date'),
         State('correlation-method', 'value'),
         State('auth-session-store', 'data'),
         State('start-time-select', 'value'),
         State('end-time-select', 'value'),
         State('utc-select', 'value')],
        prevent_initial_call=True
    )
    def calculate_correlation(n_clicks, object_id, selected_params,
                              start_date, end_date, method, auth_data, start_time,
                              end_time, utc_input):
        """Основная функция расчета корреляции с прогресс-баром"""
        global global_error, global_results, global_matrix, global_plot, progress_values_queue, progress_statuses_queue


        if n_clicks is None or not all([
            object_id,
            selected_params,
            start_date,
            end_date,
            method,
            auth_data
        ]):
            return no_update, no_update, no_update, {'display': 'none'}



        if len(selected_params) < 2:
            error = dbc.Alert("Ошибка: необходимо выбрать минимум 2 параметра", color="danger")
            return error, no_update, no_update, {'display': 'none'}

        logging.info("Начало расчета корреляции")

        progress_values_queue = Queue()
        progress_statuses_queue = Queue()
        progress_values_queue.put(0)
        progress_statuses_queue.put("Начало загрузки...")
        global_results = None
        global_matrix = None
        global_plot = None
        global_error = None

        calc_correlation(
            object_id,
            selected_params,
            start_date,
            end_date,
            method,
            auth_data,
            start_time,
            end_time,
            utc_input
        )
        if global_error is None:
            return global_results, global_matrix, global_plot, {'display': 'none'}
        return global_error, no_update, no_update, {'display': 'none'}


    def calc_correlation(
            object_id,
            selected_params,
            start_date,
            end_date,
            method,
            auth_data,
            start_time,
            end_time,
            utc_input
    ):
        global global_error, global_results, global_matrix, global_plot, progress_values_queue, progress_statuses_queue

        try:
            progress_values_queue.put(1)
            progress_statuses_queue.put("Получение данных...")
            parameters_data = ParameterDataAPIClient(f"{Config.BASE_URL}{Config.DATA_URL.format(
                object_id=object_id,
                params=','.join(selected_params),
                dt_start=start_date,
                dt_finish=end_date,
                t_start=start_time,
                t_finish=end_time,
                utc=utc_input
            )}")
            parameters_data.set_session_id(auth_data['session_id'])


            result = parameters_data.get_object_historical_data()
            progress_values_queue.put(20)
            progress_statuses_queue.put("Обработка данных...")

            if not result['success']:
                logging.critical("Ошибка при запросе данных параметров")
                error_msg = result.get('message', 'Неизвестная ошибка API')
                global_error = dbc.Alert(f"Ошибка API: {error_msg}", color="danger")
                return

            logging.info(f"Количество параметров в хранилище: {len(parameter_service.parameters_data)}")
            selected_params_names = [parameter_service.get_parameter_by_id(par) for par in selected_params]
            logging.info(f"Получены названия параметров: {[name for name in selected_params_names]}")

            # Подготавливаем данные
            aligned_df = prepare_historical_data(result)
            progress_values_queue.put(40)
            progress_statuses_queue.put("Вычисление матрицы корреляции...")

            if not isinstance(aligned_df, pd.DataFrame):
                logging.error("Данные после подготовки не pd.df")
                global_error = dbc.Alert("Данные за указанный период отсутствуют", color="warning")
                return

            if len(aligned_df['timestamp']) < 2:
                logging.error("Недостаточно данных после подготовки")
                global_error = dbc.Alert("Недостаточно общих данных точек после выравнивания", color="warning")
                return

            logging.info("Вычисление корреляционной матрицы")

            # Рассчитываем матрицу корреляции
            corr_matrix = calculate_correlation_matrix(aligned_df[selected_params_names], method)

            logging.info("Построение отчета")

            # Генерируем отчет
            date_range_str = f"{start_date} - {end_date}"
            report = generate_correlation_report(corr_matrix, method, len(aligned_df),
                                                 date_range_str, selected_params_names)

            logging.info("Отображение корреляционной матрицы")
            heatmap_fig = create_correlation_heatmap(corr_matrix)


            # Формируем результаты
            logging.info("Вывод результатов")

            global_results = create_results_display(report, object_id, selected_params_names, aligned_df)
            global_matrix = create_matrix_display(heatmap_fig)

            progress_values_queue.put(100)
            progress_statuses_queue.put("Успех")
            return

        except Exception as e:
            logging.error(f"Ошибка вычисления корреляции: {str(e)}")
            global_error = dbc.Alert(f"Ошибка вычисления корреляции: {str(e)}", color="danger")
            return
