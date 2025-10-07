import logging
from typing import Dict, List
from datetime import datetime, timedelta

import numpy as np
import pandas as pd
import plotly.express as px
from dash import dcc, html
import plotly.graph_objects as go
import dash_bootstrap_components as dbc

from config import Config
from utils.base_util import prepare_historical_data, filter_non_unique_data, create_scatter_plot
from services.api_client import ParameterDataAPIClient
from services.parameter_service import parameter_service
from utils.regression_utils.find_optimal_model import find_optimal_model


def calc_step_regression(
        object_id: int,
        selected_params,
        dt_start: datetime,
        dt_step: int,
        periods: int,
        utc_offset: int,
        auth_data: Dict
):
    delta = timedelta(seconds=dt_step)
    dframes = []
    time_intervals = []

    current_dt = dt_start
    for i in range(periods):
        dt_finish = current_dt + delta
        date_start = current_dt.strftime("%Y-%m-%d")
        date_finish = dt_finish.strftime("%Y-%m-%d")
        time_start = current_dt.strftime("%H:%M:%S")
        time_finish = dt_finish.strftime("%H:%M:%S")
        current_dt = dt_finish

        parameters_data = ParameterDataAPIClient(f"{Config.BASE_URL}{Config.DATA_URL.format(
            object_id=object_id,
            params=','.join(selected_params),
            dt_start=date_start,
            dt_finish=date_finish,
            t_start=time_start,
            t_finish=time_finish,
            utc=utc_offset
        )}")
        parameters_data.set_session_id(auth_data['session_id'])

        result = parameters_data.get_object_historical_data()
        if result['success']:
            param1_data = False
            param2_data = False
            historical_df = prepare_historical_data(result)
            if historical_df is None:
                continue

            dframe = filter_non_unique_data(historical_df)

            for param_data in dframe[f'{parameter_service.get_parameter_by_id(selected_params[0])}']:
                if param_data != 0:
                    param1_data = True
            for param_data in dframe[f'{parameter_service.get_parameter_by_id(selected_params[1])}']:
                if param_data != 0:
                    param2_data = True
            if param1_data and param2_data:
                dframes.append(dframe)
                time_intervals.append(
                    f"{current_dt.strftime('%Y-%m-%d %H:%M')} - {dt_finish.strftime('%Y-%m-%d %H:%M')}")

        current_dt = dt_finish
    if not len(dframes):
        logging.critical("Пустые данные по всем периодам")
        return dbc.Alert("Данные отсутствуют", color="warning")
    return get_step_regression_plot(dframes, time_intervals, selected_params)


def get_step_regression_plot(dframes: List[pd.DataFrame], time_intervals: List[str], selected_params: List[str]):
    if not dframes:
        logging.critical("Построение графика с пустыми данными")
        return html.Div([
            dbc.Alert("Нет данных для построения графика", color="warning", className="mt-3")
        ])

    return create_plotly_figure(dframes, time_intervals, selected_params)




def create_plotly_figure(dframes, time_intervals, selected_params):
    fig = go.Figure()
    selected_params = [parameter_service.get_parameter_by_id(param) for param in selected_params]
    any_regression = []
    # Создаем цветовую палитру
    colors = px.colors.qualitative.Plotly
    if len(time_intervals) > len(colors):
        colors = px.colors.qualitative.Alphabet

    # Для каждого временного промежутка строим регрессию
    for i, (df, interval) in enumerate(zip(dframes, time_intervals)):
        if df is None:
            continue

        param_x = selected_params[0]
        param_y = selected_params[1]
        # Проверяем наличие параметров в данных
        if param_x not in df.columns or param_y not in df.columns:
            continue

        # Убираем NaN значения
        valid_data = df[[param_x, param_y]].dropna()
        if len(valid_data) < 2:
            continue

        x_vals = valid_data[param_x].values
        y_vals = valid_data[param_y].values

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

            # Добавляем точки данных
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
                name=f"{interval} (данные)",
                showlegend=True,
                hovertemplate=(
                    f'<b>{param_x}:</b> %{{x:.3f}}<br>'
                    f'<b>{param_y}:</b> %{{y:.3f}}<br>'
                    f'<b>Период:</b> {interval}<extra></extra>'
                )
            ))

        except Exception as e:
            print(f"Ошибка построения регрессии для периода {interval}: {e}")
            continue

    # Настраиваем layout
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
        margin=dict(r=150)
    )

    message = dbc.Alert("График регрессии построен успешно!", color="success", className="mb-3")

    if not np.any(any_regression):
        message = dbc.Alert("Ни на одном промежутке не найдено достаточно данных для построения регрессии. Вывожу диаграммы рассеивания.", color="warning", className="mb-3")
    elif not np.all(any_regression):
        message = dbc.Alert(
            "На некоторых промежутках не найдено достаточно данных для построения регрессии. Для этих промежутков вывожу диаграммы рассеивания.",
            color="info", className="mb-3")


    return html.Div([
        message,
        dcc.Graph(
            figure=fig,
            config={'displayModeBar': True},
            style={'height': '600px', 'width': '100%'}
        )
    ])