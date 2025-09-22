# utils/correlation_util.py
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Tuple, Optional
import plotly.graph_objects as go
import plotly.express as px
from dash import html, dcc, dash_table
import dash_bootstrap_components as dbc

from services.objects_service import objects_service


def create_results_display(report: Dict[str, Any], object_id: str,
                           selected_params: List[str], data: pd.DataFrame) -> html.Div:
    """Создание отображения результатов с дополнительной статистикой"""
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

    object_name = objects_service.get_object_by_id(object_id).get('name')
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
        dcc.Graph(figure=heatmap_fig),
        dbc.Button(
            "Скачать данные",
            id="download-correlation-btn",
            color="secondary",
            className="mt-2",
            size="sm"
        ),
        dcc.Download(id="download-correlation")
    ])

def calculate_correlation_matrix(data: pd.DataFrame, method: str = 'pearson') -> pd.DataFrame:
    """Расчет матрицы корреляции"""
    try:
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
        raise Exception(f"Ошибка расчета корреляции: {str(e)}")


def create_correlation_heatmap(corr_matrix: pd.DataFrame) -> go.Figure:
    """Создание тепловой карты корреляции"""
    # Создаем аннотации для значений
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
        width=700,
        height=600,
        annotations=annotations
    )

    return fig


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
                                selected_params: List[str]) -> Dict[str, Any]:
    """Генерация отчета по корреляции"""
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


def calculate_descriptive_statistics(data: pd.DataFrame, selected_params: List[str]) -> pd.DataFrame:
    """Расчет описательной статистики"""
    stats = data[selected_params].describe().round(3)
    return stats


def create_scatter_plots(data: pd.DataFrame, selected_params: List[str]) -> Dict[str, go.Figure]:
    """Создание scatter plot с красивым отображением временных меток"""
    scatter_plots = {}

    # Подготовка временных данных
    if 'timestamp' in data.columns:
        # Конвертируем в datetime если это еще не сделано
        if not pd.api.types.is_datetime64_any_dtype(data['timestamp']):
            data['timestamp'] = pd.to_datetime(data['timestamp'])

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

    for i in range(len(selected_params)):
        for j in range(i + 1, len(selected_params)):
            param_x = selected_params[i]
            param_y = selected_params[j]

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

            key = f"{param_x}_vs_{param_y}"
            scatter_plots[key] = fig

    return scatter_plots


def create_scatter_tabs(data: pd.DataFrame, selected_params: List[str]) -> dbc.Tabs:
    """Создание вкладок с scatter plot"""
    scatter_plots = create_scatter_plots(data, selected_params)

    tabs = []
    for key, fig in scatter_plots.items():
        param_x, param_y = key.split('_vs_')
        tab = dbc.Tab(
            label=f"{param_x} vs {param_y}",
            tab_id=f"scatter-tab-{key}",
            children=[
                dcc.Graph(
                    figure=fig,
                    config={'displayModeBar': True}
                )
            ]
        )
        tabs.append(tab)

    return dbc.Tabs(
        tabs,
        id="scatter-tabs",
        active_tab=tabs[0].tab_id if tabs else None,
        className="mb-4"
    )

def create_statistics_table(data: pd.DataFrame, selected_params: List[str]) -> dbc.Table:
    """Создание таблицы с описательной статистикой"""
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

    return dbc.Table(header + body, bordered=True, striped=True, hover=True)


def create_correlation_list(correlations: List[Dict]) -> html.Ul:
    """Создание списка корреляций"""
    if not correlations:
        return html.P("Нет корреляций в этой категории")

    items = []
    for corr in correlations:
        items.append(html.Li(
            f"{corr['param1']} - {corr['param2']}: {corr['correlation']:.3f}"
        ))

    return html.Ul(items)