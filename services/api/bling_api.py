import os
import json
import gzip
import base64
import requests
import datetime
from pathlib import Path
from dotenv import load_dotenv

from config.settings import logger

load_dotenv()


class BlingAPI:
    def __init__(self):
        self.base_url = "https://api.bling.com.br/Api/v3"
        self.token_file = "tokens.json"  # Ficará na raiz do seu projeto

        self.client_id = os.getenv("BLING_CLIENT_ID")
        self.client_secret = os.getenv("BLING_CLIENT_SECRET")
        self.codigo_inicial = os.getenv("BLING_INITIAL_CODE")

        self.access_token = None
        self.refresh_token = None

        if not self.client_id or not self.client_secret:
            raise Exception("Credenciais do Bling não configuradas no .env")

        # Preparação do Header de Autenticação base (exigência do Bling V3)
        auth_string = f"{self.client_id}:{self.client_secret}"
        self.auth_header = base64.b64encode(auth_string.encode('utf-8')).decode('utf-8')

        self.carregar_ou_gerar_tokens()

    def carregar_ou_gerar_tokens(self):
        """Gerencia os tokens. Se não existir, usa o código inicial para gerar o primeiro."""
        if os.path.exists(self.token_file):
            with open(self.token_file, 'r') as f:
                tokens = json.load(f)
                self.access_token = tokens.get('access_token')
                self.refresh_token = tokens.get('refresh_token')
                self.renovar_token()
        elif self.codigo_inicial:
            self.gerar_primeiro_token()
        else:
            raise Exception("Código inicial ausente. Gere no navegador e salve nas configurações do app.")

    def salvar_tokens(self, data):
        self.access_token = data['access_token']
        self.refresh_token = data['refresh_token']
        with open(self.token_file, 'w') as f:
            json.dump({'access_token': self.access_token, 'refresh_token': self.refresh_token}, f)

    def gerar_primeiro_token(self):
        headers = {
            "Authorization": f"Basic {self.auth_header}",
            "Content-Type": "application/x-www-form-urlencoded"
        }
        payload = f"grant_type=authorization_code&code={self.codigo_inicial}"
        response = requests.post(f"{self.base_url}/oauth/token", headers=headers, data=payload)

        if response.status_code == 200:
            self.salvar_tokens(response.json())
        else:
            raise Exception(f"Erro ao gerar token inicial. Gere um código novo na URL. Resposta: {response.text}")

    def renovar_token(self):
        headers = {
            "Authorization": f"Basic {self.auth_header}",
            "Content-Type": "application/x-www-form-urlencoded"
        }
        payload = f"grant_type=refresh_token&refresh_token={self.refresh_token}"
        response = requests.post(f"{self.base_url}/oauth/token", headers=headers, data=payload)

        if response.status_code == 200:
            self.salvar_tokens(response.json())
        else:
            raise Exception(
                "Erro ao renovar token. O token pode ter expirado. Apague o tokens.json e refaça a autorização.")

    def _get_headers(self):
        return {"Authorization": f"Bearer {self.access_token}", "Accept": "application/json"}

    # =========================================================================
    # 🛡️ MÉTODO CENTRALIZADOR DE REQUISIÇÕES (TRATA O TOKEN EXPIRADO)
    # =========================================================================
    def _fazer_requisicao(self, metodo, url, **kwargs):
        headers = self._get_headers()
        response = requests.request(metodo, url, headers=headers, **kwargs)

        if response.status_code == 401:
            # Token expirou ou foi revogado
            self.access_token = None
            if os.path.exists(self.token_file):
                os.remove(self.token_file)
            raise Exception("TOKEN_EXPIRADO: Sessão encerrada. Por favor, reinicie o app e refaça a autorização.")

        return response

    # =========================================================================
    # NOVA FUNÇÃO DE BUSCA INDIVIDUAL (MODO DE TESTE)
    # =========================================================================
    def buscar_pedido_por_numero(self, numero_pedido: str):
        """Busca um pedido específico pelo seu número no ERP."""
        url = f"{self.base_url}/pedidos/vendas"
        params = {"numero": numero_pedido}

        response = self._fazer_requisicao("GET", url, params=params)

        if response.status_code == 200:
            dados = response.json().get('data', [])
            if dados and len(dados) > 0:
                return dados[0]
        return None

    def listar_pedidos_recentes(self, historico_completo=False, dias_retroativos=3):
        """Retorna pedidos de vendas. Aceita quantidade dinâmica de dias ou histórico completo."""
        url = f"{self.base_url}/pedidos/vendas"
        params = {"limite": 100}

        if not historico_completo:
            data_inicio = (datetime.datetime.now() - datetime.timedelta(days=dias_retroativos)).strftime('%Y-%m-%d')
            data_fim = datetime.datetime.now().strftime('%Y-%m-%d')
            params["dataInicial"] = data_inicio
            params["dataFinal"] = data_fim

        response = self._fazer_requisicao("GET", url, params=params)
        if response.status_code == 200:
            return response.json().get('data', [])
        return []

    def consultar_pedido_completo(self, id_pedido):
        """Busca os dados detalhados do pedido, incluindo a nota fiscal amarrada."""
        url = f"{self.base_url}/pedidos/vendas/{id_pedido}"
        response = self._fazer_requisicao("GET", url)
        if response.status_code == 200:
            return response.json().get('data', {})
        return {}

    def emitir_nota_fiscal(self, id_pedido):
        url_faturar = f"{self.base_url}/pedidos/vendas/{id_pedido}/faturar"
        res_criar = self._fazer_requisicao("POST", url_faturar, json={})
        id_nota = None

        if res_criar.status_code in [201, 200] or 'data' in res_criar.json():
            id_nota = res_criar.json().get('data', {}).get('id')
        else:
            url_fallback = f"{self.base_url}/nfe"
            payload_fallback = {"finalidade": 1, "pedidoVenda": {"id": id_pedido}}
            res_criar = self._fazer_requisicao("POST", url_fallback, json=payload_fallback)

            if res_criar.status_code in [201, 200]:
                id_nota = res_criar.json().get('data', {}).get('id')
            else:
                try:
                    erro_json = res_criar.json()
                    erro_msg = erro_json.get('error', {}).get('message', res_criar.text)
                    fields = erro_json.get('error', {}).get('fields', [])
                    if fields: erro_msg += f" | Detalhes: {fields}"
                except:
                    erro_msg = res_criar.text
                return False, f"Erro ao gerar nota: {erro_msg}"

        if id_nota:
            url_emitir = f"{self.base_url}/nfe/{id_nota}/enviar"
            res_emitir = self._fazer_requisicao("POST", url_emitir)

            if res_emitir.status_code in [201, 200]:
                return True, "Nota enviada com sucesso"
            else:
                try:
                    erro_msg = res_emitir.json().get('error', {}).get('message', res_emitir.text)
                except:
                    erro_msg = res_emitir.text
                return False, f"Erro SEFAZ na Nota {id_nota}: {erro_msg}"

        return False, "Não foi possível recuperar o ID da Nota Fiscal gerada."

    def baixar_arquivos_nfe(self, numero_pedido: str, id_pedido: int, pasta_destino: Path):
        print(f"DEBUG: [NFe] Iniciando processo para Pedido {numero_pedido}")

        # 1. Obter ID da Nota Fiscal através do Pedido
        try:
            res_venda = self._fazer_requisicao("GET", f"{self.base_url}/pedidos/vendas/{id_pedido}")
            if res_venda.status_code != 200:
                return False, f"API Bling (Pedidos) retornou {res_venda.status_code}: {res_venda.text}"

            nota_info = res_venda.json().get('data', {}).get('notaFiscal')
            id_nota = nota_info.get('id') if nota_info else None

            if not id_nota:
                return False, "Nota fiscal não vinculada ao pedido no Bling."

            print(f"DEBUG: [NFe] ID Nota encontrado: {id_nota}")
        except Exception as e:
            return False, f"Falha ao buscar detalhes do pedido: {e}"

        # 2. Obter Chave de Acesso da NFe
        try:
            res_nfe = self._fazer_requisicao("GET", f"{self.base_url}/nfe/{id_nota}")
            if res_nfe.status_code != 200:
                return False, f"API Bling (NFe) retornou {res_nfe.status_code}"

            dados_nota = res_nfe.json().get('data', {})
            chave_acesso = dados_nota.get('chaveAcesso') or dados_nota.get('chaveacesso')

            if not chave_acesso:
                return False, f"ID {id_nota} achado, mas 'chaveAcesso' veio nula."

            print(f"DEBUG: [NFe] Chave de acesso: {chave_acesso}")
        except Exception as e:
            return False, f"Falha ao buscar detalhes da NFe {id_nota}: {e}"

        # 3. Download dos Documentos
        pasta_destino.mkdir(parents=True, exist_ok=True)
        baixou_pdf, baixou_xml = False, False
        motivos_falha = []

        for formato in ["pdf", "xml"]:
            try:
                url_doc = f"{self.base_url}/nfe/documento/{chave_acesso}?formato={formato}"
                res_doc = self._fazer_requisicao("GET", url_doc)

                if res_doc.status_code != 200:
                    motivos_falha.append(f"{formato.upper()}: Status {res_doc.status_code}")
                    continue

                dados = res_doc.json().get('data', [])
                if not dados:
                    motivos_falha.append(f"{formato.upper()}: Lista de dados vazia")
                    continue

                conteudo_b64 = dados[0].get('conteudo')
                if not conteudo_b64:
                    motivos_falha.append(f"{formato.upper()}: Campo 'conteudo' vazio na API")
                    continue

                # Decodificação
                bytes_arq = base64.b64decode(conteudo_b64)
                if bytes_arq.startswith(b'\x1f\x8b'):  # Gzip check
                    bytes_arq = gzip.decompress(bytes_arq)

                nome_arquivo = "danfe.pdf" if formato == "pdf" else "nfe.xml"
                caminho_final = pasta_destino / nome_arquivo

                with open(caminho_final, 'wb') as f:
                    f.write(bytes_arq)

                print(f"DEBUG: [NFe] Sucesso ao salvar {nome_arquivo}")
                if formato == "pdf":
                    baixou_pdf = True
                else:
                    baixou_xml = True

            except Exception as e:
                motivos_falha.append(f"{formato.upper()}: Erro interno {e}")

        # 4. Retorno final
        if baixou_pdf or baixou_xml:
            status_msg = f"Sucesso (PDF: {baixou_pdf}, XML: {baixou_xml})"
            return True, status_msg
        else:
            return False, f"Falha geral: {' | '.join(motivos_falha)}"

    def atualizar_situacao_pedido(self, id_pedido: int, id_situacao: int = 1) -> bool:

        """
        Altera a situação do pedido no Bling V3.
        Padrão id_situacao = 1 (Geralmente mapeado para 'Atendido' ou 'Pago')
        """
        url = f"{self.base_url}/pedidos/vendas/{id_pedido}/situacoes/{id_situacao}"

        try:
            # Enviamos um PUT/PATCH vazio conforme especificação da V3 do Bling para transição de status
            response = self._fazer_requisicao("PATCH", url, json={})

            if response.status_code in [200, 204]:
                logger.info(f"✅ [BLING] Pedido ID {id_pedido} atualizado com sucesso para situação {id_situacao}.")
                return True
            else:
                logger.error(f"❌ [BLING] Falha ao mudar situação do pedido {id_pedido}: {response.text}")
                return False
        except Exception as e:
            logger.error(f"❌ [BLING] Erro de comunicação ao atualizar situação: {e}")
            return False