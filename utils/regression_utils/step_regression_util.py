import logging
from typing import Dict, List
from datetime import datetime, timedelta

import numpy as np
import pandas as pd
import plotly.express as px
from dash import dcc, html, callback, Input, Output, no_update, State, callback_context
import plotly.graph_objects as go
import dash_bootstrap_components as dbc

from config import Config
from utils.base_util import prepare_historical_data, filter_data
from services.api_client import api_client
from utils.regression_utils.find_optimal_model import find_optimal_model


def calc_step_regression(
        object_id: int,
        params_dict,
        dt_start: datetime,
        dt_step: int,
        periods: int,
        utc_offset: int,
        auth_data: Dict
):
    delta = timedelta(seconds=dt_step)
    dframes = []
    time_intervals = []
    all_data_with_periods = []
    global_data_store = []

    current_dt = dt_start
    for i in range(periods):
        dt_finish = current_dt + delta
        date_start = current_dt.strftime("%Y-%m-%d")
        date_finish = dt_finish.strftime("%Y-%m-%d")
        time_start = current_dt.strftime("%H:%M:%S")
        time_finish = dt_finish.strftime("%H:%M:%S")

        api_client.set_session_id(auth_data['session_id'])

        result = api_client.get(Config.PARAM_DATA_URL.format(
            object_id=object_id,
            params=','.join(params_dict.keys()),
            dt_start=date_start,
            dt_finish=date_finish,
            t_start=time_start,
            t_finish=time_finish,
            utc=utc_offset
        ))

        if result['success']:
            params_data = False
            historical_df = prepare_historical_data(result, params_dict)
            if historical_df is None:
                current_dt = dt_finish
                continue

            dframe = filter_data(historical_df)
            logging.info(f'Данные отфильтрованы, количество: {len(dframe['timestamp'])}')

            for key in params_dict.keys():
                if np.any(dframe[f'{params_dict.get(key)}']):
                    params_data = True

            if params_data:
                dframes.append(dframe)
                time_intervals.append(
                    f"{current_dt.strftime('%d-%m-%Y %H:%M:%S')} - {dt_finish.strftime('%d-%m-%Y %H:%M:%S')}")

                period_df = dframe.copy()
                period_df['period'] = i
                period_df['period_label'] = f"Период {i + 1}"
                period_df['time_interval'] = time_intervals[-1]
                all_data_with_periods.append(period_df)

                for idx, row in period_df.iterrows():
                    global_data_store.append({
                        'timestamp': row['timestamp'],
                        'period': i,
                        'param1_value': row.get(list(params_dict.values())[0], None),
                        'param2_value': row.get(list(params_dict.values())[1], None),
                        'global_id': f"period_{i}_point_{idx}",
                        'time_interval': time_intervals[-1]
                    })

        current_dt = dt_finish

    if not len(dframes):
        logging.critical("Пустые данные по всем периодам")
        return dbc.Alert("Данные отсутствуют", color="warning")

    if all_data_with_periods:
        combined_data = pd.concat(all_data_with_periods, ignore_index=True)
    else:
        combined_data = pd.DataFrame()

    return get_step_regression_plot(dframes, time_intervals, params_dict, combined_data, global_data_store)


def get_step_regression_plot(dframes: List[pd.DataFrame], time_intervals: List[str],
                             selected_params: Dict, combined_data: pd.DataFrame, global_data_store: List):
    if not dframes:
        logging.critical("Построение графика с пустыми данными")
        return html.Div([
            dbc.Alert("Нет данных для построения графика", color="warning", className="mt-3")
        ])

    # Создаем первоначальные фигуры
    regression_component = create_regression_component(dframes, time_intervals, selected_params, global_data_store)
    time_series_components = create_time_series_components(combined_data, time_intervals, selected_params, global_data_store)

    # Хранилище для выбранных точек
    selection_store = dcc.Store(
        id='selection-store',
        data={'selected_timestamp': None, 'global_data': global_data_store}
    )

    # Компонент для отображения информации о выбранной точке
    selection_info = html.Div(id='selection-info')

    return html.Div([
        selection_store,
        regression_component,
        html.Hr(className="my-4"),
        html.H4("Зависимость параметров от времени", className="mb-3"),
        dbc.Row([
            dbc.Col(time_series_components[0], width=6),
            dbc.Col(time_series_components[1], width=6),
        ]),
        html.Div(selection_info, className="mt-4")
    ])


def create_regression_component(dframes, time_intervals, params_dict, global_data_store):
    """Создает компонент графика регрессии"""
    fig = create_plotly_figure(dframes, time_intervals, params_dict, global_data_store)

    return html.Div([
        dbc.Alert("График регрессии построен успешно!", color="success", className="mb-3"),
        dcc.Graph(
            id='regression-graph',
            figure=fig,
            config={'displayModeBar': True},
            style={'height': '600px', 'width': '100%'}
        )
    ])


