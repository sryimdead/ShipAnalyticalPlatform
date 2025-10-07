# Базовый клиент для работы с API
import json
import logging
from datetime import datetime
from typing import (
    Any,
    Dict,
    Optional,
)

import requests


class APIClient:
    def __init__(self, base_url: str = ""):
        self.base_url = base_url
        self.session = requests.Session()
        self.timeout = 10
        self.session_id = None  # Храним session_id

    def set_session_id(self, session_id: str):
        """Установить session_id для всех запросов"""
        self.session_id = session_id

    def _make_request(self, method: str, endpoint: str, **kwargs) -> Dict[str, Any]:
        """Базовый метод для выполнения запросов"""
        url = f"{self.base_url}{endpoint}"

        headers = kwargs.get('headers', {})

        # if self.session_id:
        #     headers['X-Session-ID'] = self.session_id
        kwargs['headers'] = headers

        try:
            logging.info(f"Попытка запроса {method} к {url}")
            response = self.session.request(
                method=method,
                url=url,
                timeout=self.timeout,
                **kwargs
            )

            # Пробуем распарсить JSON ответ
            try:
                response_data = response.json()
            except json.JSONDecodeError:
                response_data = response.text

            # Проверяем статус ответа
            if 200 <= response.status_code < 300:
                logging.info("Успешный ответ от API.")
                return {
                    'success': True,
                    'data': response_data,
                    'status_code': response.status_code
                }
            else:
                logging.critical(f"Неуспешный ответ {response.status_code} к запросу {method} на {url}")
                return {
                    'success': False,
                    'message': f'HTTP Error {response.status_code}',
                    'data': response_data,
                    'status_code': response.status_code
                }

        except requests.exceptions.RequestException as e:
            logging.critical(f"Ошибка во время выполнения запроса {method} к {url}: {e}")
            return {
                'success': False,
                'message': str(e),
                'status_code': getattr(e.response, 'status_code', None) if hasattr(e, 'response') else None
            }


class AuthAPIClient(APIClient):
    def login(self, username: str, password: str) -> Dict[str, Any]:
        """Авторизация пользователя"""
        form_data = {
            "username": f"{username}",
            "password": f"{password}"
        }

        result = self._make_request(
            'POST',
            '',  # Добавляем endpoint
            data=json.dumps(form_data),
            headers={
                'Content-Type': 'application/json',
                'Accept': 'application/json'
            }
        )

        # Если авторизация успешна, сохраняем session_id из ответа
        if result['success'] and 'session' in result.get('data', {}):
            session_data = result['data'].get('session', {})
            self.set_session_id(session_data.get('id'))

        return result


class SearchAPIClient(APIClient):
    def search_objects(self) -> Dict[str, Any]:
        """Поиск объектов с передачей session_id в заголовках"""
        return self._make_request(
            'GET',
            '',  # Endpoint для поиска
            headers={
                'Accept': 'application/json',
                'Cookie': f'session={self.session_id};',
            }
        )

class ParamsAPIClient(APIClient):
    def get_object_parameters(self) -> Dict[str, Any]:
        """Получение параметров конкретного объекта"""
        return self._make_request(
            'GET',
            '',
            headers={
                'Accept': 'application/json',
                'Cookie': f'session={self.session_id};',
            }
        )

class ParameterDataAPIClient(APIClient):
    def get_object_historical_data(self) -> Dict[str, Any]:
        """Получение исторических данных объекта по параметрам и датам"""

        return self._make_request(
            'GET',
            '',
            headers={
                'Accept': 'application/json',
                'Cookie': f'session={self.session_id};',
            }
        )