import csv
import io
import json
import logging
from datetime import datetime
from typing import List

from dash import no_update, Output, State, Input, html, ALL, callback_context, dcc
import dash_bootstrap_components as dbc
import pandas as pd

from components.regression_layouts.state_layout import create_state_modeset_card, create_state_range_picker
from config import Config
from services.api_client import api_client
from utils.regression_utils.state_regression_util import calc_state_regression, get_duration_string
from utils.base_util import decompress_data_binary


def register_state_regression_callbacks(app):
    @app.callback(
        [Output('state-regression-object-select', 'options'),
         Output('state-regression-object-select', 'value')],
        Input('url', 'pathname'),
        [State('auth-session-store', 'data'),
         State('global-objects-store', 'data')]
    )
    def load_objects_on_state_regression_page(pathname, auth_data, objects_data):
        if pathname == '/sap/regression/v3' and auth_data and auth_data.get('session_id'):
            ships = objects_data['ships']
            logging.info(f"Число судов: {len(ships)}")
            if ships:
                options = [
                    {'label': f"{ships.get(ship)['name']} (ID: {ship})", 'value': ship}
                    for ship in ships
                ]
                return options, None

            return [], None

        else:
            logging.critical(f'Неудачный запрос на объекты. {pathname}, {auth_data.get("session_id")}')

        return no_update, no_update

    @app.callback(
        [Output('state-regression-params-select', 'options'),
         Output('state-regression-params-select', 'disabled'),
         Output('parameters-store', 'data', allow_duplicate=True)],
        Input('state-regression-object-select', 'value'),
        State('auth-session-store', 'data'),
        prevent_initial_call=True
    )
    def load_parameters_on_state_regression_page(object_id, auth_data):
        if not object_id or not auth_data or not auth_data.get('session_id'):
            return [], True, {}

        try:
            logging.info(f"Запрос на параметры для {object_id}")

            api_client.set_session_id(auth_data['session_id'])
            result = api_client.get(f"{Config.PARAMS_URL.format(object_id=object_id)}")

            if result['success']:
                parameters = result['data']['result'].get('data', {})
                logging.info(f"Успешный ответ. Число параметров: {len(parameters)}")

                param_options = [
                    {'label': f"[ {param['number']} ] {param['name']}", 'value': param['id']}
                    for param in parameters
                ]

                param_store = {param['id']: param['name'] for param in parameters}

                return param_options, False, param_store

            else:
                raise Exception(f"Ошибка загрузки параметров: {result.get('message', 'Неизвестная ошибка')}")


        except Exception as e:
            raise Exception(f"Ошибка во время загрузки параметров: {e}")

    @app.callback(
        [Output('state-regression-params-error-message', 'children'),
         Output('state-regression-date-select', 'disabled')],
        Input('state-regression-params-select', 'value')
    )
    def validate_params(selected_params):
        if not selected_params or len(selected_params) != 2:
            error_message = html.Span(
                "⚠️ Выберите ровно 2 параметра",
                style={'fontWeight': 'bold'}
            )
            return error_message, True

        success_message = html.Span(
            f"✅ Выбрано 2 параметра",
            style={'color': 'green', 'fontWeight': 'bold'}
        )
        return success_message, False

    @app.callback(
        Output('state-regression-modeset', 'children'),
        Input('state-regression-date-select', 'start_date'),
        Input('state-regression-date-select', 'end_date')
    )
    def validate_date_range(start_date, end_date):
        if not start_date or not end_date:
            return None
        return create_state_modeset_card()

    @app.callback(
        [Output('state-select', 'options'),
         Output('state-select', 'disabled'),
         Output('strict-switch', 'disabled'),
         Output('states-store', 'data')],
        Input('states-switch', 'value'),
        [State('state-regression-object-select', 'value'),
        State('auth-session-store', 'data')]
    )
    def load_states(states_switch, object_id, auth_data):
        if not states_switch:
            return [], True, True, []

        logging.info(f"Запрос на параметры для {object_id}")

        api_client.set_session_id(auth_data['session_id'])
        result = api_client.get(f"{Config.STATES_URL.format(object_id=object_id)}")
        if not result['success']:
            raise Exception(f"Ошибка получения состояний объекта: {result['status_code']}")

        states_list = result.get('data').get('result').get('data')

        states_options = [
            {'label': f"[ {state['number']} ] {state['name']}", 'value': state['id']}
            for state in states_list
        ]

        states_store = {state['id'] : state['name'] for state in states_list}


        return states_options, False, False, states_store


    @app.callback(
        [Output("state-regression-ranges-picker", 'children'),
         Output('facts-store', 'data', allow_duplicate=True),
         Output('state-choice', 'data'),
         Output('all-facts-picked', 'data', allow_duplicate=True)],
        Input('state-select', 'value'),
        [State('state-regression-object-select', 'value'),
         State('state-regression-date-select', 'start_date'),
         State('state-regression-date-select', 'end_date'),
         State('auth-session-store', 'data'),
         State('states-store', 'data')],
        prevent_initial_call=True
    )
    def load_state_facts(state_id, object_id, dt_start, dt_finish, auth_data, states_store):
        if not all([state_id, object_id, dt_start, dt_finish, auth_data, states_store]):
            return None, 0, None, False

        api_client.set_session_id(auth_data['session_id'])
        result = api_client.get(Config.STATES_DATA_URL.format(
            object_id=object_id,
            dt_start=dt_start,
            t_start="00:00:00",
            dt_finish=dt_finish,
            t_finish="00:00:00",
            states=state_id,
            utc=10800
        ))

        if not result['success']:
            raise Exception(f"Ошибка получения фактов состояния {state_id}: {result['status_code']}")

        state_facts = result['data']['result'][state_id]
        facts_data = []

        local_id = 0

        for fact in state_facts:

            start = datetime.fromtimestamp(fact['start']/1000).strftime("%d.%m.%Y %H:%M:%S")
            finish = datetime.fromtimestamp(fact['finish'] / 1000).strftime("%d.%m.%Y %H:%M:%S")
            duration = (fact['finish'] - fact['start']) /1000
            facts_data.append({
                'id' : local_id,
                'start' : start,
                'finish' : finish,
                'used' : False,
                'duration' : duration
            })

            local_id+=1

        choosed_state = states_store.get(state_id)

        return create_state_range_picker(len(facts_data)), facts_data, choosed_state, False

    @app.callback(
        [Output({'type': 'fact', 'index': ALL}, 'value'),
        Output('facts-store', 'data', allow_duplicate=True),
         Output('all-facts-picked', 'data')],
        Input('pick-all-facts', 'value'),
        [State({'type': 'fact', 'index': ALL}, 'value'),
        State('facts-store', 'data'),
         State('all-facts-picked', 'data')],
        prevent_initial_call=True
    )
    def pick_all_facts(is_picked, fact_values, facts_data, all_picked):
        if not fact_values:
            return [], facts_data, all_picked

        if all_picked == is_picked:
            return fact_values, facts_data, all_picked

        for fact in facts_data:
            fact['used'] = is_picked

        return [is_picked] * len(fact_values), facts_data, is_picked

    @app.callback(
        Output('facts-store', 'data', allow_duplicate=True),
        Input({'type': 'fact', 'index': ALL}, 'value'),
         State('facts-store', 'data'),
        prevent_initial_call=True
    )
    def update_picked_fact(fact_values, facts_data):
        ctx = callback_context
        if not ctx.triggered:
            return no_update

        if len(ctx.triggered) > 1:
            return no_update

        triggered_prop = ctx.triggered[0]['prop_id']

        if triggered_prop == '.':
            return no_update

        triggered_id_str = triggered_prop.split('.')[0]
        try:
            triggered_id = eval(triggered_id_str)
            triggered_index = triggered_id['index']
            new_value = ctx.triggered[0]['value']
        except:
            return no_update


        for fact in facts_data:
            if fact['id'] == triggered_index:
                fact['used'] = new_value
                break

        return facts_data


    @app.callback(
        [Output("current-page-content", "children"),
         Output('sort-facts-btn', 'children'),],
        [Input("facts-pagination", "active_page"),
         Input('sort-facts-btn', 'n_clicks')],
        [State('facts-store', 'data'),
         State('all-facts-picked', 'data')]
    )
    def update_page_content(active_page, btn_clicks, all_facts_data, all_picked):
        if active_page is None:
            active_page = 1

        btn_text = "Сортировать по убыванию длительности"
        if btn_clicks:
            if btn_clicks % 3 == 0:
                all_facts_data.sort(key=lambda x: x['start'])

            elif btn_clicks % 3 == 1:
                btn_text = "Сортировать по возрастанию длительности"
                all_facts_data.sort(key=lambda x: x['duration'], reverse=True)

            else:
                btn_text = "Сортировать по ts"
                all_facts_data.sort(key=lambda x: x['duration'])

        facts_per_page = 5
        start_idx = (active_page - 1) * facts_per_page
        end_idx = start_idx + facts_per_page

        current_facts_data = all_facts_data[start_idx:end_idx]
        facts_switches = [
            html.Div([
                dbc.Switch(
                    id={'type': 'fact', 'index': fact['id']},
                    value=fact['used'],
                    label=f"{fact['start']} - {fact['finish']} ({get_duration_string(fact['duration'])})",
                    className="mt-2"
                )
            ])
        for fact in current_facts_data]

        return dbc.CardBody([
            html.Div([
                dbc.Switch(
                    id="pick-all-facts",
                    value=all_picked,
                    label=f"Выбрать все",
                    className="mt-2"
                )
            ]),
            dbc.Form(facts_switches)
        ]), btn_text


    @app.callback(
        Output('using-state', 'data'),
        Input('states-switch', 'value'),
    )
    def save_states_usage(using_state):
        return using_state

    @app.callback(
        Output('strict-bounds', 'data'),
        Input('strict-switch', 'value'),
    )
    def save_strict_bounds_usage(using_strict_bounds):
        return using_strict_bounds


    @app.callback(
        Output('build-state-regression-btn', 'disabled'),
        [Input('facts-store', 'data'),
        Input('using-state', 'data')]
    )
    def validate(facts_data, using_states):
        if not using_states:
            return False
        else:
            any_fact = False
            if not facts_data is None and facts_data != 0:
                for fact in facts_data:
                    if fact['used']:
                        any_fact = True
                        break

        if any_fact:
            return False

        return True

    @app.callback(
        [Output('state-regression-results', 'children'),
        Output('regression-results-store', 'data'),
         Output('parameter-data-store', 'data')],
        Input('build-state-regression-btn', 'n_clicks'),
        [State('facts-store', 'data'),
         State('using-state', 'data'),
         State('strict-bounds', 'data'),
         State('state-regression-object-select', 'value'),
         State('state-regression-params-select', 'value'),
         State('state-regression-date-select', 'start_date'),
         State('state-regression-date-select', 'end_date'),
         State('parameters-store', 'data'),
         State('auth-session-store', 'data'),
         State('state-choice', 'data')]
    )
    def calc_state_regression_results(
            n_clicks,
            facts_data,
            using_states,
            strict_bounds,
            object_id,
            selected_params,
            start_date,
            end_date,
            parameter_store,
            auth_data,
            state_info = None
    ):
        if n_clicks is None or not all([
            object_id,
            selected_params,
            start_date,
            end_date,
            parameter_store,
            auth_data
        ]):
            return no_update


        params_dict = {par: parameter_store.get(par) for par in selected_params}
        dt_start = datetime.strptime(start_date, "%Y-%m-%d")
        dt_finish = datetime.strptime(end_date, "%Y-%m-%d")
        used_facts = None
        if using_states:
            used_facts = [{
                'start': datetime.strptime(fact['start'], "%d.%m.%Y %H:%M:%S"),
                'finish': datetime.strptime(fact['finish'], "%d.%m.%Y %H:%M:%S"),
            } for fact in facts_data if fact['used']]
        return calc_state_regression(
            used_facts,
            using_states,
            strict_bounds,
            object_id,
            params_dict,
            dt_start,
            dt_finish,
            auth_data,
            state_info
        )

    @app.callback(
        [Output("download-regression-csv", "data"),
         Output("save-result-message", "children")],
        Input("save-state-regression-btn", "n_clicks"),
        [State('regression-results-store', 'data'),
         State('state-regression-object-select', 'value'),
         State('parameter-data-store', 'data')],
        prevent_initial_call=True
    )
    def save_results_to_csv(n_clicks, regression_results_json, object_id, parameter_data_binary):
        if n_clicks is None or not regression_results_json:
            logging.info('кнопка инициализирована')
            return no_update, html.Div()

        try:
            regression_results = None
            parameter_data = None
            if len(regression_results_json) > 0:
                regression_results = json.loads(regression_results_json)
            if parameter_data_binary:
                parameter_data = decompress_data_binary(parameter_data_binary)
            # Создаем CSV строку с parameter_data
            csv_string = convert_regression_results_to_csv(regression_results, object_id, parameter_data)

            # Создаем имя файла
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"regression_results_{object_id}_{timestamp}.csv"

            # Сообщение об успехе
            success_message = html.Div(
                "✅ Результаты успешно сохранены",
                style={'color': 'green', 'fontWeight': 'bold'}
            )

            return dict(content=csv_string, filename=filename), success_message

        except Exception as e:
            logging.error(f"Ошибка при сохранении CSV: {e}")
            error_message = html.Div(
                "❌ Ошибка при сохранении результатов",
                style={'color': 'red', 'fontWeight': 'bold'}
            )
            return no_update, error_message


