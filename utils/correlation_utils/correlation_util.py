# utils/correlation_util.py
import logging
from typing import (
    Any,
    Dict,
    List,
    Tuple,
    Optional, Union,
)

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import dash_bootstrap_components as dbc
from dash import (
    dcc,
    html,
    dash_table,
)

from config import Config
from services.api_client import api_client
from utils.base_util import prepare_historical_data


def calc_correlation(
        object_id,
        params_dict,
        start_date,
        end_date,
        auth_data,
        start_time,
        end_time,
        utc_input,
        method='pearson',
        batch_size=10
):
    try:
        api_client.set_session_id(auth_data['session_id'])

        param_ids = list(params_dict.keys())
        param_names = list(params_dict.values())

        # Если параметров меньше или равно batch_size, делаем один запрос
        if len(param_ids) <= batch_size:
            result = api_client.get(Config.PARAM_DATA_URL.format(
                object_id=object_id,
                params=','.join(param_ids),
                dt_start=start_date,
                dt_finish=end_date,
                t_start=start_time,
                t_finish=end_time,
                utc=utc_input
            ))

            if not result['success']:
                logging.critical("Ошибка при запросе данных параметров")
                error_msg = result.get('message', 'Неизвестная ошибка API')
                error = dbc.Alert(f"Ошибка API: {error_msg}", color="danger")
                return error, None, None

            # Подготавливаем данные
            aligned_df = prepare_historical_data(result, params_dict)

        else:
            # Разбиваем параметры на батчи
            param_batches = [param_ids[i:i + batch_size] for i in range(0, len(param_ids), batch_size)]
            logging.info(f"Разбито на {len(param_batches)} батчей по {batch_size} параметров")

            all_dfs = []

            # Запрашиваем данные для каждого батча
            for i, batch in enumerate(param_batches):
                logging.info(f"Запрос батча {i + 1}/{len(param_batches)}: {len(batch)} параметров")

                batch_dict = {param_id: params_dict[param_id] for param_id in batch}
                batch_params = ','.join(batch)

                result = api_client.get(Config.PARAM_DATA_URL.format(
                    object_id=object_id,
                    params=batch_params,
                    dt_start=start_date,
                    dt_finish=end_date,
                    t_start=start_time,
                    t_finish=end_time,
                    utc=utc_input
                ))

                if not result['success']:
                    logging.warning(f"Ошибка в батче {i + 1}: {result.get('message', 'Неизвестная ошибка')}")
                    continue

                # Подготавливаем данные для батча
                df_batch = prepare_historical_data(result, batch_dict)

                if df_batch is not None and len(df_batch) > 0:
                    all_dfs.append(df_batch)
                    logging.info(f"Батч {i + 1}: получено {len(df_batch)} записей")
                else:
                    logging.warning(f"Батч {i + 1}: нет данных")

            # Объединяем все DataFrame
            if not all_dfs:
                logging.error("Не удалось получить данные ни для одного батча")
                error = dbc.Alert("Не удалось получить данные параметров", color="warning")
                return error, None, None

            # Объединяем по timestamp
            aligned_df = all_dfs[0]
            for df in all_dfs[1:]:
                aligned_df = pd.merge(aligned_df, df, on='timestamp', how='outer')

            aligned_df = aligned_df.sort_values('timestamp').reset_index(drop=True)
            logging.info(f"Объединенный DataFrame: {len(aligned_df)} записей, {len(aligned_df.columns) - 1} параметров")

        # Проверяем итоговые данные
        if not isinstance(aligned_df, pd.DataFrame):
            logging.error("Данные после подготовки не pd.df")
            error = dbc.Alert("Данные за указанный период отсутствуют", color="warning")
            return error, None, None

        if len(aligned_df['timestamp']) < 2:
            logging.error("Недостаточно данных после подготовки")
            error = dbc.Alert("Недостаточно общих данных точек после выравнивания", color="warning")
            return error, None, None

        # Проверяем, что все запрошенные параметры присутствуют в данных
        available_params = [col for col in aligned_df.columns if col != 'timestamp']
        missing_params = set(param_names) - set(available_params)

        if missing_params:
            logging.warning(f"Отсутствуют данные для параметров: {missing_params}")
            # Используем только доступные параметры
            available_param_names = [name for name in param_names if name in available_params]
            if len(available_param_names) < 2:
                error = dbc.Alert("Недостаточно параметров с данными для вычисления корреляции", color="warning")
                return error, None, None
        else:
            available_param_names = param_names

        logging.info("Вычисление корреляционной матрицы")

        # Рассчитываем матрицу корреляции только для доступных параметров
        corr_matrix = calculate_correlation_matrix(aligned_df[available_param_names], method)

        logging.info("Построение отчета")

        # Генерируем отчет
        date_range_str = f"{start_date} - {end_date}"
        report = generate_correlation_report(corr_matrix, method, len(aligned_df),
                                             date_range_str, available_param_names)

        logging.info("Отображение корреляционной матрицы")
        heatmap_fig = create_correlation_heatmap(corr_matrix)

        # Формируем результаты
        logging.info("Вывод результатов")

        results = create_results_display(report, object_id, available_param_names, aligned_df)
        matrix = create_matrix_display(heatmap_fig)

        return results, matrix, None

    except Exception as e:
        logging.error(f"Ошибка вычисления корреляции: {str(e)}")
        error = dbc.Alert(f"Ошибка вычисления корреляции: {str(e)}", color="danger")
        return error, None, None


