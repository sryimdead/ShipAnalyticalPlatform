import logging
from typing import (
    Any,
    Dict,
    Optional,
)


class ParameterService:
    def __init__(self):
        self.parameters_data = {}
        self.parameters = None

    def set_parameters_data(self, parameters_data: Dict[str, Any]):
        """Установить данные объектов"""
        if len(parameters_data) > 0:
            logging.info(f"Параметры сохранены. Количество: {len(parameters_data)}")
            self.parameters_data = parameters_data

    def get_parameter_by_id(self, parameter_id: str) -> Optional[Dict[str, Any]]:
        """Получить параметр по ID"""
        result = next((parameter.get('name') for parameter in self.parameters_data if parameter.get('id') == parameter_id), None)
        return result

parameter_service = ParameterService()