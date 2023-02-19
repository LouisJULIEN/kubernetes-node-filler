import logging


class Logger(logging.getLoggerClass()):
    pass


node_filler_logger = Logger('node_filler')
node_filler_logger.addHandler(logging.StreamHandler())  # to make it work under Pycharm
