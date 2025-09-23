# Сервис для работы с аутентификацией
from typing import Any, Dict

from config import Config

from .api_client import AuthAPIClient


class AuthService:
    def __init__(self):
        self.api_client = AuthAPIClient(f"{Config.BASE_URL}{Config.AUTH_URL}")

    def authenticate(self, username: str, password: str) -> Dict[str, Any]:
        """Аутентификация пользователя"""
        result = self.api_client.login(username, password)

        if result['success']:
            # Получаем session_id из клиента
            session_id = result['data']['result']['session']['id']
            return {
                'success': True,
                'session_id': session_id,
                'message': 'Успешная авторизация'
            }

        return result