# Конфигурация приложения
import os


class Config:
    # API endpoints
    BASE_URL = "https://old.dots.center"
    AUTH_URL = "/api/v1/user/session"
    SEARCH_URL = "/api/v1/object/object.i_object"

    PARAMS_URL = "/api/v1/object/parameter.vi_parameter?filter={{%22i_object_id%22:%22{object_id}%22}}"
    AGGS_URL = "/api/v1/object/aggregator.vi_aggregator?filter={{%22i_object_id%22:%22{object_id}%22}}"
    STATES_URL = "/api/v1/object/state.vi_state?filter={{%22i_object_id%22:%22{object_id}%22}}"

    PARAM_DATA_URL = "/api/v1/monitoring_object/{object_id}/get_data?params={params}&start={dt_start}%20{t_start}&end={dt_finish}%20{t_finish}&utc_offset={utc}"
    AGGS_DATA_URL = "/api/v1/monitoring_object/{object_id}/get_aggregators?aggregators_id={aggs}&start={dt_start}%20{t_start}&end={dt_dinish}%20{t_finish}&utc_offset={utc}"
    STATES_DATA_URL = "/api/v1/monitoring_object/{object_id}/get_states_with_aggregators?states={states}&start={dt_start}%20{t_start}&end={dt_finish}%20{t_finish}&utc_offset={utc}"

    # App settings
    DEBUG = os.environ.get('DEBUG', True)
    PORT = os.environ.get('PORT', 8050)
    HOST = os.environ.get('HOST', '0.0.0.0')
