import logging
from datetime import datetime

from dash import Output, Input, State, no_update, html, ALL, callback_context, dcc
import dash_bootstrap_components as dbc

from components.correlation_layouts.best_corr_layout import create_coefs_card
from utils.correlation_utils.best_corr_util import calc_best_corr
from utils.correlation_utils.correlation_util import calc_correlation


def register_best_corr_callbacks(app):
    @app.callback(
        [Output('best-corr-object-select', 'disabled'),
        Output('best-corr-object-select', 'options')],
        Input('url', 'pathname'),
        [State('auth-session-store', 'data'),
         State('global-objects-store', 'data')]
    )
    def load_objects_on_page(pathname, auth_data, objects_data):
        if pathname == '/sap/correlation/v1' and auth_data and auth_data.get('session_id'):
            ships = objects_data['ships']
            logging.info(f"Число судов: {len(ships)}")
            if ships:
                options = [
                    {'label': f"{ships.get(ship)['name']} (ID: {ship})", 'value': ship}
                    for ship in ships
                ]
                return False, options

            return True, []

        else:
            logging.critical(f'Неудачный запрос на объекты. {pathname}, {auth_data.get("session_id")}')

        return no_update, no_update

    @app.callback(
        Output('best-corr-date-range', 'disabled'),
        Input('best-corr-object-select', 'value')
    )
    def validate_object_select(selected_object):
        if selected_object:
            return False
        return True

    @app.callback(
        Output('calc-best-corr-btn', 'disabled'),
        [Input('best-corr-date-range', 'start_date'),
         Input('best-corr-date-range', 'end_date')]
    )
    def validate_interval(start_date, end_date):
        if start_date and end_date:
            return False
        return True

    @app.callback(
        [Output('best-corr-results', 'children'),
         Output('params-dict-store', 'data'),
         Output('all-coefs-store', 'data')],
        Input('calc-best-corr-btn', 'n_clicks'),
        [State('best-corr-object-select', 'value'),
         State('best-corr-date-range', 'start_date'),
         State('best-corr-date-range', 'end_date'),
         State('auth-session-store', 'data')],
        background=True,
        running=[
            (
                Output('all-cors-progress', 'style'),
                {'visibility': 'visible'},
                {'visibility': 'hidden'}
            )
        ],
        progress=Output('all-cors-progress', 'value'),
        progress_default=0
    )
    def calc_best_corr_handler(set_progress, n_clicks, object_id, start_date, end_date, auth_data):
        if not all([
            n_clicks,
            object_id,
            start_date,
            end_date,
            auth_data.get('session_id')
        ]):
            return no_update, no_update, no_update
        dt_start = datetime.strptime(start_date, "%Y-%m-%d")
        dt_finish = datetime.strptime(end_date, "%Y-%m-%d")

        params_dict, all_coefs =  calc_best_corr(object_id, dt_start, dt_finish, auth_data, set_progress=set_progress)

        return create_coefs_card(len(all_coefs)), params_dict, all_coefs

    @app.callback(
        Output("coefs-page-content", "children"),
        Input("corr-pagination", "active_page"),
        [State('all-coefs-store', 'data'),
        State('params-dict-store', 'data'),
         State('all-picked', 'data'),
         State('sorting', 'data'),
         State('threshold-value', 'data'),]
    )
    def update_page_content(active_page, all_coefs, params_dict, all_picked, sorting, threshold):
        if active_page is None:
            active_page = 1

        if all_picked is None:
            all_picked = False

        if threshold is None:
            threshold = 0.5

        btn_text = "Сортировать по возрастанию коэффицента"
        if sorting:
            btn_text = f"Сортировать по {sorting} коэффицента"

        rows_per_page = 10
        start_idx = (active_page - 1) * rows_per_page
        end_idx = start_idx + rows_per_page

        current_coefs = all_coefs[start_idx:end_idx]
        coefs_switches = []
        for coef in current_coefs:
            params = coef['pair'].split(':')
            par1 = params_dict[params[0]]
            par2 = params_dict[params[1]]
            coefs_switches.append(
                html.Div([
                    dbc.Switch(
                        id={'type': 'coef', 'index': coef['pair']},
                        value=coef['used'],
                        label=f"{par1} - {par2} : {coef['cor']}",
                        className="mt-2"
                    )
                ])
            )

        return dbc.CardBody([
            html.Div([
                dbc.Row([
                    dbc.Col([
                        dbc.Form(coefs_switches)
                    ], md=6),
                    dbc.Col([
                        dbc.Switch(
                            id="pick-all-coefs",
                            value=all_picked,
                            label=f"Выбрать все",
                            className="mt-2"
                        ),
                        dcc.Slider(
                            id="coef-threshold",
                            min=0,
                            max=1,
                            step=0.01,
                            value=threshold,
                            marks={
                                0: '0',
                                0.1: '0.1',
                                0.2: '0.2',
                                0.3: '0.3',
                                0.4: '0.4',
                                0.5: '0.5',
                                0.6: '0.6',
                                0.7: '0.7',
                                0.8: '0.8',
                                0.9: '0.9',
                                1: '1'
                            },
                            disabled=False,
                            tooltip={"placement": "bottom", "always_visible": True},
                            included=False,
                        ),
                        dbc.Button(
                            "Применить порог",
                            id="apply-threshold-btn",
                            color="primary",
                            className="w-100",
                            disabled=False
                        ),
                        dbc.Button(
                            btn_text,
                            id="sort-coefs-btn",
                            color="primary",
                            className="w-100",
                            disabled=False
                        )
                    ], md=6)
                ])
            ])
        ])

    @app.callback(
        [Output("corr-pagination", "active_page"),
        Output('all-coefs-store', 'data', allow_duplicate=True),
        Output('sort-coefs-btn', 'children'),
         Output('sorting', 'data')],
        Input('sort-coefs-btn', 'n_clicks'),
        [State('all-coefs-store', 'data'),
         State('corr-pagination', 'active_page'),
         State('sorting', 'data')],
        prevent_initial_call=True
    )
    def sort_coefs(btn_clicks, all_coefs, active_page, sorting):
        if btn_clicks:
            if sorting == 'убыванию':
                btn_text = "Сортировать по убыванию коэффицента"
                all_coefs.sort(key=lambda x: abs(x['cor']), reverse=True)
                sorting = 'возрастанию'

            else:
                btn_text = "Сортировать по возрастанию коэффицента"
                all_coefs.sort(key=lambda x: abs(x['cor']))
                sorting = 'убыванию'
            return active_page, all_coefs, btn_text, sorting
        return no_update, no_update, no_update, no_update

    @app.callback(
        [Output("corr-pagination", "active_page", allow_duplicate=True),
         Output('all-coefs-store', 'data', allow_duplicate=True)],
        Input('best-corr-search', 'value'),
        [State('all-coefs-store', 'data'),
         State('params-dict-store', 'data')],
        prevent_initial_call=True
    )
    def find_coefs(search_pattern, all_coefs, params_dict):
        if search_pattern and search_pattern.strip() != '':
            search_lower = search_pattern.lower().strip()

            def sort_priority(coef):
                params = coef['pair'].split(':')
                par1_key, par2_key = params[0], params[1]
                par1_name = params_dict.get(par1_key, par1_key).lower()
                par2_name = params_dict.get(par2_key, par2_key).lower()

                exact_match = (search_lower == par1_name or
                               search_lower == par2_name)

                partial_match = (search_lower in par1_name or
                                 search_lower in par2_name)

                if exact_match:
                    return (2, abs(coef['cor']))
                elif partial_match:
                    return (1, abs(coef['cor']))
                else:
                    return (0, abs(coef['cor']))


            sorted_coefs = sorted(all_coefs, key=sort_priority, reverse=True)

            return 1, sorted_coefs

        elif search_pattern == '':
            original_sorted = sorted(all_coefs, key=lambda x: abs(x['cor']), reverse=True)
            return 1, original_sorted

        return no_update, no_update


    @app.callback(
        Output('all-coefs-store', 'data', allow_duplicate=True),
        Input({'type': 'coef', 'index': ALL}, 'value'),
        State('all-coefs-store', 'data'),
        prevent_initial_call=True
    )
    def update_picked_coef(coef_values, coefs_data):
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

        for coef in coefs_data:
            if coef['pair'] == triggered_index:
                coef['used'] = new_value
                break

        return coefs_data

    @app.callback(
        [Output('all-coefs-store', 'data', allow_duplicate=True),
         Output('all-picked', 'data', allow_duplicate=True)],
        Input('pick-all-coefs', 'value'),
        [State('all-coefs-store', 'data'),
         State('all-picked', 'data')],
        prevent_initial_call=True
    )
    def update_coefs_data(value, coefs_data, all_picked):
        if value == all_picked:
            return no_update, no_update

        # Обновляем данные
        for coef in coefs_data:
            coef['used'] = value

        return coefs_data, value

    # Отдельный колбэк для обновления UI свитчей
    @app.callback(
        Output({'type': 'coef', 'index': ALL}, 'value'),
        Input('all-picked', 'data'),
        State('all-coefs-store', 'data'),
        prevent_initial_call=True
    )
    def update_coefs_switches(all_picked, coefs_data):
        if all_picked is None:
            return no_update

        # Обновляем только видимые свитчи
        return [all_picked] * min(10, len(coefs_data))

    @app.callback(
        [Output('all-coefs-store', 'data', allow_duplicate=True),
        Output('corr-pagination', 'active_page', allow_duplicate=True),
         Output('all-picked', 'data', allow_duplicate=True),
         Output('threshold-value', 'data')],
        Input('apply-threshold-btn', 'n_clicks'),
        [State('coef-threshold', 'value'),
         State('all-coefs-store', 'data'),
         State('corr-pagination', 'active_page')],
        prevent_initial_call=True
    )
    def apply_threshold(n_clicks, threshold, coefs_data, current_page):
        if not n_clicks:
            return no_update, no_update, no_update, no_update

        for coef in coefs_data:
            if abs(coef['cor']) > threshold:
                coef['used'] = True
            else:
                coef['used'] = False

        return coefs_data, current_page, False, threshold


    @app.callback(
        [Output('calc-base-corr-btn', 'disabled'),
        Output('calc-base-corr-btn', 'children')],
        Input('all-coefs-store', 'data'),
    )
    def validate(coefs_data):
        if coefs_data:
            used_pars = []
            for coef in coefs_data:
                if coef['used']:
                    pars = coef['pair'].split(':')
                    if pars[0] not in used_pars:
                        used_pars.append(pars[0])
                    if pars[1] not in used_pars:
                        used_pars.append(pars[1])
            if len(used_pars) > 0:
                return False, f"Расчитать корреляцию ({len(used_pars)} параметров)"
        return True, "Выберите как минимум 1 пару"


    @app.callback(
        Output('best-corr-calculation-results', 'children'),
        Input('calc-base-corr-btn', 'n_clicks'),
        [State('best-corr-object-select', 'value'),
         State('all-coefs-store', 'data'),
         State('params-dict-store', 'data'),
         State('best-corr-date-range', 'start_date'),
         State('best-corr-date-range', 'end_date'),
         State('auth-session-store', 'data')]
    )
    def calculate_best_corr(n_clicks, object_id, coefs_data, params_dict, start_date, end_date, auth_data):
        if n_clicks:
            choosed_params_dict = {}
            for coef in coefs_data:
                if coef['used']:
                    pars = coef['pair'].split(':')
                    if pars[0] not in choosed_params_dict:
                        choosed_params_dict[pars[0]] = params_dict[pars[0]]
                    if pars[1] not in choosed_params_dict:
                        choosed_params_dict[pars[1]] = params_dict[pars[1]]
            return calc_correlation(
                object_id,
                choosed_params_dict,
                start_date,
                end_date,
                auth_data,
                start_time="00:00:00",
                end_time="00:00:00",
                utc_input=10800,
            )
        return None





