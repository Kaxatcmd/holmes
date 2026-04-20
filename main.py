import sys
import os

# Garante que o Python encontra os módulos do projeto
sys.path.insert(0, os.path.dirname(__file__))

from ui.app import HolmesApp
from utils.logger import get_logger

logger = get_logger('main')

if __name__ == '__main__':
    logger.info("═══ Holmes iniciado ═══")
    app = HolmesApp()
    app.mainloop()
    logger.info("═══ Holmes encerrado ═══")