def create_plotly_figure(dframes, time_intervals, params_dict, global_data_store):
    """Создает только фигуру Plotly (без компонентов)"""
    fig = go.Figure()
    selected_params = list(params_dict.values())
    any_regression = []

    colors = px.colors.qualitative.Plotly
    if len(time_intervals) > len(colors):
        colors = px.colors.qualitative.Alphabet

    for i, (df, interval) in enumerate(zip(dframes, time_intervals)):
        if df is None:
            continue

        param_x = selected_params[0]
        param_y = selected_params[1]
        if param_x not in df.columns or param_y not in df.columns:
            continue

        valid_data = df[[param_x, param_y, 'timestamp']].dropna()
        if len(valid_data) < 2:
            continue

        x_vals = valid_data[param_x].values
        y_vals = valid_data[param_y].values
        timestamps = valid_data['timestamp'].values

        try:
            optimal_model = find_optimal_model(x_vals, y_vals)
            if optimal_model is not None:
                any_regression.append(True)
                model_name, model, x_range, y_trend = optimal_model

                fig.add_trace(go.Scatter(
                    x=x_range,
                    y=y_trend,
                    mode='lines',
                    line=dict(color=colors[i % len(colors)], width=3),
                    name=f'{interval}({model_name})',
                    showlegend=True,
                    hovertemplate=(
                        f'<b>Период:</b> {interval}<br>'
                        f'<b>Модель:</b> {model_name}<br>'
                        f'<b>Корреляция:</b> {np.corrcoef(x_vals, y_vals)[0, 1]:.3f}<extra></extra>'
                    )
                ))

            else:
                any_regression.append(False)

            customdata = []
            for j, (x_val, y_val, ts) in enumerate(zip(x_vals, y_vals, timestamps)):
                point_id = f"period_{i}_point_{j}"
                customdata.append([point_id, pd.to_datetime(ts).strftime("%d.%m.%Y %H:%M:%S"), interval, x_val, y_val])

            fig.add_trace(go.Scatter(
                x=x_vals,
                y=y_vals,
                mode='markers',
                marker=dict(
                    color=colors[i % len(colors)],
                    size=8,
                    opacity=0.6,
                    line=dict(width=1, color='white')
                ),
                customdata=customdata,
                name=f"{interval} (данные)",
                showlegend=True,
                hovertemplate=(
                    f'<b>{param_x}:</b> %{{customdata[3]:.3f}}<br>'
                    f'<b>{param_y}:</b> %{{customdata[4]:.3f}}<br>'
                    f'<b>Период:</b> %{{customdata[2]}}<br>'
                    f'<b>Время:</b> %{{customdata[1]}}<extra></extra>'
                )
            ))

        except Exception as e:
            print(f"Ошибка построения регрессии для периода {interval}: {e}")
            continue

    fig.update_layout(
        title=f"Регрессия {selected_params[0]} vs {selected_params[1]} по временным периодам",
        xaxis_title=selected_params[0],
        yaxis_title=selected_params[1],
        width=1000,
        height=600,
        showlegend=True,
        legend=dict(
            title="Временные периоды",
            orientation="v",
            yanchor="top",
            y=1,
            xanchor="left",
            x=1.05
        ),
        margin=dict(r=150, t=80, b=80, l=80),
    )

    return fig


def create_time_series_components(data: pd.DataFrame, time_intervals: List[str],
                                  params_dict: Dict, global_data_store: List):
    """Создает компоненты графиков временных рядов"""
    selected_params = list(params_dict.values())
    combined_data = filter_data(data)

    if combined_data.empty or 'timestamp' not in combined_data.columns:
        empty_fig = go.Figure()
        empty_fig.update_layout(
            title="Нет данных для построения графика",
            xaxis_title="Время",
            yaxis_title="Значение параметра",
            height=400,
            margin=dict(t=50, b=50, l=50, r=50)
        )
        return [
            html.Div([
                html.H5(f"{selected_params[0]} vs Время", className="text-center"),
                dcc.Graph(
                    id='time-series-1',
                    figure=empty_fig,
                    style={'height': '400px'}
                )
            ]),
            html.Div([
                html.H5(f"{selected_params[1]} vs Время", className="text-center"),
                dcc.Graph(
                    id='time-series-2',
                    figure=empty_fig,
                    style={'height': '400px'}
                )
            ])
        ]

    colors = px.colors.qualitative.Plotly
    if len(time_intervals) > len(colors):
        colors = px.colors.qualitative.Alphabet

    components = []
    graph_ids = ['time-series-1', 'time-series-2']

    for idx, param_name in enumerate(selected_params[:2]):
        if param_name not in combined_data.columns:
            continue

        fig = create_time_series_figure(combined_data, time_intervals, param_name, params_dict)

        components.append(html.Div([
            html.H5(f"{param_name} vs Время", className="text-center mb-3"),
            dcc.Graph(
                id=graph_ids[idx],
                figure=fig,
                config={'displayModeBar': True},
                style={'height': '400px'}
            )
        ]))

    while len(components) < 2:
        empty_fig = go.Figure()
        empty_fig.update_layout(
            title="Данные отсутствуют",
            xaxis_title="Время",
            yaxis_title="Значение параметра",
            height=400,
            margin=dict(t=50, b=50, l=50, r=50)
        )
        param_name = selected_params[len(components)] if len(components) < len(selected_params) else "Параметр"
        components.append(html.Div([
            html.H5(f"{param_name} vs Время", className="text-center mb-3"),
            dcc.Graph(
                id=f'time-series-{len(components) + 1}',
                figure=empty_fig,
                style={'height': '400px'}
            )
        ]))

    return components