def create_results_display(report: Dict[str, Any], object_id: str,
                           selected_params: List[str], data: pd.DataFrame) -> html.Div:
    """Создание отображения результатов с дополнительной статистикой"""
    try:
        strong_positive = report['strong_positive_correlations']
        strong_negative = report['strong_negative_correlations']
        weak_corr = report['weak_correlations']
        # Объединяем сильные корреляции
        all_strong_corr = strong_positive + strong_negative
        # Сортируем по абсолютному значению корреляции
        all_strong_corr_sorted = sorted(all_strong_corr, key=lambda x: abs(x['correlation']), reverse=True)

        strong_corr_items = []
        for corr in all_strong_corr_sorted[:5]:  # Показываем топ-5 сильных корреляций
            strength = "положительная" if corr['correlation'] > 0 else "отрицательная"
            strong_corr_items.append(
                html.Li(f"{corr['param1']} - {corr['param2']}: {corr['correlation']} ({strength})")
            )

        weak_corr_items = []
        for corr in weak_corr[:5]:  # Показываем топ-5 слабых корреляций
            weak_corr_items.append(
                html.Li(f"{corr['param1']} - {corr['param2']}: {corr['correlation']}")
            )

        # Добавляем статистику по корреляциям
        stats = report['summary_stats']

        # Создаем таблицу для статистики корреляций
        correlation_stats_data = [
            {'Статистика': 'Средняя корреляция', 'Значение': stats['mean_correlation']},
            {'Статистика': 'Максимальная корреляция', 'Значение': stats['max_correlation']},
            {'Статистика': 'Минимальная корреляция', 'Значение': stats['min_correlation']},
            {'Статистика': 'Стандартное отклонение', 'Значение': stats['std_correlation']},
            {'Статистика': 'Сильные положительные', 'Значение': len(strong_positive)},
            {'Статистика': 'Сильные отрицательные', 'Значение': len(strong_negative)},
            {'Статистика': 'Слабые корреляции', 'Значение': len(weak_corr)}
        ]

        object_name = object_id
    except Exception as e:
        logging.error(f"Ошибка расчета результатов корреляции: {str(e)}")
        return html.Div()
    return html.Div([
        html.H4("Результаты корреляционного анализа", className="mb-3"),
        dbc.Row([
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader("Общая информация"),
                    dbc.CardBody([
                        html.P(f"Объект: {object_name}"),
                        html.P(f"Параметры: {', '.join(selected_params)}"),
                        html.P(f"Метод: {report['method']}"),
                        html.P(f"Период: {report['date_range']}"),
                        html.P(f"Точек данных: {report['data_points']}"),
                    ])
                ])
            ], md=6),
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader("Сильные корреляции (|r| > 0.7)",
                                   style={'textAlign': 'center', 'background-color': '#cbfcc5'}),
                    dbc.CardBody([
                        html.Ul(strong_corr_items) if strong_corr_items else
                        html.P("Сильные корреляции не обнаружены")
                    ])
                ])
            ], md=6)
        ], className="mb-3"),

        dbc.Row([
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader("Статистика корреляций"),
                    dbc.CardBody([
                        dash_table.DataTable(
                            data=correlation_stats_data,
                            columns=[
                                {'name': 'Статистика', 'id': 'Статистика'},
                                {'name': 'Значение', 'id': 'Значение'}
                            ],
                            style_cell={'textAlign': 'left', 'padding': '5px'},
                            style_header={'backgroundColor': '#f8f9fa', 'fontWeight': 'bold'}
                        )
                    ])
                ])
            ], md=6),
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader("Слабые корреляции (|r| < 0.3)",
                                   style={'textAlign': 'center', 'background-color': '#fab4b4'}),
                    dbc.CardBody([
                        html.Ul(weak_corr_items) if weak_corr_items else
                        html.P("Слабые корреляции не обнаружены")
                    ])
                ])
            ], md=6)
        ], className="mb-3"),

        # Описательная статистика параметров (если доступна)
        html.Hr(),
        html.H5("Описательная статистика параметров"),

        dbc.Card([
            create_statistics_table(data, selected_params)
        ])
    ])

