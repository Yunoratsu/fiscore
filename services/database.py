import sqlite3
import datetime
import logging
import os

logger = logging.getLogger(__name__)

class Database:
    def __init__(self, db_name="automacao.db"):
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.db_path = os.path.join(self.base_dir, db_name)
        self.inicializar_banco()

    def _get_connection(self):
        """Método privado para garantir conexão fácil."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row # Isso permite acessar colunas pelo nome
        return conn

    def inicializar_banco(self):
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS controle_pedidos (
                        pedido_numero TEXT PRIMARY KEY,
                        nosso_numero INTEGER,
                        linha_digitavel TEXT,
                        codigo_barras TEXT,
                        status_emissao TEXT DEFAULT 'PENDENTE',
                        status_pagamento TEXT DEFAULT 'NAO_PAGO',
                        valor_pago REAL DEFAULT 0.0,
                        data_emissao TEXT,
                        data_pagamento TEXT
                    );
                """)
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_nosso_numero ON controle_pedidos(nosso_numero);")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_status_pagamento ON controle_pedidos(status_pagamento);")
            print(f"✅ Banco de dados operacional: {self.db_path}")
        except Exception as e:
            logger.error(f"Erro ao inicializar o banco: {str(e)}")

    def buscar_boletos_pendentes(self):
        """Retorna boletos que estão como 'NAO_PAGO' para realizar a conciliação."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                # Busca apenas o que precisa ser verificado
                cursor.execute("SELECT pedido_numero, nosso_numero FROM controle_pedidos WHERE status_pagamento = 'NAO_PAGO' AND nosso_numero IS NOT NULL")
                rows = cursor.fetchall()
                # Retorna uma lista de dicionários para facilitar o uso no main.py
                return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"Erro ao buscar pendentes: {e}")
            return []

    def boleto_ja_foi_emitido_local(self, pedido_numero) -> bool:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT 1 FROM controle_pedidos WHERE pedido_numero = ? AND status_emissao = 'EMITIDO'",
                           (str(pedido_numero).strip().lstrip('0'),))
            return cursor.fetchone() is not None

    def registrar_boleto_emitido_local(self, pedido_numero, nosso_numero=None, linha_digitavel=None, codigo_barras=None):
        with self._get_connection() as conn:
            data_atual = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            conn.execute("""
                INSERT INTO controle_pedidos (pedido_numero, status_emissao, data_emissao, nosso_numero, linha_digitavel, codigo_barras)
                VALUES (?, 'EMITIDO', ?, ?, ?, ?)
                ON CONFLICT(pedido_numero) DO UPDATE SET 
                status_emissao='EMITIDO', data_emissao=?, nosso_numero=?, linha_digitavel=?, codigo_barras=?
            """, (str(pedido_numero).strip().lstrip('0'), data_atual, nosso_numero, linha_digitavel, codigo_barras,
                  data_atual, nosso_numero, linha_digitavel, codigo_barras))

    def pedido_ja_processado(self, pedido_numero) -> bool:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT 1 FROM controle_pedidos WHERE pedido_numero = ? AND status_pagamento = 'PAGO'",
                           (str(pedido_numero).strip().lstrip('0'),))
            return cursor.fetchone() is not None

    def salvar_pedido_processado(self, pedido_numero, valor_pago):
        with self._get_connection() as conn:
            data_atual = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            conn.execute("""
                INSERT INTO controle_pedidos (pedido_numero, status_pagamento, valor_pago, data_pagamento)
                VALUES (?, 'PAGO', ?, ?)
                ON CONFLICT(pedido_numero) DO UPDATE SET 
                status_pagamento='PAGO', valor_pago=?, data_pagamento=?
            """, (str(pedido_numero).strip().lstrip('0'), valor_pago, data_atual, valor_pago, data_atual))