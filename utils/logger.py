import logging
import os
from datetime import datetime

from utils.paths import LOG_FILE

def get_logger(name: str) -> logging.Logger:
    """
    Cria e devolve um logger configurado.
    Escreve simultaneamente para consola e ficheiro .log
    """
    logger = logging.getLogger(name)

    # Evita duplicar handlers se o logger já existir
    if logger.handlers:
        return logger

    logger.setLevel(logging.DEBUG)

    # Formato da mensagem de log
    formatter = logging.Formatter(
        fmt='[%(asctime)s] [%(levelname)s] [%(name)s] → %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # Handler para a consola
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)

    # Handler para ficheiro
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
    file_handler = logging.FileHandler(LOG_FILE, encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    logger.addHandler(console_handler)
    logger.addHandler(file_handler)

    return logger