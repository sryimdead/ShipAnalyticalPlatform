import logging

import diskcache
import dash_bootstrap_components as dbc
from dash import (
    Dash,
    DiskcacheManager,
    dcc,
    html,
)

from callbacks.regression_callbacks.state_regression_callbacks import register_state_regression_callbacks
from config import Config
from components.login_form import create_login_form
from callbacks.auth_callbacks import register_auth_callbacks
from callbacks.layout_callbacks import register_layout_callbacks
from callbacks.search_callbacks import register_search_callbacks
from callbacks.correlation_callbacks import register_correlation_callbacks
from callbacks.regression_callbacks.step_regression_callbacks import register_step_regression_callbacks
from callbacks.regression_callbacks.cloud_regression_callbacks import register_cloud_regression_callbacks
from callbacks.regression_callbacks.confidence_interval_callbacks import (
    register_confidence_interval_callbacks,
)
from logger import Logger

cache = diskcache.Cache("./cache")
background_callback_manager = DiskcacheManager(cache)

app = Dash(
    __name__,
    external_stylesheets=[dbc.themes.BOOTSTRAP],
    suppress_callback_exceptions=True,
    background_callback_manager=background_callback_manager
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s %(levelname)s %(name)s %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

# Получаем логгер Gunicorn
gunicorn_logger = logging.getLogger('gunicorn.error')
app.logger.handlers = gunicorn_logger.handlers
app.logger.setLevel(gunicorn_logger.level)

# Базовый layout с контейнером для контента
app.layout = html.Div([
    dcc.Location(id='url', refresh=False),
    dcc.Store(id='auth-session-store', storage_type='session'),
    dcc.Store(id='global-objects-store', storage_type='memory'),
    dcc.Store(id='parameters-store', storage_type='memory'),
    html.Div(id='page-content', children=create_login_form())
])

register_layout_callbacks(app)
register_auth_callbacks(app)
register_search_callbacks(app)
register_correlation_callbacks(app)
register_step_regression_callbacks(app)
register_cloud_regression_callbacks(app)
register_confidence_interval_callbacks(app)
register_state_regression_callbacks(app)




if __name__ == '__main__':
    with Logger():
        logging.info("Запуск приложения")
        app.run(
            debug=Config.DEBUG,
            port=Config.PORT,
            host=Config.HOST
        )