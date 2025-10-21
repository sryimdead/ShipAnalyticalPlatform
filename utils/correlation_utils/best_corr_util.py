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
        t_start = '00:00:00',
        t_finish = '00:00:00',
        utc=10800
):
    try:
        api_client.set_session_id(auth_data["session_id"])
        logging.info(f"Запрос на параметры для {object_id}")
        params_response = api_client.get(f'{Config.PARAMS_URL.format(object_id=object_id)}')
        if params_response['success']:
            parameters = params_response['data']['result'].get('data', {})
            logging.info(f"Успешный ответ. Число параметров: {len(parameters)}")
            params = {param['id'] : param['name'] for param in parameters}
            ids = ','.join(list(params.keys()))
            logging.info(f"Запрос на данные параметров для {object_id}")
            params_data_response = api_client.get(f'{Config.PARAM_DATA_URL.format(
                object_id=object_id,
                params=ids,
                dt_start=dt_start.strftime('%Y-%m-%d'),
                dt_finish=dt_finish.strftime('%Y-%m-%d'),
                t_start=t_start,
                t_finish=t_finish,
                utc=utc
            )}')
            if params_data_response['success']:
                all_coefs = {}
                dframe = prepare_historical_data(params_data_response, params)
                logging.info(f'Успешный ответ. Число записей: {len(dframe['timestamp'])}')
                del dframe['timestamp']
                corr_matrix = dframe.corr(method='pearson').round(4)

                for param1 in params:
                    coefs = {}
                    name1 = params[param1]
                    for param2 in params:
                        name2 = params[param2]

                        if param1 == param2 or param2 in all_coefs:
                            continue
                        coefs[param2] = corr_matrix[name1][name2]

                    all_coefs[param1] = coefs

                data = []
                for key1 in all_coefs.keys():
                    for key2 in all_coefs[key1].keys():
                        if not isnan(all_coefs[key1][key2]):
                            data.append({
                                'pair': f'{key1}:{key2}',
                                'cor': all_coefs[key1][key2],
                                'used': False,
                            })

                # coefs_df = pd.DataFrame(data)
                # df_clean = coefs_df.dropna(subset=['cor'])

                return params, data


            else:
                raise Exception(f"Ошибка загрузки данных параметров: {params_data_response.get('message', 'Неизвестная ошибка')}")

        else:
            raise Exception(f"Ошибка загрузки параметров: {params_response.get('message', 'Неизвестная ошибка')}")

    except Exception as e:
        raise Exception(f"Ошибка во время вычисления корреляций: {e}")