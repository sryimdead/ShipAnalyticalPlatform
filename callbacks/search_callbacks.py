# Callback для поиска объектов
import logging

import pandas as pd
import dash_bootstrap_components as dbc
from dash import (
    Input,
    State,
    Output,
    html,
    no_update,
    dash_table,
    callback_context,
)

from config import Config
from services.api_client import SearchAPIClient
from services.objects_service import objects_service


def register_search_callbacks(app):
    """
    Регистрация коллбэков для поиска доступных объектов в системе
    Args:
        app: экземпляр приложения
    """
    @app.callback(
        [Output('objects-results', 'children'),
         Output('objects-loading', 'children')],
        Input('url', 'pathname'),
        State('global-objects-store', 'data'),
        State('auth-session-store', 'data'),
    )
    def handle_objects_display(pathname, objects_data, auth_data):
        """
        Коллбэк для отображения страницы списка объектов
        Args:
            pathname: адрес страницы
            objects_data: данные объектов
            auth_data: инфо о сессии
        """
        if not objects_data or not objects_service.has_data():
            logging.info("Нет объектов при открытии страницы, поиск")
            objects_data = load_objects_data(auth_data)

        if pathname == '/objects':
            logging.info(f"Построение таблицы, сессия: {auth_data.get('session_id')}, количество найденных объектов: {len(objects_data)}")
            table = create_objects_table(objects_data)
            return table, ""

        return no_update, no_update

    @app.callback(
        Output('global-objects-store', 'data'),
        Input('auth-session-store', 'data'),
        State('global-objects-store', 'data'),
        prevent_initial_call=True
    )
    def load_objects_on_auth(auth_data, existing_objects):

        if auth_data and auth_data.get('session_id') and not existing_objects:
            logging.info(f"Новая сессия: {auth_data.get('session_id')}, поиск объектов")
            return load_objects_data(auth_data)

        return no_update


def load_objects_data(auth_data):
    """Загрузка данных объектов один раз после авторизации"""
    if not auth_data or not auth_data.get('session_id'):
        logging.critical("Попытка загрузки объектов без авторизации")
        return no_update

    if objects_service.has_data():
        logging.info("Объекты уже были загружены, вывожу")
        return objects_service.get_all_data()

    try:
        search_client = SearchAPIClient(f"{Config.BASE_URL}{Config.SEARCH_URL}")
        search_client.set_session_id(auth_data['session_id'])

        result = search_client.search_objects()
        logging.info("Начат поиск объектов")

        if result['success']:
            data = result['data']['result'].get('data', {})
            objects_data = process_objects_data(data)

            logging.info(f"Объекты найдены. Количество: {len(objects_data['ships'])}")

            objects_service.set_objects_data(objects_data)

            return objects_data
        else:
            logging.critical(f"Ошибка получения данных: {result.get('message', 'Неизвестная ошибка')}")
            return no_update

    except Exception as e:
        logging.critical(f"Ошибка при загрузке объектов: {str(e)}")
        return no_update


def process_objects_data(data):
    """Обработка данных объектов в удобный формат"""
    objects_dict = {
        'companies': {},
        'ships': {},
        'by_company': {},
        'by_ship': {}
    }

    for obj in data:
        company_id = obj.get('company_id')
        company_name = obj.get('company_cbx', 'Неизвестная компания')
        ship_id = obj.get('id')
        ship_name = obj.get('name', 'Неизвестное судно')

        if company_id not in objects_dict['companies']:
            objects_dict['companies'][company_id] = {
                'id': company_id,
                'name': company_name,
                'ships': []
            }

        ship_data = {
            'id': ship_id,
            'name': ship_name,
            'company_id': company_id,
            'company_name': company_name,
            'raw_data': obj
        }
        objects_dict['ships'][ship_id] = ship_data

        if company_id not in objects_dict['by_company']:
            objects_dict['by_company'][company_id] = []
        objects_dict['by_company'][company_id].append(ship_data)

        objects_dict['by_ship'][ship_id] = ship_data

    return objects_dict


def create_objects_table(objects_data):
    """Создание таблицы для отображения объектов"""
    companies = objects_data.get('by_company', {})

    if not companies:
        return dbc.Alert("Нет данных для отображения", color="warning")

    rows = []
    for company_id, ships in companies.items():
        company_info = objects_data['companies'].get(company_id, {})
        company_name = company_info.get('name', 'Неизвестно')

        ship_names = [f"{ship['name']} ({ship['id']})" for ship in ships]

        rows.append({
            'Компания': f"{company_name} ({company_id})",
            'Объекты': ', '.join(ship_names),
            'Количество': len(ships)
        })

    df = pd.DataFrame(rows)

    table = dash_table.DataTable(
        data=df.to_dict('records'),
        columns=[
            {'name': 'Компания', 'id': 'Компания', 'type': 'text'},
            {'name': 'Объекты', 'id': 'Объекты', 'type': 'text'},
            {'name': 'Количество', 'id': 'Количество', 'type': 'numeric'}
        ],
        style_cell={
            'textAlign': 'left',
            'padding': '10px',
            'fontFamily': 'Arial, sans-serif',
            'fontSize': '14px',
            'whiteSpace': 'normal',
            'height': 'auto'
        },
        style_header={
            'backgroundColor': '#f8f9fa',
            'fontWeight': 'bold',
            'border': '1px solid #dee2e6'
        },
        style_data={
            'border': '1px solid #dee2e6'
        },
        style_data_conditional=[
            {
                'if': {'row_index': 'odd'},
                'backgroundColor': '#f8f9fa'
            }
        ],
        page_size=10,
        sort_action='native',
        filter_action='native',
        editable=False,
        row_selectable=False,
        style_table={
            'overflowX': 'auto',
            'border': '1px solid #dee2e6',
            'borderRadius': '5px'
        }
    )

    return html.Div([
        dbc.Alert("Данные загружены успешно!", color="success", className="mb-3"),
        html.H4("Список компаний и объектов", className="text-center mb-4"),
        table,
        html.P(f"Всего компаний: {len(df)}", className="text-muted mt-3")
    ])
