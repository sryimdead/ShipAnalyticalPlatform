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
        self.parameters_data = parameters_data or {}

    def get_parameter_by_id(self, parameter_id: str) -> Optional[Dict[str, Any]]:
        """Получить параметр по ID"""
        result = next((parameter.get('name') for parameter in self.parameters_data if parameter.get('id') == parameter_id), None)
        return result

parameter_service = ParameterService()