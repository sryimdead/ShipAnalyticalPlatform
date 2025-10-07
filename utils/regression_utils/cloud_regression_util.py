import logging
from typing import List

import numpy as np
import pandas as pd
import plotly.express as px
from dash import dcc, html
import plotly.graph_objects as go
import dash_bootstrap_components as dbc

from config import Config
from utils.base_util import prepare_historical_data, filter_non_unique_data
from services.api_client import ParameterDataAPIClient
from services.parameter_service import parameter_service
from utils.regression_utils.find_optimal_model import find_optimal_model


def calc_cloud_regression(
        object_id,
        selected_params,
        starts,
        ends,
        auth_data
):
    logging.info("Начало построения облачной регрессии")
    dframes = []
    for start, end in zip(starts, ends):
        parameters_data = ParameterDataAPIClient(f"{Config.BASE_URL}{Config.DATA_URL.format(
            object_id=object_id,
            params=','.join(selected_params),
            dt_start=start.strftime("%Y-%m-%d"),
            dt_finish=end.strftime("%Y-%m-%d"),
            t_start=start.strftime("%H:%M:%S"),
            t_finish=end.strftime("%H:%M:%S"),
            utc="10800"
        )}")
        parameters_data.set_session_id(auth_data['session_id'])

        result = parameters_data.get_object_historical_data()
        if result['success']:
            param1_data = False
            param2_data = False
            historical_df = prepare_historical_data(result)
            if historical_df is None:
                logging.critical(f"Нет данных за период {start}:{end}")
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

    if len(dframes) == 0:
        logging.critical(f"Пустые данные после фильтрации")

    return get_regression_clouds(dframes)


