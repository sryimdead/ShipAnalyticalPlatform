from typing import (
    Any,
    Dict,
    List,
    Optional,
)

import pandas as pd

from services.parameter_service import parameter_service


def prepare_historical_data(api_response: Dict[str, Any]) -> Optional[pd.DataFrame]:
    """Подготовка данных из API ответа в DataFrame"""
    try:
        data = api_response.get('data', {}).get('result', {})

        if not data:
            raise ValueError("Нет данных в ответе API")

        # Создаем словарь для хранения данных по каждому параметру
        param_data = {}

        for param_id, param_info in data.items():
            if len(param_info['data']) > 0:
                # Извлекаем временные метки и значения
                timestamps = []
                values = []

                for item in param_info['data']:
                    if len(item) > 0:
                        timestamps.append(int(item[0] / 1000))  # timestamp
                        values.append(item[1])
                    else:
                        continue

                # Сохраняем данные параметра
                param_data[param_id] = {
                    'timestamps': timestamps,
                    'values': values
                }

            else:
                return None

        if not param_data:
            raise ValueError("Нет корректных данных параметров")

        # Находим общие временные метки (пересечение всех временных рядов)
        all_timestamps = set()
        for param_id, data_dict in param_data.items():
            all_timestamps.update(data_dict['timestamps'])

        # Сортируем временные метки
        sorted_timestamps = sorted(all_timestamps)

        # Создаем DataFrame с общими временными метками
        df = pd.DataFrame({'timestamp': sorted_timestamps})

        # Добавляем данные каждого параметра
        for param_id, data_dict in param_data.items():
            # Создаем временный DataFrame для этого параметра
            param_df = pd.DataFrame({
                'timestamp': data_dict['timestamps'],
                param_id: data_dict['values']
            })

            # Объединяем с основным DataFrame
            df = pd.merge(df, param_df, on='timestamp', how='left')

        # Преобразуем timestamp в datetime если это строки
        if pd.api.types.is_integer_dtype(df['timestamp']):
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='s')

        # Сортируем по времени
        df = df.sort_values('timestamp').reset_index(drop=True)
        columns = []
        for column in df.columns:
            if column != 'timestamp':
                column = parameter_service.get_parameter_by_id(column)
            columns.append(column)
        df.columns = columns
        return align_time_series_data(df)

    except Exception as e:
        raise Exception(f"Ошибка подготовки данных: {str(e)}")


def align_time_series_data(df: pd.DataFrame) -> pd.DataFrame:
    """Выравнивание временных рядов по общим временным меткам"""
    try:
        # Оставляем только нужные параметры
        analysis_df = df

        # Удаляем строки где все параметры NaN
        analysis_df = analysis_df.dropna(how='all')

        # Для каждого параметра интерполируем пропущенные значения
        for param in analysis_df.columns:
            # Линейная интерполяция для числовых значений
            analysis_df[param] = analysis_df[param].interpolate(method='linear')

        # Удаляем оставшиеся NaN значения
        analysis_df = analysis_df.dropna()

        return analysis_df

    except Exception as e:
        raise Exception(f"Ошибка выравнивания временных рядов: {str(e)}")