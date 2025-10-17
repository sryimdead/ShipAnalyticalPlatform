import json
import logging
import csv
import io
from datetime import datetime
from typing import Dict

from dash import html, dcc
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import colorsys

from config import Config
from services.api_client import api_client
from utils.base_util import prepare_historical_data, filter_data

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
        utc=10800
    ))

    if result['success']:
        params_data = False
        dframe = prepare_historical_data(result, params_dict)
        if dframe is None:
            return dbc.Alert("Данные отсутствуют", color="warning")

        for key in params_dict.keys():
            if np.any(dframe[f'{params_dict.get(key)}']):
                params_data = True


        parameter_data_json = dframe.to_json(orient='records', date_format='iso')

        if params_data:
            plots, stats = create_state_regression_plots(dframe, states_data, state_info)
            logging.info("Конец расчета регрессии")
            return [plots, stats, parameter_data_json]

        else:
            logging.critical("После подготовки данные отсутствуют")
            return dbc.Alert(f"Данные отсутствуют после подготовки", color="warning")

    else:
        logging.critical(
            f"Неуспешный ответ от API при получении данных параметров {result['status_code']}: {result['message']}")
        return dbc.Alert(f"Ошибка при получении данных параметров: {result['message']}", color="danger")


def get_unique_colors_for_groups(groups):
    """
    Генерирует уникальные цвета для каждой группы в исходном порядке:
    - Зеленые оттенки для in_state=True
    - Красные оттенки для in_state=False
    """
    colors = []

    # Сначала создаем список для всех групп в исходном порядке
    for i, df in enumerate(groups):
        in_state = df['state'].values[0]

        if in_state:
            # Зеленые оттенки для состояний
            hue = 120 / 360  # Зеленый в HSV
            # Равномерно распределяем оттенки среди всех групп состояния
            state_groups_count = sum(1 for g in groups if g['state'].values[0])
            state_group_index = sum(1 for g in groups[:i] if g['state'].values[0])

            saturation = 0.7 + (state_group_index * 0.2) / max(state_groups_count, 1)
            value = 0.4 + (state_group_index * 0.4) / max(state_groups_count, 1)
        else:
            # Красные оттенки для не-состояний
            hue = 0 / 360  # Красный в HSV
            # Равномерно распределяем оттенки среди всех групп не-состояния
            non_state_groups_count = sum(1 for g in groups if not g['state'].values[0])
            non_state_group_index = sum(1 for g in groups[:i] if not g['state'].values[0])

            saturation = 0.7 + (non_state_group_index * 0.2) / max(non_state_groups_count, 1)
            value = 0.4 + (non_state_group_index * 0.4) / max(non_state_groups_count, 1)

        # Конвертируем HSV в RGB, затем в HEX
        rgb = colorsys.hsv_to_rgb(hue, saturation, value)
        hex_color = '#{:02x}{:02x}{:02x}'.format(
            int(rgb[0] * 255),
            int(rgb[1] * 255),
            int(rgb[2] * 255)
        )

        # Более светлый оттенок для регрессии
        rgb_light = colorsys.hsv_to_rgb(hue, saturation * 0.6, min(value + 0.3, 1.0))
        hex_light = '#{:02x}{:02x}{:02x}'.format(
            int(rgb_light[0] * 255),
            int(rgb_light[1] * 255),
            int(rgb_light[2] * 255)
        )

        colors.append({'data': hex_color, 'regression': hex_light})

    return colors


def create_state_regression_plots(dframe, states_data, state_info):
    logging.info('Создание графика регрессии')
    # Создаем основной график регрессии
    regression_fig, regression_results = create_regression_figure(dframe, dframe.columns[1], dframe.columns[2], states_data, state_info)

    filtered_df = filter_data(dframe)
    logging.info('Создание графика временного ряда')
    # Создаем график параметров от времени
    time_fig = create_time_series_figure(filtered_df, states_data, dframe.columns[1], dframe.columns[2])
    logging.info('Регрессия и временной ряд построены')
    # Возвращаем оба графика и кнопку в вертикальном layout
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
                'background-color': 'white',
                'marginBottom': '30px'
            },
            config={'displayModeBar': True, 'displaylogo': False}
        ),
        dbc.Row([
            dbc.Col([
                dbc.Button(
                    "💾 Сохранить результаты регрессии в CSV",
                    id="save-state-regression-btn",
                    color="success",
                    className="w-100",
                    size="lg"
                )
            ], md=6, className="mb-3"),
            dbc.Col([
                html.Div(id="save-result-message", className="text-center mt-2")
            ], md=6)
        ])
    ]), regression_results


