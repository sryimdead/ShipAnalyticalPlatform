# correlation_callbacks.py

import pandas as pd
from typing import List, Dict, Any, Optional, Tuple
from dash import Input, Output, State, no_update, html, callback_context, dcc, dash_table
import dash_bootstrap_components as dbc
from datetime import datetime, timedelta
from services.api_client import ParamsAPIClient, ParameterDataAPIClient
from config import Config
from services.objects_service import objects_service
from services.parameter_service import parameter_service
from utils.correlation_util import calculate_correlation_matrix, generate_correlation_report, \
    create_correlation_heatmap, create_matrix_display, \
    create_scatter_tabs, create_results_display
from utils.base_util import prepare_historical_data

utc_options = [
    {'label': f'UTC {zone}','value': f'{zone * 3600}'} for zone in range(-12, 14)
]

progress_data = {
    'value': 0,
    'status': '',
    'display': 'none'
}


def register_correlation_callbacks(app):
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
         Output('correlation-params-select', 'value'),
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
            return [], True, None, True, True, "", "", True

        spinner = dbc.Spinner(color="primary", size="sm")
        objects_service.get_object_by_id(object_id)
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
                return param_options, False, None, False, False, "", "", True
            else:
                error_msg = f"Ошибка загрузки параметров: {result.get('message', 'Неизвестная ошибка')}"
                return [], True, None, True, True, error_msg, "", True

        except Exception as e:
            error_msg = f"Ошибка: {str(e)}"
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
        ctx = callback_context
        trigger_id = ctx.triggered[0]['prop_id'].split('.')[0] if ctx.triggered else None

        # Проверяем параметры
        if selected_params is None or len(selected_params) < 2:
            error_message = html.Span(
                "⚠️ Выберите минимум 2 параметра для анализа корреляции",
                style={'fontWeight': 'bold'}
            )
            return error_message, True, True, True, True, None, []

        # Проверяем даты
        if not start_date or not end_date:
            error_message = html.Span(
                "⚠️ Выберите интервал дат",
                style={'fontWeight': 'bold'}
            )
            return error_message, True, True, True, True, None, []

        # Проверяем, что начальная дата раньше конечной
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
        [Output('progress-container', 'style'),
         Output('correlation-progress', 'value'),
         Output('progress-status', 'children')],
        Input('calculate-correlation-btn', 'n_clicks'),
        prevent_initial_call=True
    )
    def start_progress_bar(n_clicks):
        """Запуск прогресс-бара при начале вычислений"""
        if n_clicks:
            # Сбрасываем прогресс
            progress_data['value'] = 0
            progress_data['status'] = "Подготовка..."
            progress_data['display'] = 'block'

            # Показываем контейнер и запускаем интервал
            return {'display': 'block'}, 0, "Подготовка..."
        return {'display': 'none'}, 0, ""

    @app.callback(
        [Output('correlation-progress', 'value', allow_duplicate=True),
         Output('progress-status', 'children', allow_duplicate=True)],
        Input('progress-interval', 'n_intervals'),
        State('calculate-correlation-btn', 'n_clicks'),
        prevent_initial_call=True
    )
    def update_progress_bar(n_clicks):
        """Плавное обновление прогресс-бара"""
        if not progress_data['is_running'] or n_clicks is None:
            return no_update, no_update

        # Плавное увеличение прогресса до 90%
        if progress_data['value'] < 90:
            progress_data['value'] += 1
            # Обновляем статус в зависимости от прогресса
            if progress_data['value'] < 30:
                progress_data['status'] = "Загрузка данных..."
            elif progress_data['value'] < 60:
                progress_data['status'] = "Обработка данных..."
            elif progress_data['value'] < 90:
                progress_data['status'] = "Расчет корреляции..."

        return progress_data['value'], progress_data['status']

    @app.callback(
        [Output('correlation-results', 'children'),
         Output('correlation-matrix', 'children'),
         Output('correlation-plot', 'children'),
         Output('progress-container', 'style', allow_duplicate=True),
         Output('correlation-progress', 'value', allow_duplicate=True),
         Output('progress-status', 'children', allow_duplicate=True)],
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
        prevent_initial_call=True,
        background=True,
        running=[
            (Output("progress-container", "style"), {"display": "block"}, {"display": "none"}),
            (Output("calculate-correlation-btn", "disabled"), True, False),
        ]
    )
    def calculate_correlation(n_clicks, object_id, selected_params,
                              start_date, end_date, method, auth_data, start_time,
                              end_time, utc_input):
        """Основная функция расчета корреляции с прогресс-баром"""
        if n_clicks is None or not all([
            object_id,
            selected_params,
            start_date,
            end_date,
            method,
            auth_data
        ]):
            progress_data['is_running'] = False
            return no_update, no_update, no_update, {'display': 'none'}, 0, ""

        if len(selected_params) < 2:
            progress_data['is_running'] = False
            error = dbc.Alert("Ошибка: необходимо выбрать минимум 2 параметра", color="danger")
            return error, no_update, no_update, {'display': 'none'}, 0, ""

        try:
            # Этап 1: Загрузка данных
            progress_data['status'] = "Загрузка исторических данных..."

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

            if not result['success']:
                progress_data['is_running'] = False
                error_msg = result.get('message', 'Неизвестная ошибка API')
                error = dbc.Alert(f"Ошибка API: {error_msg}", color="danger")
                return error, no_update, no_update, {'display': 'none'}, 0, ""

            # Этап 2: Подготовка данных
            progress_data['status'] = "Подготовка данных..."

            selected_params_names = [parameter_service.get_parameter_by_id(par) for par in selected_params]

            # Подготавливаем данные
            aligned_df = prepare_historical_data(result)

            if not isinstance(aligned_df, pd.DataFrame):
                progress_data['is_running'] = False
                error = dbc.Alert("Данные за указанный период отсутствуют", color="warning")
                return error, no_update, no_update, {'display': 'none'}, 0, ""

            if len(aligned_df) < 2:
                progress_data['is_running'] = False
                error = dbc.Alert("Недостаточно общих данных точек после выравнивания", color="warning")
                return error, no_update, no_update, {'display': 'none'}, 0, ""

            # Этап 3: Расчет корреляции
            progress_data['status'] = "Расчет корреляции..."

            # Рассчитываем матрицу корреляции
            corr_matrix = calculate_correlation_matrix(aligned_df[selected_params_names], method)

            # Этап 4: Генерация отчетов и графиков
            progress_data['status'] = "Генерация отчетов..."

            # Генерируем отчет
            date_range_str = f"{start_date} - {end_date}"
            report = generate_correlation_report(corr_matrix, method, len(aligned_df),
                                                 date_range_str, selected_params_names)

            # Создаем визуализации
            heatmap_fig = create_correlation_heatmap(corr_matrix)
            scatter_tabs = create_scatter_tabs(aligned_df, selected_params_names)

            # Формируем результаты
            results_content = create_results_display(report, object_id, selected_params_names, aligned_df)
            matrix_content = create_matrix_display(heatmap_fig)

            # Используем вкладки для scatter plots
            plot_content = html.Div([
                html.H5("Диаграммы рассеивания", className="mb-3"),
                scatter_tabs
            ])

            # Завершаем прогресс
            progress_data['value'] = 100
            progress_data['status'] = "Завершено!"
            progress_data['is_running'] = False

            return results_content, matrix_content, plot_content, {'display': 'none'}, 100, "Завершено!"

        except Exception as e:
            progress_data['is_running'] = False
            error = dbc.Alert(f"Ошибка вычисления корреляции: {str(e)}", color="danger")
            return error, no_update, no_update, {'display': 'none'}, 0, f"Ошибка: {str(e)}"



    # Добавим callback для скачивания данных
    @app.callback(
        Output("download-correlation", "data"),
        Input("download-correlation-btn", "n_clicks"),
        State('correlation-matrix', 'children'),
        prevent_initial_call=True
    )
    def download_correlation_data(n_clicks, matrix_children):
        """Скачивание матрицы корреляции"""
        if n_clicks:
            # Здесь можно добавить логику для создания файла с данными
            # Пока возвращаем демо-данные
            return dict(content="Матрица корреляции будет здесь", filename="correlation_matrix.txt")

    def reset_parameters_on_object_change(object_id):
        """Сброс выбранных параметров и дат при смене объекта"""
        return "", None, None, None