def get_regression_clouds(dframes: List[pd.DataFrame]):
    if not dframes:
        return dbc.Alert("Данные отсутствуют", color="warning")

    # Создаем фигуру без subplots (простой график)
    fig = go.Figure()

    # Цвета для разных датафреймов
    colors = px.colors.qualitative.Plotly

    # Собираем информацию о временных интервалах для легенды
    time_intervals = []

    for i, df in enumerate(dframes):
        if df is None or len(df.columns) < 3:
            continue

        timestamp_col = 'timestamp'
        x_col = df.columns[1]
        y_col = df.columns[2]

        # Убираем NaN значения
        clean_df = df[[timestamp_col, x_col, y_col]].dropna()
        if len(clean_df) < 2:
            continue

        x = clean_df[x_col].values
        y = clean_df[y_col].values

        # Строим линейную регрессию
        model_name, model, x_range, y_pred = find_optimal_model(x, y)

        # Сохраняем временной интервал для этого набора данных
        start_time = clean_df[timestamp_col].min()
        end_time = clean_df[timestamp_col].max()
        time_intervals.append(f"{start_time} - {end_time} ({model_name})")

        color = colors[i % len(colors)]

        # Извлекаем RGB компоненты цвета
        r = int(color[1:3], 16)
        g = int(color[3:5], 16)
        b = int(color[5:7], 16)


        colorscale = [
            [0, f'rgba({r}, {g}, {b}, 0)'],
            [0.2, f'rgba({r}, {g}, {b}, 0.2)'],
            [0.4, f'rgba({r}, {g}, {b}, 0.4)'],
            [0.6, f'rgba({r}, {g}, {b}, 0.6)'],
            [0.8, f'rgba({r}, {g}, {b}, 0.8)'],
            [1, f'rgba({r}, {g}, {b}, 1)']
        ]

        y_position = 0.95 - (i * 0.2)

        # Создаем концентрационное облако
        fig.add_trace(
            go.Histogram2dContour(
                x=x,
                y=y,
                colorscale=colorscale,
                contours=dict(
                    coloring='heatmap',
                    showlabels=False,
                    showlines=False
                ),
                colorbar=dict(
                    title=dict(text=f"Плотность {i + 1}", side="right"),
                    thickness=15,
                    len=0.12,
                    y=y_position,
                    yanchor='middle'
                ),
                name=f'Облако {i + 1}',
                hoverinfo='skip',
                showlegend=False,
                ncontours=25,
                line=dict(width=0),
                autobinx=False,
                autobiny=False,
                xbins=dict(
                    start=x.min(),
                    end=x.max(),
                    size=(x.max() - x.min()) / 50
                ),
                ybins=dict(
                    start=y.min(),
                    end=y.max(),
                    size=(y.max() - y.min()) / 50
                ),
                zauto=True,
                zmin=0,
                zmax=1
            )
        )

        # Добавляем линию регрессии
        fig.add_trace(
            go.Scatter(
                x=x_range,
                y=y_pred,
                mode='lines',
                name=f'Регрессия {i + 1} : {model_name}',

                hovertemplate=(
                    f'<b>Период:</b> {start_time} - {end_time}<br>'
                ),
                line=dict(
                    color=color,
                    width=4,
                    dash='solid'
                ),
                showlegend=True,
                hoverinfo='text'
            )
        )

    # Настраиваем layout
    if dframes and not dframes[0] is None:
        x_col = dframes[0].columns[1]
        y_col = dframes[0].columns[2]

        # Находим общие границы
        valid_dfs = [df for df in dframes if df is not None and not df.empty]
        if valid_dfs:
            x_min = min([df[x_col].min() for df in valid_dfs])
            x_max = max([df[x_col].max() for df in valid_dfs])
            y_min = min([df[y_col].min() for df in valid_dfs])
            y_max = max([df[y_col].max() for df in valid_dfs])

            # Добавляем отступ
            x_padding = (x_max - x_min) * 0.05
            y_padding = (y_max - y_min) * 0.05

            fig.update_layout(
                title='Концентрационные облака регрессий',
                xaxis_title=x_col,
                yaxis_title=y_col,
                hovermode='closest',
                height=700,
                showlegend=True,
                legend=dict(
                    orientation="h",
                    yanchor="bottom",
                    y=1.02,
                    xanchor="right",
                    x=1
                ),
                plot_bgcolor='white',
                paper_bgcolor='white',
                margin=dict(l=50, r=100, t=80, b=50),
                xaxis=dict(
                    showgrid=True,
                    gridcolor='lightgray',
                    zeroline=True,
                    zerolinecolor='lightgray',
                    showline=True,
                    linecolor='black',
                    linewidth=1,
                    range=[x_min - x_padding, x_max + x_padding],
                    automargin=True
                ),
                yaxis=dict(
                    showgrid=True,
                    gridcolor='lightgray',
                    zeroline=True,
                    zerolinecolor='lightgray',
                    showline=True,
                    linecolor='black',
                    linewidth=1,
                    range=[y_min - y_padding, y_max + y_padding],
                    automargin=True
                )
            )

    # Создаем цветовую легенду
    legend_items = []
    for i, interval in enumerate(time_intervals):
        if i < len(colors):
            legend_items.append(
                html.Li([
                    html.Span(style={
                        'display': 'inline-block',
                        'width': '20px',
                        'height': '20px',
                        'background-color': colors[i % len(colors)],
                        'margin-right': '10px',
                        'border': '2px solid #333',
                        'border-radius': '3px'
                    }),
                    html.Span(interval, style={'color': 'black', 'font-size': '12px'})
                ], style={'margin-bottom': '8px'})
            )

    legend_html = html.Div([
        html.H4("Временные интервалы:", style={'color': 'black', 'margin-bottom': '15px'}),
        html.Ul(legend_items, style={'padding-left': '20px', 'margin-bottom': '20px'}),
    ], style={
        'margin-left': '15px',
        'margin-top': '15px',
        'font-size': '12px',
        'background-color': 'white',
        'padding': '15px',
        'border-radius': '8px',
        'border': '1px solid #ddd'
    })

    return html.Div([
        html.Div([
            dcc.Graph(
                figure=fig,
                style={
                    'height': '700px',
                    'width': '75%',
                    'display': 'inline-block',
                    'background-color': 'white'
                },
                config={'displayModeBar': True, 'displaylogo': False}
            ),
            html.Div([
                legend_html
            ], style={
                'width': '25%',
                'display': 'inline-block',
                'vertical-align': 'top',
                'padding': '15px'
            })
        ], style={
            'display': 'flex',
            'background-color': 'white',
            'width': '100%',
            'height': '700px'
        })
    ], style={
        'background-color': 'white',
        'width': '100%',
        'height': '700px'
    })