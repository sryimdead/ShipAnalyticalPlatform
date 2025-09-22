# Callback для поиска объектов
import pandas as pd
from dash import Input, Output, State, no_update, html, dash_table, callback_context
import dash_bootstrap_components as dbc
from services.api_client import SearchAPIClient
from config import Config
from services.objects_service import objects_service


def register_search_callbacks(app):
    @app.callback(
        [Output('objects-results', 'children'),
         Output('objects-loading', 'children')],
        Input('url', 'pathname'),
        State('global-objects-store', 'data'),
    )
    def handle_objects_display(pathname, objects_data):
        # Показываем объекты только на странице /objects
        if pathname == '/objects':
            if objects_data and objects_service.has_data():
                # Показываем загруженные объекты
                table = create_objects_table(objects_data)
                return table, ""
            else:
                # Если объекты еще не загружены
                return dbc.Alert("Объекты еще не загружены. Вернитесь на главную страницу.", color="warning"), ""

        return no_update, no_update

    @app.callback(
        Output('global-objects-store', 'data'),
        Input('auth-session-store', 'data'),
        State('global-objects-store', 'data'),
        prevent_initial_call=True
    )
    def load_objects_on_auth(auth_data, existing_objects):
        # Загружаем объекты один раз при авторизации
        if auth_data and auth_data.get('session_id') and not existing_objects:
            return load_objects_data(auth_data)

        return no_update


def load_objects_data(auth_data):
    """Загрузка данных объектов один раз после авторизации"""
    if not auth_data or not auth_data.get('session_id'):
        return no_update

    # Если объекты уже загружены в сервис - возвращаем их
    if objects_service.has_data():
        return objects_service.get_all_data()

    try:
        # Создаем клиент для поиска
        search_client = SearchAPIClient(f"{Config.BASE_URL}{Config.SEARCH_URL}")
        search_client.set_session_id(auth_data['session_id'])

        # Выполняем поиск
        result = search_client.search_objects()

        if result['success']:
            data = result['data']['result'].get('data', {})
            objects_data = process_objects_data(data)

            # Сохраняем в глобальный сервис
            objects_service.set_objects_data(objects_data)

            return objects_data
        else:
            print(f"Ошибка получения данных: {result.get('message', 'Неизвестная ошибка')}")
            return no_update

    except Exception as e:
        print(f"Ошибка загрузки: {str(e)}")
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

        # Сохраняем компании
        if company_id not in objects_dict['companies']:
            objects_dict['companies'][company_id] = {
                'id': company_id,
                'name': company_name,
                'ships': []
            }

        # Сохраняем корабли
        ship_data = {
            'id': ship_id,
            'name': ship_name,
            'company_id': company_id,
            'company_name': company_name,
            'raw_data': obj
        }
        objects_dict['ships'][ship_id] = ship_data

        # Группировка по компаниям
        if company_id not in objects_dict['by_company']:
            objects_dict['by_company'][company_id] = []
        objects_dict['by_company'][company_id].append(ship_data)

        # Группировка по кораблям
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
            'Корабли': ', '.join(ship_names),
            'Количество кораблей': len(ships)
        })

    df = pd.DataFrame(rows)

    table = dash_table.DataTable(
        data=df.to_dict('records'),
        columns=[
            {'name': 'Компания', 'id': 'Компания', 'type': 'text'},
            {'name': 'Корабли', 'id': 'Корабли', 'type': 'text'},
            {'name': 'Количество кораблей', 'id': 'Количество кораблей', 'type': 'numeric'}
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