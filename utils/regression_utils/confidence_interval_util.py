import numpy as np
from scipy import stats
import plotly.graph_objects as go
import dash_bootstrap_components as dbc
from dash import (
    dcc,
    html,
    dash_table,
)

from config import Config
from utils.base_util import prepare_historical_data, filter_non_unique_data
from services.api_client import ParameterDataAPIClient
from services.parameter_service import parameter_service
from utils.regression_utils.find_optimal_model import find_optimal_model


def calc_confidence_interval(
        object_id,
        selected_params,
        dt_start,
        dt_finish,
        confidence,
        auth_data
):
    parameters_data = ParameterDataAPIClient(f"{Config.BASE_URL}{Config.DATA_URL.format(
        object_id=object_id,
        params=','.join(selected_params),
        dt_start=dt_start.strftime("%Y-%m-%d"),
        dt_finish=dt_finish.strftime("%Y-%m-%d"),
        t_start=dt_start.strftime("%H:%M:%S"),
        t_finish=dt_finish.strftime("%H:%M:%S"),
        utc="10800"
    )}")
    parameters_data.set_session_id(auth_data['session_id'])
    data = []
    result = parameters_data.get_object_historical_data()
    if result['success']:
        param1_data = False
        param2_data = False
        historical_df = prepare_historical_data(result)
        if historical_df is None:
            return dbc.Alert("Данные отсутствуют", color="warning")

        dframe = filter_non_unique_data(historical_df)

        for param_data in dframe[f'{parameter_service.get_parameter_by_id(selected_params[0])}']:
            if param_data != 0:
                param1_data = True
        for param_data in dframe[f'{parameter_service.get_parameter_by_id(selected_params[1])}']:
            if param_data != 0:
                param2_data = True
        if param1_data and param2_data:
            data.append(dframe)


    return create_confidence_plot(data[0], confidence)


def create_confidence_plot(data, confidence):
    if data is None or len(data) < 2:
        return html.Div("Недостаточно данных для построения графика")

    # Получаем названия параметров (исключая timestamp)
    params = [col for col in data.columns if col != 'timestamp']
    if len(params) < 2:
        return html.Div("Необходимо как минимум два параметра для анализа")

    x_param, y_param = params[0], params[1]

    # Удаляем строки с пропущенными значениями
    clean_data = data.dropna(subset=[x_param, y_param])

    if len(clean_data) < 2:
        return html.Div("Недостаточно данных после очистки от пропущенных значений")

    x = clean_data[x_param].values.reshape(-1, 1)
    y = clean_data[y_param].values

    best_model_name, best_model, x_plot, y_plot = find_optimal_model(x, y)

    x_sorted = np.sort(x)
    y_pred = best_model.predict(x_sorted.reshape(-1, 1))

    y_fitted = best_model.predict(x.reshape(-1, 1))

    x_min, x_max = np.min(x), np.max(x)
    x_extended = np.linspace(x_min, x_max, 200)
    y_pred_extended = best_model.predict(x_extended.reshape(-1, 1))

    residuals = y - y_fitted
    mse = np.mean(residuals ** 2)
    std_error = np.sqrt(mse)
    alpha = 1 - confidence / 100
    t_value = stats.t.ppf(1 - alpha / 2, len(x) - best_model.named_steps['linear'].coef_.shape[0] if hasattr(best_model, 'named_steps') else len(x) - 1)

    margin_of_error = t_value * std_error

    in_interval = []
    for i, (x_val, y_val) in enumerate(zip(clean_data[x_param], clean_data[y_param])):
        idx = np.argmin(np.abs(x_sorted.flatten() - x_val))
        pred_y = y_pred[idx]
        if pred_y - margin_of_error <= y_val <= pred_y + margin_of_error:
            in_interval.append(True)
        else:
            in_interval.append(False)

    fig = go.Figure()

    outlier_mask = ~np.array(in_interval)
    if np.any(outlier_mask):
        fig.add_trace(go.Scatter(
            x=clean_data[x_param][outlier_mask],
            y=clean_data[y_param][outlier_mask],
            mode='markers',
            name='Выбросы',
            marker=dict(color='red', size=8, opacity=0.7),
            hovertemplate=f'{x_param}: %{{x}}<br>{y_param}: %{{y}}<extra></extra>'
        ))

    inlier_mask = np.array(in_interval)
    if np.any(inlier_mask):
        fig.add_trace(go.Scatter(
            x=clean_data[x_param][inlier_mask],
            y=clean_data[y_param][inlier_mask],
            mode='markers',
            name='В интервале',
            marker=dict(color='blue', size=8, opacity=0.7),
            hovertemplate=f'{x_param}: %{{x}}<br>{y_param}: %{{y}}<extra></extra>'
        ))


    y_upper_extended = y_pred_extended + margin_of_error
    y_lower_extended = y_pred_extended - margin_of_error

    fig.add_trace(go.Scatter(
        x=np.concatenate([x_extended, x_extended[::-1]]),
        y=np.concatenate([y_upper_extended, y_lower_extended[::-1]]),
        fill='toself',
        fillcolor='rgba(0, 100, 80, 0.2)',
        line=dict(color='rgba(255,255,255,0)'),
        name=f'Доверительный интервал ({confidence}%)',
        showlegend=True
    ))

    fig.add_trace(go.Scatter(
        x=x_sorted.flatten(),
        y=y_pred,
        mode='lines',
        name=f'Линия регрессии ({best_model_name})',
        line=dict(color='green', width=3),
        hoverinfo='none'
    ))

    fig.update_layout(
        title=f'Регрессия {y_param} от {x_param} с доверительным интервалом',
        xaxis_title=x_param,
        yaxis_title=y_param,
        hovermode='closest',
        showlegend=True,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        )
    )

    return html.Div([
        html.H4(f"Анализ регрессии {best_model_name}: {y_param} = f({x_param})"),
        html.P(f"Доверительный интервал: {confidence}%"),
        html.Div([
            f"Точек в интервале: {sum(in_interval)} из {len(in_interval)} "
            f"({sum(in_interval) / len(in_interval) * 100:.1f}%)"
        ], style={'margin-bottom': '20px'}),
        dcc.Graph(figure=fig),
        create_confidence_table(clean_data, x_param, y_param, in_interval, y_pred, x_sorted)
    ])


