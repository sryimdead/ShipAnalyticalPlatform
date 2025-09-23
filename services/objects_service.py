# Сервис для работы с объектами
from typing import (
    Any,
    Dict,
    List,
    Optional,
)


class ObjectsService:
    def __init__(self):
        self.objects_data = {}
        self.parameters = None


    def set_objects_data(self, objects_data: Dict[str, Any]):
        """Установить данные объектов"""
        self.objects_data = objects_data or {}

    def get_companies(self) -> List[Dict[str, Any]]:
        """Получить список всех компаний"""
        return list(self.objects_data.get('companies', {}).values())

    def get_ships(self) -> List[Dict[str, Any]]:
        """Получить список всех кораблей"""
        return list(self.objects_data.get('ships', {}).values())

    def get_company_by_id(self, company_id: str) -> Optional[Dict[str, Any]]:
        """Получить компанию по ID"""
        return self.objects_data.get('companies', {}).get(company_id)

    def get_ship_by_id(self, ship_id: str) -> Optional[Dict[str, Any]]:
        """Получить корабль по ID"""
        return self.objects_data.get('ships', {}).get(ship_id)

    def get_ships_by_company(self, company_id: str) -> List[Dict[str, Any]]:
        """Получить корабли компании"""
        return self.objects_data.get('by_company', {}).get(company_id, [])

    def get_company_by_ship(self, ship_id: str) -> Optional[Dict[str, Any]]:
        """Получить компанию по кораблю"""
        ship = self.get_ship_by_id(ship_id)
        if ship and ship.get('company_id'):
            return self.get_company_by_id(ship['company_id'])
        return None

    def has_data(self) -> bool:
        """Проверить, есть ли данные"""
        return bool(self.objects_data.get('companies'))

    def get_all_data(self) -> Dict[str, Any]:
        """Получить все данные"""
        return self.objects_data

    def get_object_by_id(self, object_id: str) -> Optional[Dict[str, Any]]:
        """Получить объект по ID (корабль)"""
        return self.objects_data.get('ships', {}).get(object_id)


# Глобальный экземпляр сервиса
objects_service = ObjectsService()