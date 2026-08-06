import os
import shutil
from datetime import datetime
from pathlib import Path
from config.settings import logger, BASE_OUTPUT_PATH

class FileManager:
    @staticmethod
    def criar_estrutura_pastas(cliente_nome: str, numero_nf: str) -> Path:
        ano_atual = str(datetime.now().year)
        # Sanitiza o nome do cliente para evitar caracteres proibidos no Windows (\ / : * ? " < > |)
        cliente_sanitizado = "".join(c for c in cliente_nome if c.isalnum() or c in (" ", "_", "-")).strip()

        caminho_final = Path(BASE_OUTPUT_PATH) / ano_atual / cliente_sanitizado / f"NF_{numero_nf}"
        caminho_final.mkdir(parents=True, exist_ok=True)
        return caminho_final

    @staticmethod
    def salvar_arquivo_playwright(download_obj, destino_pasta: Path, novo_nome: str) -> bool:
        try:
            caminho_completo = destino_pasta / novo_nome
            download_obj.save_as(caminho_completo)
            if caminho_completo.exists() and caminho_completo.stat().st_size > 0:
                logger.info(f"Arquivo do navegador salvo com sucesso: {caminho_completo}")
                return True
            return False
        except Exception as e:
            logger.error(f"Falha ao salvar arquivo do navegador {novo_nome}: {e}")
            return False

    @staticmethod
    def salvar_arquivo_binario(conteudo: bytes, destino_pasta: Path, novo_nome: str) -> bool:
        try:
            caminho_completo = destino_pasta / novo_nome
            with open(caminho_completo, "wb") as f:
                f.write(conteudo)
            if caminho_completo.exists() and caminho_completo.stat().st_size > 0:
                logger.info(f"Arquivo binário salvo com sucesso: {caminho_completo}")
                return True
            return False
        except Exception as e:
            logger.error(f"Falha ao salvar arquivo binário {novo_nome}: {e}")
            return False