def create_matrix_display(heatmap_fig) -> html.Div:
    """Создание отображения матрицы корреляции"""
    return html.Div([
        html.H5("Матрица корреляции", className="mb-3"),
        dcc.Graph(figure=heatmap_fig)
    ])

def calculate_correlation_matrix(
        data: pd.DataFrame,
        method: str = 'pearson'
) -> pd.DataFrame:
    """Расчет матрицы корреляции"""
    try:
        logging.info("Расчет корреляции")
        # Преобразуем данные в числовой формат
        numeric_data = data.apply(pd.to_numeric, errors='coerce')

        # Удаляем строки с пропущенными значениями
        numeric_data = numeric_data.dropna()

        if len(numeric_data) < 2:
            raise ValueError("Недостаточно данных для расчета корреляции")

        if numeric_data.isna().any().any():
            raise ValueError("В данных присутствуют некорректные значения")

        # Вычисляем матрицу корреляции
        if method == 'pearson':
            corr_matrix = numeric_data.corr(method='pearson')
        elif method == 'spearman':
            corr_matrix = numeric_data.corr(method='spearman')
        elif method == 'kendall':
            corr_matrix = numeric_data.corr(method='kendall')
        else:
            raise ValueError(f"Неизвестный метод корреляции: {method}")

        return corr_matrix.round(4)  # Округляем до 4 знаков

    except Exception as e:
        logging.critical(f"Ошибка при расчете корреляции: {e}")
        raise Exception(f"Ошибка расчета корреляции: {str(e)}")


def create_correlation_heatmap(corr_matrix: pd.DataFrame) -> Optional[go.Figure]:
    """Создание тепловой карты корреляции"""
    # Создаем аннотации для значений
    try:
        annotations = []
        for i, row in enumerate(corr_matrix.values):
            for j, value in enumerate(row):
                if (i == j):
                    text_value = ''
                    font_color = dict(color='white')
                    corr_matrix.values[i][j] = 0
                else:
                    text_value = str(round(value, 3))
                    font_color = dict(color='white' if abs(value) > 0.5 else 'black')
                annotations.append(
                    dict(
                        x=corr_matrix.columns[j],
                        y=corr_matrix.index[i],
                        text=text_value,
                        showarrow=False,
                        font = font_color,
                    )
                )

        fig = go.Figure(data=go.Heatmap(
            z=corr_matrix.values,
            x=corr_matrix.columns,
            y=corr_matrix.index,
            colorscale='RdBu_r',
            zmin=-1,
            zmax=1,
            colorbar=dict(title='Коэффициент корреляции'),
            hoverongaps=False,
            hovertemplate='<b>%{y}</b> - <b>%{x}</b><br>Корреляция: %{z:.3f}<extra></extra>'
        ))

        fig.update_layout(
            title='Матрица корреляции',
            xaxis_title='Параметры',
            yaxis_title='Параметры',
            width=1000,
            height=1000,
            annotations=annotations
        )

        return fig
    except Exception as e:
        logging.error(f"Ошибка во время создания карты корреляции: {str(e)}")
        return None


def create_scatter_matrix(data: pd.DataFrame, selected_params: List[str]) -> go.Figure:
    """Создание матрицы scatter plot только для выбранных параметров"""
    if len(selected_params) > 6:  # Ограничиваем количество параметров для scatter matrix
        params_to_show = selected_params[:6]
    else:
        params_to_show = selected_params

    fig = px.scatter_matrix(data[params_to_show], title='Матрица scatter plot')
    fig.update_layout(width=1500, height=1000)

    fig.update_traces(diagonal_visible=False, marker=dict(size=5, opacity=0.4))

    return fig


def create_time_series_plot(data: pd.DataFrame, selected_params: List[str]) -> go.Figure:
    """Создание графика временных рядов"""
    fig = go.Figure()

    for param in selected_params:
        fig.add_trace(go.Scatter(
            x=data['timestamp'],
            y=data[param],
            name=param,
            mode='lines+markers',
            marker=dict(size=4),
            line=dict(width=1)
        ))

    fig.update_layout(
        title='Временные ряды параметров',
        xaxis_title='Время',
        yaxis_title='Значения',
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        height=400
    )

    return fig


