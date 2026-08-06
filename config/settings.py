import os
import logging
from pathlib import Path
from dotenv import load_dotenv

# Carrega as chaves salvas no .env (gerado pela aba de configurações)
load_dotenv(override=True)

# -----------------------------------------
# DIRETÓRIOS E ROTAS PADRÃO
# -----------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
BASE_OUTPUT_PATH = BASE_DIR / "Faturamentos"

# -----------------------------------------
# LOGGING SYSTEM
# -----------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("FiscoreAutomation")

# -----------------------------------------
# CREDENCIAIS BLING V3
# -----------------------------------------
def get_bling_client_id():
    return os.getenv("BLING_CLIENT_ID", "")

def get_bling_client_secret():
    return os.getenv("BLING_CLIENT_SECRET", "")

def get_bling_initial_code():
    return os.getenv("BLING_INITIAL_CODE", "")

# -----------------------------------------
# CREDENCIAIS SICOOB (Antigo Sicredi)
# -----------------------------------------
def get_sicoob_client_id():
    return os.getenv("SICOOB_CLIENT_ID", "")

def get_sicoob_client_secret():
    return os.getenv("SICOOB_CLIENT_SECRET", "")