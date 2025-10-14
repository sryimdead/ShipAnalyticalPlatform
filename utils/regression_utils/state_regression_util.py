import logging
from datetime import datetime

from dash import html, dcc
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import colorsys

from config import Config
from services.api_client import api_client
from utils.base_util import prepare_historical_data, filter_non_unique_data

import dash_bootstrap_components as dbc
import numpy as np
import pandas as pd

from utils.regression_utils.find_optimal_model import find_optimal_model


def calc_state_regression(
        states_data,
        using_states,
        strict_bounds,
        object_id,
        params_dict,
        date_start,
        date_finish,
        auth_data,
        state_info
):
    if using_states:
        if strict_bounds:
            if date_start > states_data[0]['start']:
                states_data[0]['start'] = date_start
            if date_finish < states_data[-1]['finish']:
                states_data[-1]['finish'] = date_finish
        else:
            if date_start > states_data[0]['start']:
                date_start = states_data[0]['start']
            if date_finish < states_data[-1]['finish']:
                date_finish = states_data[-1]['finish']

        return calc_regression_with_states(states_data, object_id, params_dict, date_start, date_finish, auth_data,
                                           state_info)
    return calc_base_regression(object_id, params_dict, date_start, date_finish, auth_data)


def calc_regression_with_states(
        states_data,
        object_id,
        params_dict,
        date_start,
        date_finish,
        auth_data,
        state_info
):
    api_client.set_session_id(auth_data['session_id'])
    result = api_client.get(Config.PARAM_DATA_URL.format(
        object_id=object_id,
        params=','.join(params_dict.keys()),
        dt_start=date_start.strftime('%Y-%m-%d'),
        dt_finish=date_finish.strftime('%Y-%m-%d'),
        t_start=date_start.strftime('%H:%M:%S'),
        t_finish=date_finish.strftime('%H:%M:%S'),
        utc="10800"
    ))

    if result['success']:
        params_data = False
        historical_df = prepare_historical_data(result, params_dict)
        if historical_df is None:
            return dbc.Alert("Данные отсутствуют", color="warning")

        dframe = filter_non_unique_data(historical_df)

        for key in params_dict.keys():
            if np.any(dframe[f'{params_dict.get(key)}']):
                params_data = True

        if params_data:
            return create_state_regression_plots(dframe, states_data, state_info)

        else:
            logging.critical("После подготовки данные отсутствуют")
            return dbc.Alert(f"Данные отсутствуют после подготовки", color="warning")

    else:
        logging.critical(
            f"Неуспешный ответ от API при получении данных параметров {result['status_code']}: {result['message']}")
        return dbc.Alert(f"Ошибка при получении данных параметров: {result['message']}", color="danger")


def get_unique_colors_for_groups(groups):
    """
    Генерирует уникальные цвета для каждой группы, сохраняя оттенки:
    - Зеленые оттенки для in_state=True
    - Красные оттенки для in_state=False
    """
    colors = []

    # Разделяем группы по состоянию
    state_groups = [df for df in groups if df['state'].values[0]]
    non_state_groups = [df for df in groups if not df['state'].values[0]]

    # Генерируем оттенки зеленого для state_groups
    for i, df in enumerate(state_groups):
        # От темно-зеленого к светло-зеленому
        hue = 120 / 360  # Зеленый в HSV
        saturation = 0.8 + (i * 0.1) / len(state_groups)  # От 0.8 до 0.9
        value = 0.5 + (i * 0.3) / len(state_groups)  # От 0.5 до 0.8

        # Конвертируем HSV в RGB, затем в HEX
        rgb = colorsys.hsv_to_rgb(hue, saturation, value)
        hex_color = '#{:02x}{:02x}{:02x}'.format(
            int(rgb[0] * 255),
            int(rgb[1] * 255),
            int(rgb[2] * 255)
        )

        # Более светлый оттенок для регрессии
        rgb_light = colorsys.hsv_to_rgb(hue, saturation * 0.7, min(value + 0.2, 1.0))
        hex_light = '#{:02x}{:02x}{:02x}'.format(
            int(rgb_light[0] * 255),
            int(rgb_light[1] * 255),
            int(rgb_light[2] * 255)
        )

        colors.append({'data': hex_color, 'regression': hex_light})

    # Генерируем оттенки красного для non_state_groups
    for i, df in enumerate(non_state_groups):
        # От темно-красного к светло-красному
        hue = 0 / 360  # Красный в HSV
        saturation = 0.8 + (i * 0.1) / len(non_state_groups)  # От 0.8 до 0.9
        value = 0.5 + (i * 0.3) / len(non_state_groups)  # От 0.5 до 0.8

        # Конвертируем HSV в RGB, затем в HEX
        rgb = colorsys.hsv_to_rgb(hue, saturation, value)
        hex_color = '#{:02x}{:02x}{:02x}'.format(
            int(rgb[0] * 255),
            int(rgb[1] * 255),
            int(rgb[2] * 255)
        )

        # Более светлый оттенок для регрессии
        rgb_light = colorsys.hsv_to_rgb(hue, saturation * 0.7, min(value + 0.2, 1.0))
        hex_light = '#{:02x}{:02x}{:02x}'.format(
            int(rgb_light[0] * 255),
            int(rgb_light[1] * 255),
            int(rgb_light[2] * 255)
        )

        colors.append({'data': hex_color, 'regression': hex_light})

    return colors


