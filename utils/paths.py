import os

# Diretório raiz do projeto (um nível acima de utils/)
ROOT_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), '..')
)

DATA_DIR    = os.path.join(ROOT_DIR, 'data')
LOG_FILE    = os.path.join(DATA_DIR, 'holmes.log')
DB_PATH     = os.path.join(DATA_DIR, 'holmes.db')
CACHE_PATH  = os.path.join(DATA_DIR, 'cache.json')
EXPORTS_DIR = os.path.join(DATA_DIR, 'exports')
CONFIG_PATH = os.path.join(ROOT_DIR, 'config.json')

# Garante que os diretórios de dados existem
os.makedirs(DATA_DIR,    exist_ok=True)
os.makedirs(EXPORTS_DIR, exist_ok=True)