def convert_regression_results_to_csv(regression_results, object_id, parameter_data):
    """Создает структурированный CSV с обработкой None значений"""

    output = io.StringIO()
    writer = csv.writer(output)

    x_name = 'параметр x'
    y_name = 'параметр y'

    if regression_results:
        x_name = regression_results.get('x_parameter', '')
        y_name = regression_results.get('y_parameter', '')

        # Мета-информация
        writer.writerow(["Мета-информация"])
        writer.writerow(["Параметр", "Значение"])
        writer.writerow(["Объект ID", object_id])
        writer.writerow(["Параметры анализа",
                         f"{x_name} -> {y_name}"])
        writer.writerow(["Состояние", regression_results.get('state_name', 'без состояний')])
        writer.writerow(["Дата экспорта", datetime.now().strftime('%Y-%m-%d %H:%M:%S')])
        writer.writerow(["Всего групп", regression_results.get('total_groups', 0)])
        writer.writerow([])

        # Основная таблица с ключевыми метриками
        writer.writerow(["Основные результаты по группам"])
        headers = ["Группа", "Состояние", "Период", "Точек", "Модель", "R²", "Ср.X ± откл.", "Ср.Y ± откл."]
        writer.writerow(headers)

        groups = regression_results.get('groups', [])
        for group in groups:
            # Безопасное форматирование периода
            start = group.get('timestamp_start', '')
            end = group.get('timestamp_end', '')
            period = f"{start[:16]} до {end[:16]}" if start and end else "не указан"

            # Безопасное форматирование статистики
            x_mean = group.get('x_mean', 0) or 0
            x_std = group.get('x_std', 0) or 0
            y_mean = group.get('y_mean', 0) or 0
            y_std = group.get('y_std', 0) or 0

            x_stats = f"{x_mean:.1f} ± {x_std:.1f}" if x_mean is not None else "нет данных"
            y_stats = f"{y_mean:.1f} ± {y_std:.1f}" if y_mean is not None else "нет данных"

            # Безопасное форматирование R²
            r_squared = group.get('r_squared')
            r_squared_str = f"{r_squared:.4f}" if r_squared is not None else "нет данных"

            row = [
                group.get('group_id', ''),
                group.get('state_type', ''),
                period,
                group.get('data_points_count', ''),
                group.get('regression_model', 'не определена') or 'не определена',
                r_squared_str,
                x_stats,
                y_stats
            ]
            writer.writerow(row)

        writer.writerow([])

        # Таблица с прогнозами (только для групп с регрессией)
        writer.writerow(["Прогнозные значения"])
        writer.writerow(["Группа", "Мин. X", "Макс. X", "Мин. Y прогноз", "Макс. Y прогноз"])

        for group in groups:
            # Проверяем, есть ли данные регрессии
            if group.get('regression_model') and group.get('x_range_min') is not None:
                row = [
                    group.get('group_id', ''),
                    f"{group.get('x_range_min', 0):.2f}",
                    f"{group.get('x_range_max', 0):.2f}",
                    f"{group.get('y_pred_min', 0):.1f}",
                    f"{group.get('y_pred_max', 0):.1f}"
                ]
            else:
                row = [
                    group.get('group_id', ''),
                    "нет данных",
                    "нет данных",
                    "нет данных",
                    "нет данных"
                ]
            writer.writerow(row)

        writer.writerow([])

        # Сводная статистика
        writer.writerow(["Сводная статистика"])
        groups_with_regression = len([g for g in groups if g.get('regression_model') and g.get('r_squared') is not None])
        writer.writerow(["Групп с регрессией", groups_with_regression])
        writer.writerow(["Всего групп", len(groups)])

        valid_r_squared = [g.get('r_squared', 0) for g in groups if g.get('r_squared') is not None]
        if valid_r_squared:
            avg_r_squared = sum(valid_r_squared) / len(valid_r_squared)
            writer.writerow(["Средний R²", f"{avg_r_squared:.4f}"])
        else:
            writer.writerow(["Средний R²", "нет данных"])

        writer.writerow([])

    if not parameter_data.empty:
        writer.writerow(["Исходные данные параметров"])
        writer.writerow(["Временная метка", x_name, y_name])


        for _, row in parameter_data.iterrows():
            csv_row = [
                row.get('timestamp', ''),
                safe_format_number(row.get(regression_results.get('x_parameter', ''))),
                safe_format_number(row.get(regression_results.get('y_parameter', '')))
            ]
            writer.writerow(csv_row)

        writer.writerow([])
        writer.writerow([f"Всего записей исходных данных: {len(parameter_data['timestamp'])}"])
        writer.writerow([])

    return output.getvalue()


def safe_format_number(value):
    """Безопасно форматирует числа, обрабатывая None и NaN"""
    if value is None or pd.isna(value):
        return ""
    try:
        return f"{float(value):.2f}"
    except (ValueError, TypeError):
        return str(value)