def create_state_regression_plots(dframe, states_data, state_info):
    groups = split_df_by_state(dframe, states_data)

    # Создаем основной график регрессии
    regression_fig = create_regression_figure(groups, dframe.columns[1], dframe.columns[2], state_info)

    # Создаем график параметров от времени
    time_fig = create_time_series_figure(dframe, states_data, dframe.columns[1], dframe.columns[2])

    # Возвращаем оба графика в вертикальном layout
    return html.Div([
        html.H4("График регрессии по группам", style={'textAlign': 'center', 'marginBottom': '20px'}),
        dcc.Graph(
            figure=regression_fig,
            style={
                'height': '700px',
                'width': '100%',
                'display': 'inline-block',
                'background-color': 'white',
                'marginBottom': '30px'
            },
            config={'displayModeBar': True, 'displaylogo': False}
        ),
        html.H4("Зависимость параметров от времени", style={'textAlign': 'center', 'marginBottom': '20px'}),
        dcc.Graph(
            figure=time_fig,
            style={
                'height': '500px',
                'width': '100%',
                'display': 'inline-block',
                'background-color': 'white'
            },
            config={'displayModeBar': True, 'displaylogo': False}
        )
    ])


def create_regression_figure(groups, x_col, y_col, state_name):
    """Создает график регрессии для групп"""
    fig = go.Figure()
    colors = get_unique_colors_for_groups(groups)

    for i, df in enumerate(groups):
        timestamp_col = 'timestamp'
        in_state = df['state'].values[0]
        state_info = f'Состояние: {state_name}' if in_state else ''
        col = colors[i]

        x = df[x_col].values
        y = df[y_col].values
        ts = df[timestamp_col].values
        min_ts = pd.to_datetime(min(ts)).strftime('%Y-%m-%d %H:%M:%S')
        max_ts = pd.to_datetime(max(ts)).strftime('%Y-%m-%d %H:%M:%S')

        optimals = find_optimal_model(x, y)
        if optimals:
            model_name, model, x_range, y_pred = optimals

            # Добавляем регрессию
            fig.add_trace(
                go.Scatter(
                    x=x_range,
                    y=y_pred,
                    mode='lines',
                    legendgroup=f'group_{i}',
                    line=dict(
                        color=col['regression'],
                        width=3,
                        dash='solid'
                    ),
                    showlegend=True,
                    hovertemplate=(
                        f'Интервал: {min_ts} - {max_ts}<br>'
                        f'{state_info}<br>'
                        f'Модель: {model_name}<br>'
                    )
                )
            )

        # Добавляем данные
        fig.add_trace(
            go.Scatter(
                x=x,
                y=y,
                mode='markers',
                name=f'Данные',
                legendgroup=f'group_{i}',
                marker=dict(
                    color=col['data'],
                    size=8,
                    opacity=0.7,
                    line=dict(width=1, color='darkgray')
                ),
                showlegend=True,
                hovertemplate=(
                    f'{x_col}: %{{x:.2f}}<br>'
                    f'{y_col}: %{{y:.2f}}<br>'
                    f'{state_info}<br>'
                    f'Время: {min_ts} - {max_ts}<extra></extra>'
                )
            )
        )

    # Настройка легенды
    fig.update_layout(
        title=f'Зависимость {y_col} от {x_col}',
        xaxis_title=x_col,
        yaxis_title=y_col,
        hovermode='closest',
        height=700,
        showlegend=True,
        legend=dict(
            orientation="v",
            yanchor="top",
            y=1,
            xanchor="right",
            x=1.1,
            bgcolor='rgba(255,255,255,0.8)',
            bordercolor='lightgray',
            borderwidth=1
        ),
        plot_bgcolor='white',
        paper_bgcolor='white',
        margin=dict(l=50, r=150, t=80, b=50),
        xaxis=dict(
            showgrid=True,
            gridcolor='lightgray',
            zeroline=True,
            zerolinecolor='lightgray',
            showline=True,
            linecolor='black',
            linewidth=1,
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
            automargin=True
        )
    )

    return fig


