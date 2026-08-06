import os
import base64
import requests
import json
from config.settings import logger, get_sicoob_client_id


class SicoobAPI:
    def __init__(self):
        self.base_url = "https://api.sicoob.com.br/cobranca-bancaria/v3"
        self.client_id = get_sicoob_client_id()
        self.cert_tuple = (os.getenv("SICOOB_CERT_PEM"), os.getenv("SICOOB_KEY_PEM"))
        self.numero_beneficiario = os.getenv("SICOOB_BENEFICIARIO", "0")
        self.numero_contrato = os.getenv("SICOOB_CONTRATO", "0")
        self.numero_conta = os.getenv("SICOOB_CONTA_CORRENTE", "0")
        self._access_token = None
        self.session = requests.Session()

    def _garantir_token(self) -> str:
        if not self._access_token:
            self._access_token = self._obter_token_acesso()
        return self._access_token

    def _obter_token_acesso(self) -> str:
        auth_url = "https://auth.sicoob.com.br/auth/realms/cooperado/protocol/openid-connect/token"
        payload = {"grant_type": "client_credentials", "client_id": self.client_id,
                   "scope": "boletos_inclusao boletos_consulta"}

        try:
            response = requests.post(auth_url, data=payload, cert=self.cert_tuple, timeout=15)
            if response.status_code == 200:
                return response.json().get("access_token")
            raise Exception(f"Status {response.status_code} - {response.text}")
        except Exception as e:
            raise Exception(f"Erro de Autenticação Sicoob: {str(e)}")

    def consultar_boleto(self, nosso_numero: int):
        """
        Consulta um boleto específico no Sicoob usando o nossoNumero.
        """
        token = self._garantir_token()
        url = f"{self.base_url}/boletos"

        # Converte os valores para os tipos esperados pela API
        try:
            num_cliente = int("".join(filter(str.isdigit, str(self.numero_beneficiario))))
            num_contrato = int("".join(filter(str.isdigit, str(self.numero_contrato))))
        except ValueError:
            raise Exception("Erro nas credenciais: Verifique seu beneficiário e contrato no .env")

        # Parâmetros conforme documentação Sicoob (Query Parameters)
        params = {
            "numeroCliente": num_cliente,
            "codigoModalidade": 1, # Ajuste se sua modalidade for diferente de 1 (Simples)
            "nossoNumero": nosso_numero,
            "numeroContratoCobranca": num_contrato
        }

        headers = {
            "Authorization": f"Bearer {token}",
            "client_id": self.client_id,
            "Content-Type": "application/json"
        }

        try:
            # IMPORTANTE: Use 'params=' em vez de 'json=' para consultas GET
            response = requests.get(url, headers=headers, params=params, cert=self.cert_tuple, timeout=20)

            if response.status_code == 200:
                return response.json()
            else:
                # Loga o erro para debug
                print(f"DEBUG: Falha na consulta Sicoob. Status {response.status_code}: {response.text}")
                return None

        except Exception as e:
            print(f"Erro na requisição de consulta: {e}")
            return None

    def gerar_boleto(self, dados_pedido: dict):
        token = self._garantir_token()
        url = f"{self.base_url}/boletos"
        payload = self._mapear_para_sicoob(dados_pedido)

        headers = {"Content-Type": "application/json", "Authorization": f"Bearer {token}", "client_id": self.client_id}

        try:
            response = requests.post(url, headers=headers, json=payload, cert=self.cert_tuple, timeout=20)

            # Caso de Sucesso
            if response.status_code in [200, 201]:
                data = response.json()
                pdf_base64 = data.get("resultado", {}).get("pdfBoleto")
                bytes_pdf = base64.b64decode(pdf_base64) if pdf_base64 else b""
                return data, bytes_pdf

            # Caso de Duplicidade
            if response.status_code in [400, 409] and any(
                    x in response.text.lower() for x in ["já existe", "duplicado", "seu número já utilizado"]):
                return {}, b"DUPLICADO"

            # Caso de Erro Real (para vermos o que é esse "80")
            raise Exception(f"Sicoob rejeitou (Status {response.status_code}): {response.text}")

        except Exception as e:
            # Propaga o erro com a mensagem completa para o main.py capturar
            raise Exception(f"Falha na requisição Sicoob: {str(e)}")

    def _mapear_para_sicoob(self, dados_bling: dict) -> dict:
        """Traduz o pedido do Bling para o payload exigido pelo Sicoob V3."""

        # --- BLOCO DE SEGURANÇA ---
        if isinstance(dados_bling, str):
            print(
                f"DEBUG: [SicoobAPI] Recebi uma string em vez de dicionário. Tentando converter. Valor: {dados_bling[:50]}...")
            try:
                dados_bling = json.loads(dados_bling)
            except json.JSONDecodeError:
                print("❌ ERRO CRÍTICO: Não foi possível converter a string para JSON.")
                return None
        # --------------------------

        beneficiario_str = "".join(filter(str.isdigit, str(self.numero_beneficiario)))
        contrato_str = "".join(filter(str.isdigit, str(self.numero_contrato)))
        conta_str = "".join(filter(str.isdigit, str(self.numero_conta)))

        num_pedido = dados_bling.get("numero")
        id_pedido = dados_bling.get("id")

        seu_numero = str(num_pedido) if num_pedido and str(num_pedido) != "0" else str(id_pedido)

        if not beneficiario_str or beneficiario_str == "0":
            raise Exception("Código do Beneficiário ausente ou inválido!")
        if not contrato_str or contrato_str == "0":
            raise Exception("Número do Contrato/Cliente ausente ou inválido! Verifique as credenciais.")
        if not conta_str or conta_str == "0":
            raise Exception("Conta Corrente ausente ou inválida! Verifique as credenciais.")

        contato = dados_bling.get("contato", {})

        # Limpeza do documento (CPF/CNPJ)
        doc_original = contato.get("numeroDocumento", "")
        doc_limpo = "".join(filter(str.isdigit, doc_original))
        if not doc_limpo or len(doc_limpo) < 11:
            doc_limpo = "00000000000"

        # CEP Real de Fallback
        cep_original = contato.get("cep") or ""
        cep_limpo = "".join(filter(str.isdigit, str(cep_original)))
        if len(cep_limpo) != 8:
            cep_limpo = "13214077"

        data_pedido = dados_bling.get("data", "")
        if len(data_pedido) == 10:
            data_formatada = data_pedido
        else:
            raise Exception(f"Formato de data inválido do Bling: {data_pedido}")

        # Estado válido
        uf = str(contato.get("uf") or "SP").upper()
        estados_validos = ["AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA", "PB",
                           "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO"]
        if uf not in estados_validos:
            uf = "SP"

        cidade = (contato.get("cidade") or "Jundiaí")[:50]
        endereco = (contato.get("endereco") or "R. Seike Saito, 633")[:50]
        bairro = (contato.get("bairro") or "Vila Lacerda")[:50]
        nome_cliente = (contato.get("nome") or "Consumidor Final")[:50]

        logger.info(f"DEBUG SICOOB -> Valor bruto do .env (self.numero_contrato): {self.numero_contrato}")
        logger.info(f"DEBUG SICOOB -> Valor limpo que está sendo usado no payload (contrato_str): {contrato_str}")

        # 🎯 MONTAGEM ESTRITA BASEADA NA DOCUMENTAÇÃO OFICIAL V3
        boleto = {
            "numeroCliente": int(beneficiario_str),
            "numeroContratoCobranca": int(contrato_str),
            "codigoModalidade": 1,
            "numeroContaCorrente": int(conta_str),
            "codigoEspecieDocumento": "DM",
            "dataEmissao": data_formatada,
            "dataVencimento": data_formatada,
            "seuNumero": seu_numero, #str(dados_bling.get("numero", "0")),
            "valor": float(dados_bling.get("total", 0.0)),
            "identificacaoEmissaoBoleto": 2,
            "identificacaoDistribuicaoBoleto": 2,
            "tipoDesconto": 0,
            "tipoMulta": 0,
            "tipoJurosMora": 0,
            "numeroParcela": 1,
            "aceite": True,
            "gerarPdf": True,
            "codigoNegativacao": 3,         # 🚀 CORREÇÃO AQUI: 3 = Não Negativar
            "numeroDiasNegativacao": 0,     # 🚀 CORREÇÃO AQUI
            "codigoProtesto": 3,            # 🚀 CORREÇÃO AQUI: 3 = Não Protestar
            "numeroDiasProtesto": 0,        # 🚀 CORREÇÃO AQUI
            "pagador": {
                "numeroCpfCnpj": doc_limpo,
                "nome": nome_cliente,
                "endereco": endereco,
                "bairro": bairro,
                "cidade": cidade,
                "cep": cep_limpo,
                "uf": uf
            }
        }

        email_cliente = contato.get("email", "")
        if email_cliente:
            boleto["pagador"]["email"] = email_cliente

        return boleto

    def _liquidar_para_sicoob(self, nossonumero) -> dict:
        """Traduz o pedido do Bling para o payload exigido pelo Sicoob V3."""

        beneficiario_str = "".join(filter(str.isdigit, str(self.numero_beneficiario)))
        contrato_str = "".join(filter(str.isdigit, str(self.numero_contrato)))

        if not beneficiario_str or beneficiario_str == "0":
            raise Exception("Código do Beneficiário ausente ou inválido!")
        if not contrato_str or contrato_str == "0":
            raise Exception("Número do Contrato/Cliente ausente ou inválido! Verifique as credenciais.")

        # 🎯 MONTAGEM ESTRITA BASEADA NA DOCUMENTAÇÃO OFICIAL V3
        boleto = {
            "numeroCliente": int(beneficiario_str),
            "numeroContratoCobranca": int(contrato_str),
            "codigoModalidade": 1,
            "nossoNumero": int(nossonumero), # falta colocar, se colocar n precisa de linhaDigitavel nem codigo de barras
        }

        return boleto