def generate_correlation_report(corr_matrix: pd.DataFrame, method: str,
                                data_points: int, date_range: str,
                                selected_params: List[str]) -> Optional[Dict[str, Any]]:
    """Генерация отчета по корреляции"""
    try:
        report = {
            'method': method,
            'data_points': data_points,
            'date_range': date_range,
            'selected_params': selected_params,
            'matrix': corr_matrix,
            'strong_positive_correlations': [],
            'strong_negative_correlations': [],
            'weak_correlations': [],
            'summary_stats': {}
        }

        # Статистика по матрице корреляции
        report['summary_stats'] = {
            'mean_correlation': round(corr_matrix.values.mean(), 3),
            'max_correlation': round(corr_matrix.values.max(), 3),
            'min_correlation': round(corr_matrix.values.min(), 3),
            'std_correlation': round(corr_matrix.values.std(), 3)
        }

        # Находим сильные положительные корреляции (r > 0.7)
        strong_positive = []
        # Находим сильные отрицательные корреляции (r < -0.7)
        strong_negative = []
        # Находим слабые корреляции (|r| < 0.3)
        weak_corr = []

        for i in range(len(corr_matrix.columns)):
            for j in range(i + 1, len(corr_matrix.columns)):
                corr_value = corr_matrix.iloc[i, j]
                param1 = corr_matrix.columns[i]
                param2 = corr_matrix.columns[j]

                correlation_info = {
                    'param1': param1,
                    'param2': param2,
                    'correlation': round(corr_value, 3)
                }

                if corr_value > 0.7:
                    strong_positive.append(correlation_info)
                elif corr_value < -0.7:
                    strong_negative.append(correlation_info)
                elif abs(corr_value) < 0.3:
                    weak_corr.append(correlation_info)

        report['strong_positive_correlations'] = sorted(strong_positive,
                                                        key=lambda x: x['correlation'],
                                                        reverse=True)
        report['strong_negative_correlations'] = sorted(strong_negative,
                                                        key=lambda x: x['correlation'])
        report['weak_correlations'] = sorted(weak_corr,
                                             key=lambda x: abs(x['correlation']))

        return report
    except Exception as e:
        logging.error(f"Ошибка во время построения отчета по корреляциям: {e}")
        return None


def calculate_descriptive_statistics(data: pd.DataFrame, selected_params: List[str]) -> pd.DataFrame:
    """Расчет описательной статистики"""
    stats = data[selected_params].describe().round(3)
    return stats


def create_statistics_table(data: pd.DataFrame, selected_params: List[str]) -> html.Div:
    """Создание таблицы с описательной статистикой и горизонтальной прокруткой"""
    stats = calculate_descriptive_statistics(data, selected_params)

    # Создаем заголовок таблицы
    header = [html.Thead(html.Tr([html.Th("Статистика")] +
                                 [html.Th(param) for param in selected_params]))]

    # Создаем тело таблицы
    body = [html.Tbody([
        html.Tr([html.Td("Количество")] +
                [html.Td(f"{stats.loc['count', param]:.0f}") for param in selected_params]),
        html.Tr([html.Td("Среднее")] +
                [html.Td(f"{stats.loc['mean', param]:.3f}") for param in selected_params]),
        html.Tr([html.Td("Стандартное отклонение")] +
                [html.Td(f"{stats.loc['std', param]:.3f}") for param in selected_params]),
        html.Tr([html.Td("Минимум")] +
                [html.Td(f"{stats.loc['min', param]:.3f}") for param in selected_params]),
        html.Tr([html.Td("25% процентиль")] +
                [html.Td(f"{stats.loc['25%', param]:.3f}") for param in selected_params]),
        html.Tr([html.Td("Медиана")] +
                [html.Td(f"{stats.loc['50%', param]:.3f}") for param in selected_params]),
        html.Tr([html.Td("75% процентиль")] +
                [html.Td(f"{stats.loc['75%', param]:.3f}") for param in selected_params]),
        html.Tr([html.Td("Максимум")] +
                [html.Td(f"{stats.loc['max', param]:.3f}") for param in selected_params])
    ])]

    table = dbc.Table(header + body, bordered=True, striped=True, hover=True)

    # Обертываем таблицу в div с прокруткой
    return html.Div(
        table,
        style={
            'overflowX': 'auto',
            'maxWidth': '100%',
            'border': '1px solid #dee2e6',
            'borderRadius': '0.375rem'
        }
    )


def create_correlation_list(correlations: List[Dict]) -> Union[html.P, html.Ul]:
    """Создание списка корреляций"""
    if not correlations:
        return html.P("Нет корреляций в этой категории")

    items = []
    for corr in correlations:
        items.append(html.Li(
            f"{corr['param1']} - {corr['param2']}: {corr['correlation']:.3f}"
        ))

    return html.Ul(items)