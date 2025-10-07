import logging
from typing import (
    Any,
    Dict,
    List,
    Optional,
)

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from services.parameter_service import parameter_service


def prepare_historical_data(api_response: Dict[str, Any]) -> Optional[pd.DataFrame]:
    """Подготовка данных из API ответа в DataFrame"""
    try:
        data = api_response.get('data', {}).get('result', {})

        if not data:
            raise ValueError("Нет данных в ответе API")

        param_data = {}


        for param_id, param_info in data.items():
            if len(param_info['data']) > 0:
                timestamps = []
                values = []

                for item in param_info['data']:
                    if len(item) > 0 and isinstance(item[1], float):
                        timestamps.append(int(item[0] / 1000))
                        values.append(item[1])
                    else:
                        continue

                param_data[param_id] = {
                    'timestamps': timestamps,
                    'values': values
                }

            else:
                logging.critical(f"Пустые данные параметра {param_id}")
                return None

        if not param_data:
            raise ValueError("Нет корректных данных параметров")

        logging.info(f"Данные параметров получены")

        all_timestamps = set()
        for param_id, data_dict in param_data.items():
            all_timestamps.update(data_dict['timestamps'])

        sorted_timestamps = sorted(all_timestamps)

        df = pd.DataFrame({'timestamp': sorted_timestamps})

        for param_id, data_dict in param_data.items():
            logging.info(f"Параметр: {param_id}, количество: {len(data_dict['values'])}")
            param_df = pd.DataFrame({
                'timestamp': data_dict['timestamps'],
                param_id: data_dict['values']
            })

            df = pd.merge(df, param_df, on='timestamp', how='left')

        if pd.api.types.is_integer_dtype(df['timestamp']):
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='s')


        param_cols = [col for col in df.columns if col != 'timestamp']
        non_zero_counts = df[param_cols].astype(bool).sum(axis=1)
        df = df[non_zero_counts >= 2]

        logging.info(f"Удалены 0 строки, осталось: {len(df['timestamp'])}")

        df = df.sort_values('timestamp').reset_index(drop=True)
        columns = []
        for column in df.columns:
            if column != 'timestamp':
                column = parameter_service.get_parameter_by_id(column)
            columns.append(column)
        df.columns = columns
        return align_time_series_data(df)

    except Exception as e:
        raise Exception(f"Ошибка подготовки данных: {str(e)}")


def align_time_series_data(df: pd.DataFrame) -> pd.DataFrame:
    """Выравнивание временных рядов по общим временным меткам"""
    try:
        analysis_df = df

        analysis_df = analysis_df.dropna(how='all')

        for param in analysis_df.columns:
            analysis_df[param] = analysis_df[param].interpolate(method='linear')

        analysis_df = analysis_df.dropna()

        return analysis_df

    except Exception as e:
        raise Exception(f"Ошибка выравнивания временных рядов: {str(e)}")


def filter_non_unique_data(df: pd.DataFrame, tolerance: float = 0.0001) -> pd.DataFrame:
    """
    Удаляет строки, содержащие значения параметров, отличающиеся менее чем на заданный допуск.

    Args:
        df: DataFrame с временными метками и значениями параметров
        tolerance: Допустимая разница между значениями параметров (по умолчанию 0.0001)

    Returns:
        pd.DataFrame: DataFrame с уникальными строками по значениям параметров
    """
    try:
        if len(df) <= 1:
            return df

        param_columns = [col for col in df.columns if col != 'timestamp']

        if not param_columns:
            return df

        sorted_df = df.sort_values('timestamp').reset_index(drop=True)

        differences = sorted_df[param_columns].diff().abs()

        max_differences = differences.max(axis=1)

        keep_mask = [True]

        for i in range(1, len(sorted_df)):
            max_diff = max_differences.iloc[i]
            if pd.isna(max_diff) or max_diff >= tolerance:
                keep_mask.append(True)
            else:
                keep_mask.append(False)

        filtered_df = sorted_df[keep_mask].reset_index(drop=True)
        logging.info(f"Отфильтрованы уникальные данные, количество: {len(filtered_df['timestamp'])}")

        return filtered_df

    except Exception as e:
        raise Exception(f"Ошибка фильтрации не уникальных данных: {str(e)}")


