from config.settings import logger, get_sicredi_client_id, get_sicredi_client_secret, get_sicredi_token
import requests
import time
import base64
import json


class SicrediAPI:
    def __init__(self):
        # NOTA: O "/sb" é de sandbox. Quando for rodar valendo no cliente,
        # lembre-se de mudar a URL base para a de PRODUÇÃO do Sicredi.
        self.base_url = "https://api-parceiro.sicredi.com.br/sb/cooperado/v1"
        self.access_token = self._gerar_oauth_token()

    def _gerar_oauth_token(self) -> str:
        url = "https://api-parceiro.sicredi.com.br/auth/openapi/token"
        payload = {"grant_type": "client_credentials"}

        client_id = get_sicredi_client_id()
        client_secret = get_sicredi_client_secret()

        # Sicredi exige ClientId:ClientSecret codificado em Base64
        auth_string = f"{client_id}:{client_secret}"
        auth_b64 = base64.b64encode(auth_string.encode('utf-8')).decode('utf-8')

        headers = {
            "Authorization": f"Basic {auth_b64}",
            "Content-Type": "application/x-www-form-urlencoded"
        }

        try:
            response = requests.post(url, data=payload, headers=headers, timeout=15)
            if response.status_code == 200:
                return response.json().get("access_token")
            else:
                logger.error(f"Erro Auth Sicredi: {response.text}")
                return None
        except Exception as e:
            logger.error(f"Falha de conexão com a API de Auth Sicredi: {e}")
            return None

    def verificar_se_existe_no_sicredi(self, numero_pedido: str) -> bool:
        """Consulta a API do Sicredi para ver se o número do pedido já foi registrado."""
        # A rota de consulta do Sicredi permite filtrar pelo 'seuNumero'
        url = f"{self.base_url}/boletos?seuNumero={numero_pedido}"
        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "x-api-key": get_sicredi_token()
        }

        try:
            response = requests.get(url, headers=headers, timeout=15)
            if response.status_code == 200:
                dados = response.json()
                # Se a lista de boletos retornada não estiver vazia, o boleto já existe!
                if dados.get("vencidos", []) or dados.get("aVencer", []):
                    return True
            return False
        except:
            return False  # Em caso de falha na API, assume que não achou para não travar

    def gerar_boleto(self, dados_pedido: dict) -> bytes:
        url = f"{self.base_url}/boletos"

        if not self.access_token:
            self.access_token = self._gerar_oauth_token()

        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "x-api-key": get_sicredi_token(),
            "Content-Type": "application/json"
        }

        # 🛡️ BLINDAGEM CONTRA KEYERROR (Evita o app do cliente fechar sozinho)
        contato = dados_pedido.get("contato", {})
        documento = contato.get("numeroDocumento", "")
        if not documento:  # Fallback caso cliente não tenha CPF no cadastro
            documento = "00000000000"

        valor = float(dados_pedido.get("total", 0.0))
        # Vencimento base (O Bling devolve como YYYY-MM-DD no campo data)
        data_venc = dados_pedido.get("data", "2026-12-31")
        seu_numero = str(dados_pedido.get("numero", "000"))

        payload = {
            "pagador": {
                "documento": documento,
                "nome": contato.get("nome", "Consumidor Final")
            },
            "valor": valor,
            "dataVencimento": data_venc,
            "seuNumero": seu_numero
        }

        for tentativa in range(3):
            try:
                # logger.info(f"Solicitando boleto ao Sicredi (Pedido {seu_numero})...")
                response = requests.post(url, json=payload, headers=headers, timeout=20)

                if response.status_code in [200, 201]:
                    # Tratamento inteligente de retorno da API do Sicredi
                    if 'application/pdf' in response.headers.get('Content-Type', ''):
                        return response.content
                    elif 'application/json' in response.headers.get('Content-Type', ''):
                        res_json = response.json()
                        # Caso a API devolva o base64 do boleto no payload:
                        if "pdfBase64" in res_json:
                            return base64.b64decode(res_json["pdfBase64"])

                        # Backup: salva os dados textuais do boleto se o PDF falhar
                        return json.dumps(res_json, indent=4).encode('utf-8')
                    else:
                        return response.content
                else:
                    logger.error(f"Erro API Sicredi: {response.text}")
            except Exception as e:
                logger.warning(f"Falha temporária Sicredi (Tentativa {tentativa + 1}): {e}")
                time.sleep(3)

        raise Exception("Falha crítica ao emitir boleto no Sicredi após 3 tentativas.")