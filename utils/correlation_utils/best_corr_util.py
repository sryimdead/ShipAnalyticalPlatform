import logging
from datetime import datetime
from math import isnan

import pandas as pd

from config import Config
from services.api_client import api_client
from utils.base_util import prepare_historical_data


def calc_best_corr(
        object_id: int,
        dt_start: datetime,
        dt_finish: datetime,
        auth_data,
        t_start='00:00:00',
        t_finish='00:00:00',
        utc=10800,
        batch_size=10,
        set_progress=None,
):
    try:
        api_client.set_session_id(auth_data["session_id"])
        logging.info(f"Запрос на параметры для {object_id}")
        params_response = api_client.get(f'{Config.PARAMS_URL.format(object_id=object_id)}')
        set_progress(0)

        if params_response['success']:
            parameters = params_response['data']['result'].get('data', {})
            logging.info(f"Успешный ответ. Число параметров: {len(parameters)}")
            params = {param['id']: param['name'] for param in parameters}
            param_ids = list(params.keys())

            # Разбиваем параметры на батчи по batch_size
            param_batches = [param_ids[i:i + batch_size] for i in range(0, len(param_ids), batch_size)]
            logging.info(f"Разбито на {len(param_batches)} батчей по {batch_size} параметров")

            all_dfs = []
            progress_step = 80 / len(param_batches)
            # Запрашиваем данные для каждого батча
            for i, batch in enumerate(param_batches):
                set_progress((i+1) * progress_step)
                logging.info(f"Запрос батча {i + 1}/{len(param_batches)}: {len(batch)} параметров")

                batch_ids = ','.join(batch)
                params_data_response = api_client.get(f'{Config.PARAM_DATA_URL.format(
                    object_id=object_id,
                    params=batch_ids,
                    dt_start=dt_start.strftime('%Y-%m-%d'),
                    dt_finish=dt_finish.strftime('%Y-%m-%d'),
                    t_start=t_start,
                    t_finish=t_finish,
                    utc=utc
                )}')

                if params_data_response['success']:
                    batch_params = {param_id: params[param_id] for param_id in batch}
                    df_batch = prepare_historical_data(params_data_response, batch_params)

                    if df_batch is not None and len(df_batch) > 0:
                        all_dfs.append(df_batch)
                        logging.info(f"Батч {i + 1}: получено {len(df_batch)} записей")
                    else:
                        logging.warning(f"Батч {i + 1}: нет данных")
                else:
                    logging.warning(
                        f"Ошибка в батче {i + 1}: {params_data_response.get('message', 'Неизвестная ошибка')}")

            # Объединяем все DataFrame
            if not all_dfs:
                raise Exception("Не удалось получить данные ни для одного параметра")

            # Объединяем по timestamp
            merged_df = all_dfs[0]
            for df in all_dfs[1:]:
                merged_df = pd.merge(merged_df, df, on='timestamp', how='outer')

            merged_df = merged_df.sort_values('timestamp').reset_index(drop=True)
            logging.info(f"Объединенный DataFrame: {len(merged_df)} записей, {len(merged_df.columns) - 1} параметров")

            # Вычисляем корреляцию
            all_coefs = {}
            df_for_corr = merged_df.drop('timestamp', axis=1)
            corr_matrix = df_for_corr.corr(method='pearson').round(4)

            # Формируем результаты корреляции
            progress_step = 10 / len(params)
            for i, param1 in enumerate(params):
                set_progress(80 + i * progress_step)
                coefs = {}
                name1 = params[param1]

                # Проверяем, что параметр есть в данных
                if name1 not in df_for_corr.columns:
                    continue

                for param2 in params:
                    name2 = params[param2]

                    # Проверяем, что параметр есть в данных и избегаем дубликатов
                    if (param1 == param2 or param2 in all_coefs or
                            name2 not in df_for_corr.columns):
                        continue

                    coefs[param2] = corr_matrix[name1][name2]

                if coefs:  # Добавляем только если есть корреляции
                    all_coefs[param1] = coefs

            # Формируем итоговые данные
            data = []
            progress_step = 10 / len(all_coefs.keys())
            for i, key1 in enumerate(all_coefs.keys()):
                set_progress(90 + i * progress_step)
                for key2 in all_coefs[key1].keys():
                    cor_value = all_coefs[key1][key2]
                    if not pd.isna(cor_value):
                        data.append({
                            'pair': f'{key1}:{key2}',
                            'cor': cor_value,
                            'used': False,
                        })

            logging.info(f"Вычислено {len(data)} пар корреляций")
            set_progress(100)
            return params, data

        else:
            raise Exception(f"Ошибка загрузки параметров: {params_response.get('message', 'Неизвестная ошибка')}")

    except Exception as e:
        raise Exception(f"Ошибка во время вычисления корреляций: {e}")