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


        handlers = self.__setup()


        self.logger = logging.getLogger()
        self.logger.setLevel(logging.INFO)
        self.logger.propagate = True

    def __setup(self):
        handlers = []
        info_handler = RotatingFileHandler(filename="/opt/dots/logs/dots-sap/info.log",
                                            maxBytes=1024 * 1024,
                                            encoding='utf8',
                                            backupCount=10)
        info_formatter = logging.Formatter("~~~~~~~~~~\n%(asctime)s\n%(message)s ", datefmt=self.datefmt)
        info_handler.setFormatter(info_formatter)
        info_handler.setLevel(logging.INFO)
        handlers.append(info_handler)

        error_handler = RotatingFileHandler(filename="/opt/dots/logs/dots-sap/error.log",
                                            maxBytes=1024 * 1024,
                                            encoding='utf8',
                                            backupCount=10)
        error_formatter = logging.Formatter("~~~~~~~~~~\n%(asctime)s\n%(message)s ", datefmt=self.datefmt)
        error_handler.setFormatter(error_formatter)
        error_handler.setLevel(logging.ERROR)
        handlers.append(error_handler)

        critical_handler = RotatingFileHandler(filename="/opt/dots/logs/dots-sap/critical.log",
                                               maxBytes=1024 * 1024,
                                               encoding='utf8',
                                               backupCount=10)
        critical_formatter = logging.Formatter("~~~~~~~~~~\n%(asctime)s\n%(message)s ", datefmt=self.datefmt)
        critical_handler.setFormatter(critical_formatter)
        critical_handler.setLevel(logging.CRITICAL)
        handlers.append(critical_handler)

        console_handler = StreamHandler()
        console_formatter = logging.Formatter("~~~~~~~~~~\n%(asctime)s\n%(message)s ", datefmt=self.datefmt)
        console_handler.setFormatter(console_formatter)
        console_handler.setLevel(logging.INFO)
        handlers.append(console_handler)

        return handlers

    def __enter__(self):
        return self.logger

    def __exit__(self, exc_type, exc_val, exc_tb):
        pass
        # self.listener.stop()