def create_scatter_plot(data: pd.DataFrame) -> Dict[str, go.Figure]:
    """Создание scatter plot с красивым отображением временных меток"""

    # Числовое представление для цветовой шкалы
    time_numeric = data['timestamp'].astype('int64') // 10 ** 9

    # Создаем красивые подписи для цветовой шкалы
    unique_times = data['timestamp'].sort_values()
    tickvals = []  # Числовые значения для позиций на цветовой шкале
    ticktext = []  # Текстовые метки для отображения

    # Берем 5-10 равномерно распределенных временных меток
    n_ticks = min(8, len(unique_times))
    step = max(1, len(unique_times) // n_ticks)

    for idx in range(0, len(unique_times), step):
        time_obj = unique_times.iloc[idx]
        # Получаем числовое значение для этой временной метки
        numeric_value = time_obj.timestamp()
        tickvals.append(numeric_value)
        ticktext.append(time_obj.strftime('%d.%m.%Y %H:%M'))

    # Добавляем последнюю метку если нужно
    if len(unique_times) > 1 and (len(unique_times) - 1) % step != 0:
        time_obj = unique_times.iloc[-1]
        numeric_value = time_obj.timestamp()
        tickvals.append(numeric_value)
        ticktext.append(time_obj.strftime('%d.%m.%Y %H:%M'))

    else:
        time_numeric = data.index
        tickvals = list(range(0, len(data), max(1, len(data) // 8)))
        ticktext = [f"Точка {i}" for i in tickvals]

    param_x = data.columns[1]
    param_y = data.columns[2]

    corr_value = data[[param_x, param_y]].corr().iloc[0, 1]

    fig = go.Figure()

    # Основные точки с цветом по времени
    fig.add_trace(go.Scatter(
        x=data[param_x],
        y=data[param_y],
        mode='markers',
        name='Данные',
        marker=dict(
            size=10,
            opacity=0.7,
            color=time_numeric,
            colorscale='Plasma',
            colorbar=dict(
                title=dict(text='Время', side='right'),
                tickvals=tickvals,  # Используем подготовленные числовые значения
                ticktext=ticktext,  # Используем подготовленные текстовые метки
                x=1.15,
                xpad=30,
                thickness=15,
                len=0.8
            ),
            showscale=True
        ),
        hovertemplate=(
            f'<b>{param_x}</b>: %{{x:.3f}}<br>'
            f'<b>{param_y}</b>: %{{y:.3f}}<br>'
            f'Время: %{{customdata}}<extra></extra>'
        ),
        customdata=data['timestamp'].dt.strftime('%d.%m.%Y %H:%M:%S') if 'timestamp' in data.columns
        else [f"Точка {i}" for i in data.index]
    ))

    # Линия тренда (остается без изменений)
    if len(data) > 1:
        try:
            x_vals = pd.to_numeric(data[param_x], errors='coerce')
            y_vals = pd.to_numeric(data[param_y], errors='coerce')
            valid_mask = ~(x_vals.isna() | y_vals.isna())
            x_valid = x_vals[valid_mask]
            y_valid = y_vals[valid_mask]

            if len(x_valid) > 1 and len(y_valid) > 1:
                z = np.polyfit(x_valid, y_valid, 1)
                p = np.poly1d(z)
                x_trend = np.linspace(x_valid.min(), x_valid.max(), 100)
                y_trend = p(x_trend)

                fig.add_trace(go.Scatter(
                    x=x_trend,
                    y=y_trend,
                    mode='lines',
                    line=dict(color='red', width=3),
                    name=f'Тренд (r={corr_value:.3f})'
                ))
        except Exception as e:
            print(f"Ошибка построения тренда: {e}")

    fig.update_layout(
        title=f'{param_x} vs {param_y} (r={corr_value:.3f})',
        xaxis_title=param_x,
        yaxis_title=param_y,
        width=1000,
        height=600,
        showlegend=True,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        ),
        margin=dict(r=150, l=50, t=80, b=50)
    )

    return fig