def create_time_series_figure(dframe, states_data, par1_col, par2_col):
    """Создает график зависимости двух параметров от времени с двумя осями Y"""

    # Создаем subplot с двумя осями Y
    fig = make_subplots(specs=[[{"secondary_y": True}]])

    # Добавляем первый параметр (левая ось Y)
    fig.add_trace(
        go.Scatter(
            x=dframe['timestamp'],
            y=dframe[par1_col],
            mode='lines+markers',
            name=par1_col,
            line=dict(color='#1f77b4', width=2),
            marker=dict(size=4, opacity=0.7),
            hovertemplate=(
                f'<b>{par1_col}</b><br>'
                'Время: %{x|%Y-%m-%d %H:%M:%S}<br>'
                'Значение: %{y:.2f}<extra></extra>'
            )
        ),
        secondary_y=False,
    )

    # Добавляем второй параметр (правая ось Y)
    fig.add_trace(
        go.Scatter(
            x=dframe['timestamp'],
            y=dframe[par2_col],
            mode='lines+markers',
            name=par2_col,
            line=dict(color='#ff7f0e', width=2),
            marker=dict(size=4, opacity=0.7),
            hovertemplate=(
                f'<b>{par2_col}</b><br>'
                'Время: %{x|%Y-%m-%d %H:%M:%S}<br>'
                'Значение: %{y:.2f}<extra></extra>'
            )
        ),
        secondary_y=True,
    )

    # Добавляем области состояний (интервалы)
    for i, state in enumerate(states_data):
        fig.add_vrect(
            x0=state['start'],
            x1=state['finish'],
            fillcolor="lightgreen",
            opacity=0.3,
            layer="below",
            line_width=0,
            annotation_text=f"Факт {i + 1}" if len(states_data) > 1 else "Состояние",
            annotation_position="top left",
            annotation=dict(
                font_size=10,
                font_color="darkgreen"
            )
        )

    # Настройка осей и layout
    fig.update_layout(
        title=f'Зависимость параметров {par1_col} и {par2_col} от времени',
        xaxis_title='Время',
        hovermode='x unified',
        height=500,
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
        margin=dict(l=50, r=50, t=80, b=50),
        xaxis=dict(
            showgrid=True,
            gridcolor='lightgray',
            zeroline=True,
            zerolinecolor='lightgray',
            showline=True,
            linecolor='black',
            linewidth=1
        )
    )

    # Настройка левой оси Y
    fig.update_yaxes(
        title_text=par1_col,
        secondary_y=False,
        showgrid=True,
        gridcolor='lightgray',
        zeroline=True,
        zerolinecolor='lightgray',
        showline=True,
        linecolor='black',
        linewidth=1
    )

    # Настройка правой оси Y
    fig.update_yaxes(
        title_text=par2_col,
        secondary_y=True,
        showgrid=False,
        zeroline=True,
        zerolinecolor='lightgray',
        showline=True,
        linecolor='black',
        linewidth=1
    )

    return fig