def convert_to_serializable(obj):
    """Рекурсивно преобразует numpy типы в JSON-сериализуемые Python типы"""
    if isinstance(obj, dict):
        return {key: convert_to_serializable(value) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [convert_to_serializable(item) for item in obj]
    elif isinstance(obj, (np.integer, np.int32, np.int64)):
        return int(obj)
    elif isinstance(obj, (np.floating, np.float32, np.float64)):
        return float(obj) if not np.isnan(obj) else None
    elif isinstance(obj, np.bool_):
        return bool(obj)
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    elif pd.isna(obj):
        return None
    else:
        return obj


def create_regression_figure(dframe, x_col, y_col, state_data, state_name):
    """Оптимизированное создание графика регрессии с сохранением результатов"""
    groups = split_df_by_state(dframe, state_data)
    fig = go.Figure()
    groups_data = [g['df'] for g in groups]
    colors = get_unique_colors_for_groups(groups_data)

    # Создаем структуру для хранения результатов регрессии
    regression_results = {
        'x_parameter': x_col,
        'y_parameter': y_col,
        'state_name': state_name,
        'total_groups': len(groups),
        'groups': []
    }

    for i, group in enumerate(groups):
        logging.info(f'обработка группы {i}')
        df = group['df']
        if len(df) == 0:
            continue

        in_state = df['state'].iloc[0]
        col = colors[i]

        ts_col = df.columns[0]
        ts = df[ts_col].values
        ts_start = pd.to_datetime(min(ts)).strftime('%d.%m.%y %H:%M:%S')
        ts_end = pd.to_datetime(max(ts)).strftime('%d.%m.%y %H:%M:%S')
        x = df[x_col].values
        y = df[y_col].values

        optimals = group['optimals']

        # Сохраняем информацию о группе
        group_info = {
            'group_id': i + 1,
            'state_type': state_name if in_state else "без состояния",
            'timestamp_start': pd.to_datetime(min(ts)).strftime('%Y-%m-%d %H:%M:%S'),
            'timestamp_end': pd.to_datetime(max(ts)).strftime('%Y-%m-%d %H:%M:%S'),
            'data_points_count': len(df),
            'in_state': bool(in_state),
            'x_mean': float(np.mean(x)) if len(x) > 0 else 0.0,
            'y_mean': float(np.mean(y)) if len(y) > 0 else 0.0,
            'x_std': float(np.std(x)) if len(x) > 0 else 0.0,
            'y_std': float(np.std(y)) if len(y) > 0 else 0.0,
            'regression_model': None,
            'regression_equation': None,
            'r_squared': None,
            'x_range_min': None,
            'x_range_max': None,
            'y_pred_min': None,
            'y_pred_max': None
        }

        if optimals:
            model_name, model, x_range, y_pred = optimals

            # Сохраняем информацию о регрессии
            group_info.update({
                'regression_model': str(model_name),
                'regression_equation': str(model) if model else None,
                'x_range_min': float(np.min(x_range)) if len(x_range) > 0 else None,
                'x_range_max': float(np.max(x_range)) if len(x_range) > 0 else None,
                'y_pred_min': float(np.min(y_pred)) if len(y_pred) > 0 else None,
                'y_pred_max': float(np.max(y_pred)) if len(y_pred) > 0 else None
            })

            # Вычисляем R² если возможно
            try:
                if hasattr(model, 'score'):
                    x_reshaped = x.reshape(-1, 1) if len(x.shape) == 1 else x
                    r_squared = model.score(x_reshaped, y)
                    group_info['r_squared'] = float(r_squared) if not np.isnan(r_squared) else None
                elif hasattr(model, 'rsquared'):
                    group_info['r_squared'] = float(model.rsquared)
            except:
                group_info['r_squared'] = None

            # Добавляем регрессию на график
            fig.add_trace(
                go.Scatter(
                    x=x_range,
                    y=y_pred,
                    mode='lines',
                    line=dict(color=col['regression'], width=3),
                    name=f'{model_name}: {ts_start} - {ts_end}',
                    showlegend=True,
                    hovertemplate=(
                        f'Модель: {model_name}<br>'
                        f'{x_col}: %{{x:.2f}}<br>'
                        f'{y_col}: %{{y:.2f}}<br>'
                        f'Группа {i + 1}: {state_name if in_state else "без состояния"}<extra></extra>'
                    )
                )
            )

        x_display, y_display = x, y

        fig.add_trace(
            go.Scatter(
                x=x_display,
                y=y_display,
                mode='markers',
                marker=dict(color=col['data'], size=6, opacity=0.6),
                name=f'{ts_start} - {ts_end}: {state_name if in_state else "без состояния"}',
                showlegend=True,
                hovertemplate=(
                    f'{x_col}: %{{x:.2f}}<br>'
                    f'{y_col}: %{{y:.2f}}<br>'
                    f'{ts_start} - {ts_end}<br>'
                    f'{state_name if in_state else ""}<extra></extra>'
                )
            )
        )

        # Добавляем информацию о группе в результаты
        regression_results['groups'].append(group_info)

    # Общие настройки графика
    fig.update_layout(
        title=f'Зависимость {y_col} от {x_col}',
        height=700,
        showlegend=True,
        plot_bgcolor='white',
        paper_bgcolor='white',
        margin=dict(l=50, r=50, t=80, b=50),
        xaxis=dict(
            title=x_col,
            showgrid=True,
            gridcolor='lightgray',
            zeroline=True,
            zerolinecolor='lightgray',
            showline=True,
            linecolor='black',
            linewidth=1
        ),
        yaxis=dict(
            title=y_col,
            showgrid=True,
            gridcolor='lightgray',
            zeroline=True,
            zerolinecolor='lightgray',
            showline=True,
            linecolor='black',
            linewidth=1
        )
    )

    try:
        regression_results_json = json.dumps(regression_results, ensure_ascii=False, default=str)
    except Exception as e:
        logging.error(f"Ошибка сериализации regression_results: {e}")
        regression_results_json = json.dumps({
            'x_parameter': regression_results.get('x_parameter'),
            'y_parameter': regression_results.get('y_parameter'),
            'state_name': regression_results.get('state_name'),
            'total_groups': regression_results.get('total_groups')
        }, ensure_ascii=False)
    logging.info('конец обработки групп')
    return fig, regression_results_json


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
    # Работаем с полной копией DataFrame
    df_full = dframe.copy()
    col1 = df_full.columns[1]
    col2 = df_full.columns[2]
    # Векторизованное создание маски состояний
    timestamps = pd.to_datetime(df_full['timestamp'])
    total_mask = pd.Series(False, index=df_full.index)

    for state in states_data:
        mask = (timestamps >= state['start']) & (timestamps <= state['finish'])
        total_mask = total_mask | mask

    df_full['state'] = total_mask
    df_full = df_full.sort_values('timestamp')

    # Создаем группы для поиска оптимумов (на неотфильтрованных данных)
    df_full['state_change'] = (df_full['state'] != df_full['state'].shift()).astype(int).cumsum()

    groups = []

    # Сначала находим оптимумы для каждой неотфильтрованной группы
    for state_id, group_full in df_full.groupby('state_change'):

        group_full_clean = group_full.drop(['state', 'state_change'], axis=1)

        optimals = find_optimal_model(group_full_clean[col1].values, group_full_clean[col2].values)

        # Сохраняем информацию о группе и оптимумах
        group_info = {
            'state_id': state_id,
            'optimals': optimals,
            'is_active_state': group_full['state'].iloc[0],
            'start_time': group_full['timestamp'].min(),
            'end_time': group_full['timestamp'].max()
        }

        groups.append(group_info)

    # Теперь фильтруем весь DataFrame целиком
    df_filtered = filter_data(dframe.copy())


    # Применяем ту же логику состояний к отфильтрованным данным
    timestamps_filtered = pd.to_datetime(df_filtered['timestamp'])
    total_mask_filtered = pd.Series(False, index=df_filtered.index)

    for state in states_data:
        mask = (timestamps_filtered >= state['start']) & (timestamps_filtered <= state['finish'])
        total_mask_filtered = total_mask_filtered | mask

    df_filtered['state'] = total_mask_filtered
    df_filtered = df_filtered.sort_values('timestamp')
    df_filtered['state_change'] = (df_filtered['state'] != df_filtered['state'].shift()).astype(int).cumsum()

    # Создаем финальный результат с отфильтрованными данными и оптимумами
    final_groups = []

    for (state_id, group_filtered), group_info in zip(df_filtered.groupby('state_change'), groups):
        # Сопоставляем отфильтрованные данные с ранее найденными оптимумами
        group_dict = {
            'df': group_filtered.drop(['state_change'], axis=1),
            'optimals': group_info['optimals'],
            'state_id': state_id,
            'is_active_state': group_filtered['state'].iloc[0]
        }

        final_groups.append(group_dict)

    return final_groups


def create_base_regression_figure(dframe):
    """Создает график регрессии для всего DataFrame без разделения на состояния"""
    fig = go.Figure()

    x_col = dframe.columns[1]
    y_col = dframe.columns[2]

    x = dframe[x_col].values
    y = dframe[y_col].values

    if len(x) > 1000:
        indices = np.random.choice(len(x), 1000, replace=False)
        x_sample = x[indices]
        y_sample = y[indices]
    else:
        x_sample, y_sample = x, y

    optimals = find_optimal_model(x_sample, y_sample)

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

    if len(x) > 1000:
        display_indices = np.random.choice(len(x), 500, replace=False)
        x_display = x[display_indices]
        y_display = y[display_indices]
    else:
        x_display, y_display = x, y
    # Добавляем исходные данные
    fig.add_trace(
        go.Scatter(
            x=x_display,
            y=y_display,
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
                dframe = filter_data(historical_df)
                logging.info(f'Данные отфильтрованы, количество: {len(dframe['timestamp'])}')

                # Проверяем, что есть данные
                if len(dframe) > 0:
                    # Создаем график регрессии
                    regression_fig = create_base_regression_figure(dframe)

                    # Создаем график параметров от времени
                    time_fig = create_base_time_series_figure(dframe)

                    # Получаем результаты регрессии для экспорта
                    regression_results = get_base_regression_results(dframe)

                    # Возвращаем оба графика и кнопку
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
                                'background-color': 'white',
                                'marginBottom': '30px'
                            },
                            config={'displayModeBar': True, 'displaylogo': False}
                        ),
                    ])

        # Если данные не получены
        return dbc.Alert("Не удалось получить данные для построения регрессии", color="warning")

    else:
        # Демонстрационный режим - возвращаем заглушку с сообщением
        return dbc.Alert(
            "Режим регрессии без состояний. Для работы необходимо передать параметры объекта.",
            color="info"
        )


