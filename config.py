# Конфигурация приложения
import os


class Config:
    # API endpoints
    BASE_URL = "https://old.dots.center"
    AUTH_URL = "/api/v1/user/session"
    SEARCH_URL = "/api/v1/object/object.i_object"
    PARAMS_URL = "/api/v1/object/parameter.vi_parameter?filter={{%22i_object_id%22:%22{object_id}%22}}"
    DATA_URL = "/api/v1/monitoring_object/{object_id}/get_data?params={params}&start={dt_start}%20{t_start}&end={dt_finish}%20{t_finish}&utc_offset={utc}"

    # App settings
    DEBUG = os.environ.get('DEBUG', True)
    PORT = os.environ.get('PORT', 8050)
    HOST = os.environ.get('HOST', '0.0.0.0')

    # Security
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key-change-me')
