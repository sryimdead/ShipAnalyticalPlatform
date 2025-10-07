import logging
import multiprocessing as mp
from logging import StreamHandler
from logging.handlers import QueueHandler, QueueListener, RotatingFileHandler


class Logger:
    """
    Класс для логирования
    """
    def __init__(self):
        self.queue = mp.Queue()
        self.datefmt = "%Y-%m-%d %H:%M:%S "

        queue_handler = QueueHandler(self.queue)

        handlers = self.__setup()
        self.listener = QueueListener(self.queue, *handlers, respect_handler_level=True)

        self.logger = logging.getLogger()
        self.logger.setLevel(logging.INFO)
        self.logger.addHandler(queue_handler)
        self.logger.propagate = True

    def __setup(self):
        info_handler = RotatingFileHandler(filename="/opt/dots/logs/dots-sap/info.log",
                                            maxBytes=1024 * 1024,
                                            encoding='utf8',
                                            backupCount=10)
        info_formatter = logging.Formatter("~~~~~~~~~~\n%(asctime)s\n%(message)s ", datefmt=self.datefmt)
        info_handler.setFormatter(info_formatter)
        info_handler.setLevel(logging.INFO)

        error_handler = RotatingFileHandler(filename="/opt/dots/logs/dots-sap/error.log",
                                            maxBytes=1024 * 1024,
                                            encoding='utf8',
                                            backupCount=10)
        error_formatter = logging.Formatter("~~~~~~~~~~\n%(asctime)s\n%(message)s ", datefmt=self.datefmt)
        error_handler.setFormatter(error_formatter)
        error_handler.setLevel(logging.ERROR)

        critical_handler = RotatingFileHandler(filename="/opt/dots/logs/dots-sap/critical.log",
                                               maxBytes=1024 * 1024,
                                               encoding='utf8',
                                               backupCount=10)
        critical_formatter = logging.Formatter("~~~~~~~~~~\n%(asctime)s\n%(message)s ", datefmt=self.datefmt)
        critical_handler.setFormatter(critical_formatter)
        critical_handler.setLevel(logging.CRITICAL)

        return [info_handler, error_handler, critical_handler]

    def __enter__(self):
        self.listener.start()
        return self.logger

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.listener.stop()