def create_time_series_figure(combined_data, time_intervals, param_name, params_dict):
    """Создает фигуру временного ряда"""
    selected_params = list(params_dict.values())
    fig = go.Figure()

    colors = px.colors.qualitative.Plotly
    if len(time_intervals) > len(colors):
        colors = px.colors.qualitative.Alphabet

    periods = combined_data['period'].unique()
    for period in sorted(periods):
        period_data = combined_data[combined_data['period'] == period]

        if len(period_data) == 0:
            continue

        period_data = period_data.sort_values('timestamp')
        color_idx = period % len(colors)

        customdata = []
        for j, row in period_data.iterrows():
            point_id = f"period_{int(period)}_point_{int(j)}"
            customdata.append([
                point_id,
                row['timestamp'],
                period_data.loc[j, 'time_interval'],
                row[param_name],
                row.get(selected_params[0], None),
                row.get(selected_params[1], None)
            ])

        fig.add_trace(go.Scatter(
            x=period_data['timestamp'],
            y=period_data[param_name],
            mode='markers+lines',
            marker=dict(color=colors[color_idx], size=6, opacity=0.7),
            line=dict(color=colors[color_idx], width=2),
            customdata=customdata,
            name=f"Период {period + 1}",
            hovertemplate=(
                f'<b>Время:</b> %{{x}}<br>'
                f'<b>{param_name}:</b> %{{customdata[3]:.3f}}<br>'
                f'<b>Период:</b> %{{customdata[2]}}<extra></extra>'
            )
        ))

    if len(combined_data) > 0:
        y_values = combined_data[param_name].dropna()
        if len(y_values) > 0:
            y_min = y_values.min()
            y_max = y_values.max()
            y_range = y_max - y_min

            if y_range > 0:
                padding = y_range * 0.1
                y_range_fixed = [y_min - padding, y_max + padding]
            else:
                if y_min == 0:
                    y_range_fixed = [-1, 1]
                else:
                    y_range_fixed = [y_min * 0.9, y_max * 1.1]

            fig.update_layout(yaxis_range=y_range_fixed)

    fig.update_layout(
        title=f"{param_name} vs Время",
        xaxis_title="Время",
        yaxis_title=param_name,
        height=400,
        showlegend=True,
        legend=dict(
            title="Периоды",
            orientation="v",
            yanchor="top",
            y=1,
            xanchor="left",
            x=1.05
        ),
        margin=dict(t=50, b=50, l=50, r=120),
    )

    fig.update_xaxes(tickformat='%Y-%m-%d %H:%M', tickangle=45)

    return fig


# Простой callback для выделения точек
def register_point_selection_callbacks(app):
    @app.callback(
        Output('selection-store', 'data'),
        [Input('regression-graph', 'clickData'),
         Input('time-series-1', 'clickData'),
         Input('time-series-2', 'clickData')],
        [State('selection-store', 'data')],
        prevent_initial_call=True
    )
    def handle_selection(regression_click, time1_click, time2_click, store_data):
        ctx = callback_context
        if not ctx.triggered:
            return no_update

        click_data = ctx.triggered[0]['value']

        if not click_data or 'points' not in click_data or not click_data['points']:
            # Сброс выделения
            if store_data:
                store_data['selected_timestamp'] = None
            return store_data

        # Получаем timestamp выбранной точки
        point_data = click_data['points'][0]
        timestamp = point_data.get('customdata', [None, None])[1] if 'customdata' in point_data else None

        if timestamp and store_data:
            store_data['selected_timestamp'] = timestamp

        return store_data

    # Callback для отображения информации о выбранной точке
    @app.callback(
        Output('selection-info', 'children'),
        [Input('selection-store', 'data')],
        prevent_initial_call=True
    )
    def show_selection_info(store_data):
        if not store_data or not store_data.get('selected_timestamp'):
            return dbc.Alert("Выберите точку на любом графике", color="info")

        timestamp = store_data['selected_timestamp']

        # Находим все точки с этим timestamp
        related_points = []
        for point in store_data.get('global_data', []):
            if point['timestamp'] == timestamp:
                related_points.append(point)

        if not related_points:
            return dbc.Alert("Данные не найдены", color="warning")

        # Создаем информацию о связанных точках
        info_lines = []
        for point in related_points:
            info_lines.append(
                html.Div([
                    html.Strong(f"Период {point['period'] + 1}: "),
                    f"Параметр 1: {point['param1_value']:.3f}, ",
                    f"Параметр 2: {point['param2_value']:.3f}, ",
                    f"Время: {point['timestamp']}"
                ])
            )

        return dbc.Card([
            dbc.CardHeader("Выбранная точка"),
            dbc.CardBody([
                html.H5(f"Время: {timestamp}"),
                html.Hr(),
                html.Strong("Связанные точки:"),
                html.Div(info_lines)
            ])
        ], color="success", outline=True)