def split_df_by_state(dframe, states_data):
    df = dframe.copy()
    result = np.zeros(len(df), dtype=bool)
    timestamps = df['timestamp'].values.astype('datetime64[s]')

    for state in states_data:
        mask = (timestamps >= state['start']) & (timestamps <= state['finish'])
        result = result | mask

    df['state'] = result

    groups = []
    current_group = []
    current_state = None

    for idx, row in df.iterrows():
        if current_state is None:
            current_state = row['state']
            current_group.append(row)
        elif row['state'] == current_state:
            current_group.append(row)
        else:
            groups.append(pd.DataFrame(current_group))
            current_group = [row]
            current_state = row['state']

    if current_group:
        groups.append(pd.DataFrame(current_group))

    return groups


def create_base_regression_figure(dframe):
    """Создает график регрессии для всего DataFrame без разделения на состояния"""
    fig = go.Figure()

    x_col = dframe.columns[1]
    y_col = dframe.columns[2]

    x = dframe[x_col].values
    y = dframe[y_col].values

    # Находим оптимальную регрессию для всех данных
    optimals = find_optimal_model(x, y)

    if optimals:
        model_name, model, x_range, y_pred = optimals

        # Добавляем линию регрессии
        fig.add_trace(
            go.Scatter(
                x=x_range,
                y=y_pred,
                mode='lines',
                name=f'Регрессия ({model_name})',
                line=dict(
                    color='#2E86AB',
                    width=4,
                    dash='solid'
                ),
                showlegend=True,
                hovertemplate=(
                    f'Модель: {model_name}<br>'
                    f'{x_col}: %{{x:.2f}}<br>'
                    f'{y_col}: %{{y:.2f}}<extra></extra>'
                )
            )
        )

    # Добавляем исходные данные
    fig.add_trace(
        go.Scatter(
            x=x,
            y=y,
            mode='markers',
            name='Данные',
            marker=dict(
                color='#A23B72',
                size=8,
                opacity=0.7,
                line=dict(width=1, color='darkgray')
            ),
            showlegend=True,
            hovertemplate=(
                f'{x_col}: %{{x:.2f}}<br>'
                f'{y_col}: %{{y:.2f}}<extra></extra>'
            )
        )
    )

    # Настройка layout
    fig.update_layout(
        title=f'Зависимость {y_col} от {x_col}',
        xaxis_title=x_col,
        yaxis_title=y_col,
        hovermode='closest',
        height=700,
        showlegend=True,
        legend=dict(
            orientation="v",
            yanchor="top",
            y=1,
            xanchor="right",
            x=1.1,
            bgcolor='rgba(255,255,255,0.8)',
            bordercolor='lightgray',
            borderwidth=1
        ),
        plot_bgcolor='white',
        paper_bgcolor='white',
        margin=dict(l=50, r=150, t=80, b=50),
        xaxis=dict(
            showgrid=True,
            gridcolor='lightgray',
            zeroline=True,
            zerolinecolor='lightgray',
            showline=True,
            linecolor='black',
            linewidth=1,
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
            automargin=True
        )
    )

    return fig


