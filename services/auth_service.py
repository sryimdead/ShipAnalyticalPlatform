# Сервис для работы с аутентификацией
import logging
from typing import Any, Dict

from config import Config

from services.api_client import api_client


class AuthService:
    def __init__(self):
        self.api_client = api_client

    def authenticate(self, username: str, password: str) -> Dict[str, Any]:
        """Аутентификация пользователя"""
        result = self.api_client.post(username, password, Config.AUTH_URL)

        if result['success']:
            logging.info("Успешная авторизация")
            # Получаем session_id из клиента
            session_id = result['data']['result']['session']['id']
            return {
                'success': True,
                'session_id': session_id,
                'message': 'Успешная авторизация'
            }

        logging.critical(f"Ошибка авторизации {username}, {password}")
        return result