def get_base_regression_results(dframe):
    """Собирает результаты регрессии для базового случая (без состояний)"""
    x_col = dframe.columns[1]
    y_col = dframe.columns[2]

    x = dframe[x_col].values
    y = dframe[y_col].values

    # Ограничиваем количество точек для регрессии
    if len(x) > 1000:
        indices = np.random.choice(len(x), 1000, replace=False)
        x_sample = x[indices]
        y_sample = y[indices]
    else:
        x_sample, y_sample = x, y

    optimals = find_optimal_model(x_sample, y_sample)

    result = {
        'group_id': 1,
        'state_type': 'без состояний',
        'timestamp_start': pd.to_datetime(dframe['timestamp'].min()).strftime('%Y-%m-%d %H:%M:%S'),
        'timestamp_end': pd.to_datetime(dframe['timestamp'].max()).strftime('%Y-%m-%d %H:%M:%S'),
        'data_points_count': len(dframe),
        'x_parameter': x_col,
        'y_parameter': y_col,
        'x_mean': np.mean(x) if len(x) > 0 else 0,
        'y_mean': np.mean(y) if len(y) > 0 else 0,
        'x_std': np.std(x) if len(x) > 0 else 0,
        'y_std': np.std(y) if len(y) > 0 else 0,
    }

    if optimals:
        model_name, model, x_range, y_pred = optimals
        result.update({
            'regression_model': model_name,
            'regression_equation': str(model),
            'r_squared': getattr(model, 'score', lambda x, y: None)(x_sample.reshape(-1, 1), y_sample) if hasattr(model,
                                                                                                                  'score') else None,
            'x_min': np.min(x_range),
            'x_max': np.max(x_range),
            'y_min_pred': np.min(y_pred),
            'y_max_pred': np.max(y_pred),
        })
    else:
        result.update({
            'regression_model': 'не определена',
            'regression_equation': 'не определена',
            'r_squared': None,
            'x_min': None,
            'x_max': None,
            'y_min_pred': None,
            'y_max_pred': None,
        })

    return [result]


def get_duration_string(ts):
    days = ts // 86400
    ts -= days * 86400
    hrs = ts // 3600
    ts -= hrs * 3600
    mins = ts // 60
    secs = ts - mins * 60

    days_str = f'{days} дн.' if days > 0 else ''
    hrs_str = f'{hrs} ч.' if hrs > 0 else ''
    mins_str = f'{mins} мин.' if mins > 0 else ''
    secs_str = f'{secs} сек.' if secs > 0 else ''

    return f'{days_str} {hrs_str} {mins_str} {secs_str}'