def create_base_time_series_figure(dframe):
    """Создает график зависимости параметров от времени без состояний"""

    # Создаем subplot с двумя осями Y
    fig = make_subplots(specs=[[{"secondary_y": True}]])

    par1_col = dframe.columns[1]
    par2_col = dframe.columns[2]

    # Добавляем первый параметр (левая ось Y)
    fig.add_trace(
        go.Scatter(
            x=dframe['timestamp'],
            y=dframe[par1_col],
            mode='lines+markers',
            name=par1_col,
            line=dict(color='#1f77b4', width=2),
            marker=dict(size=4, opacity=0.7),
            hovertemplate=(
                f'<b>{par1_col}</b><br>'
                'Время: %{x|%Y-%m-%d %H:%M:%S}<br>'
                'Значение: %{y:.2f}<extra></extra>'
            )
        ),
        secondary_y=False,
    )

    # Добавляем второй параметр (правая ось Y)
    fig.add_trace(
        go.Scatter(
            x=dframe['timestamp'],
            y=dframe[par2_col],
            mode='lines+markers',
            name=par2_col,
            line=dict(color='#ff7f0e', width=2),
            marker=dict(size=4, opacity=0.7),
            hovertemplate=(
                f'<b>{par2_col}</b><br>'
                'Время: %{x|%Y-%m-%d %H:%M:%S}<br>'
                'Значение: %{y:.2f}<extra></extra>'
            )
        ),
        secondary_y=True,
    )

    # Настройка осей и layout
    fig.update_layout(
        title=f'Зависимость параметров {par1_col} и {par2_col} от времени',
        xaxis_title='Время',
        hovermode='x unified',
        height=500,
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
        margin=dict(l=50, r=50, t=80, b=50),
        xaxis=dict(
            showgrid=True,
            gridcolor='lightgray',
            zeroline=True,
            zerolinecolor='lightgray',
            showline=True,
            linecolor='black',
            linewidth=1
        )
    )

    # Настройка левой оси Y
    fig.update_yaxes(
        title_text=par1_col,
        secondary_y=False,
        showgrid=True,
        gridcolor='lightgray',
        zeroline=True,
        zerolinecolor='lightgray',
        showline=True,
        linecolor='black',
        linewidth=1
    )

    # Настройка правой оси Y
    fig.update_yaxes(
        title_text=par2_col,
        secondary_y=True,
        showgrid=False,
        zeroline=True,
        zerolinecolor='lightgray',
        showline=True,
        linecolor='black',
        linewidth=1
    )

    return fig


# Обновляем основную функцию calc_base_regression чтобы она принимала параметры
def calc_base_regression(
        object_id=None,
        params_dict=None,
        date_start=None,
        date_finish=None,
        auth_data=None
):
    """
    Вычисляет и строит регрессию для всего DataFrame без учета состояний
    """
    # Если переданы параметры для запроса данных
    if all([object_id, params_dict, date_start, date_finish, auth_data]):
        api_client.set_session_id(auth_data['session_id'])
        result = api_client.get(Config.PARAM_DATA_URL.format(
            object_id=object_id,
            params=','.join(params_dict.keys()),
            dt_start=date_start.strftime('%Y-%m-%d'),
            dt_finish=date_finish.strftime('%Y-%m-%d'),
            t_start=date_start.strftime('%H:%M:%S'),
            t_finish=date_finish.strftime('%H:%M:%S'),
            utc="10800"
        ))

        if result['success']:
            historical_df = prepare_historical_data(result, params_dict)
            if historical_df is not None:
                dframe = filter_non_unique_data(historical_df)

                # Проверяем, что есть данные
                if len(dframe) > 0:
                    # Создаем график регрессии
                    regression_fig = create_base_regression_figure(dframe)

                    # Создаем график параметров от времени
                    time_fig = create_base_time_series_figure(dframe)

                    # Возвращаем оба графика
                    return html.Div([
                        html.H4("График регрессии (без состояний)",
                                style={'textAlign': 'center', 'marginBottom': '20px'}),
                        dcc.Graph(
                            figure=regression_fig,
                            style={
                                'height': '700px',
                                'width': '100%',
                                'display': 'inline-block',
                                'background-color': 'white',
                                'marginBottom': '30px'
                            },
                            config={'displayModeBar': True, 'displaylogo': False}
                        ),
                        html.H4("Зависимость параметров от времени (без состояний)",
                                style={'textAlign': 'center', 'marginBottom': '20px'}),
                        dcc.Graph(
                            figure=time_fig,
                            style={
                                'height': '500px',
                                'width': '100%',
                                'display': 'inline-block',
                                'background-color': 'white'
                            },
                            config={'displayModeBar': True, 'displaylogo': False}
                        )
                    ])

        # Если данные не получены
        return dbc.Alert("Не удалось получить данные для построения регрессии", color="warning")

    else:
        # Демонстрационный режим - возвращаем заглушку с сообщением
        return dbc.Alert(
            "Режим регрессии без состояний. Для работы необходимо передать параметры объекта.",
            color="info"
        )