def create_confidence_table(data, x_param, y_param, in_interval, y_pred, x_sorted):
    """
    Создает таблицу с данными о доверительном интервале

    Args:
        data: DataFrame с исходными данными
        x_param: название параметра по оси X
        y_param: название параметра по оси Y
        in_interval: список булевых значений (True/False) попадания в интервал
        y_pred: предсказанные значения регрессионной кривой
        x_sorted: отсортированные значения X для регрессионной кривой

    Returns:
        dash_table.DataTable: таблица с результатами анализа
    """
    if data is None or len(data) == 0:
        return dash_table.DataTable()

    # Создаем копию данных для таблицы
    table_data = data.copy()

    # Добавляем столбец с попаданием в интервал
    table_data['in_interval'] = ['Да' if interval else 'Нет' for interval in in_interval]

    # Вычисляем расстояние до регрессионной кривой
    distances = []
    for i, (x_val, y_val) in enumerate(zip(table_data[x_param], table_data[y_param])):
        # Находим ближайшую точку на кривой регрессии
        idx = np.argmin(np.abs(x_sorted.flatten() - x_val))
        pred_y = y_pred[idx]
        distance = abs(y_val - pred_y)
        distances.append(round(distance, 4))

    table_data['distance_to_curve'] = distances

    columns = [
        {"name": "Timestamp", "id": "timestamp"},
        {"name": f"({x_param}, {y_param})", "id": "param_pair"},
        {"name": "Попадание в интервал", "id": "in_interval"},
        {"name": "Расстояние до кривой", "id": "distance_to_curve"}
    ]

    # Создаем строки данных
    rows = []
    for _, row in table_data.iterrows():
        rows.append({
            "timestamp": row['timestamp'].strftime("%Y-%m-%d %H:%M:%S") if hasattr(row['timestamp'],
                                                                                   'strftime') else str(
                row['timestamp']),
            "param_pair": f"({row[x_param]:.4f}, {row[y_param]:.4f})",
            "in_interval": row['in_interval'],
            "distance_to_curve": row['distance_to_curve']
        })

    return html.Div([
        dash_table.DataTable(
            columns=columns,
            data=rows,
            style_cell={
                'textAlign': 'left',
                'padding': '10px',
                'fontFamily': 'Arial, sans-serif'
            },
            style_header={
                'backgroundColor': 'rgb(230, 230, 230)',
                'fontWeight': 'bold',
                'border': '1px solid black'
            },
            style_data={
                'backgroundColor': 'white',
                'border': '1px solid grey'
            },
            style_data_conditional=[
                {
                    'if': {
                        'filter_query': '{in_interval} = "Нет"',
                        'column_id': 'in_interval'
                    },
                    'backgroundColor': 'rgba(255, 0, 0, 0.1)',
                    'color': 'darkred',
                    'fontWeight': 'bold'
                },
                {
                    'if': {
                        'filter_query': '{in_interval} = "Да"',
                        'column_id': 'in_interval'
                    },
                    'backgroundColor': 'rgba(0, 128, 0, 0.1)',
                    'color': 'darkgreen'
                }
            ],
            page_size=10,
            sort_action="native",
            filter_action="native",
            filter_options={
                "case": "insensitive",
                "placeholder": "Поиск...",
            },
            export_format ="csv",
            style_table={'overflowX': 'auto'}
        ),
        html.Div([
            # html.Hr(style={'margin': '20px 0', 'border': 'none', 'borderTop': '1px solid #ddd'}),
            html.Div([
                html.I(className="fas fa-info-circle", style={'marginRight': '8px', 'color': '#6c757d'}),
                html.H1("Внимание!"),
                html.P('Для поиска в таблице по части строки необходимо в поле поиска столбца ввести contains "текст" и нажать enter'),
                html.P('Например, для поиска данных за июль 2025 года нужно ввести \'contains "2025-07"\' + enter в столбец дат'),
                ], style={'marginTop': '1px', 'marginBottom': '0'})
            ], style={
                'backgroundColor': '#f8f9fa',
                'padding': '15px',
                'borderRadius': '5px',
                'borderLeft': '4px solid #007bff',
                'fontSize': '14px',
                'color': '#495057'
            })
        ], style={'marginTop': '20px'})