import os
from pathlib import Path


class SystemChecker:
    @staticmethod
    def validar_ambiente(pasta_base: str) -> tuple[bool, str]:
        """
        Valida se as pastas existem, se têm permissão de escrita
        e se os certificados necessários estão presentes.
        Retorna (Sucesso_Booleano, Mensagem_de_Erro_ou_Sucesso)
        """
        pasta = Path(pasta_base)

        # 1. Checar/Criar Diretório Base
        try:
            if not pasta.exists():
                pasta.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            return False, f"Falha ao criar diretório base: {e}"

        # 2. Checar Permissão de Escrita (Tentando criar e apagar um arquivo temporário)
        try:
            arquivo_teste = pasta / ".teste_escrita.tmp"
            with open(arquivo_teste, 'w') as f:
                f.write("teste")
            arquivo_teste.unlink()  # Apaga logo em seguida
        except PermissionError:
            return False, f"O Windows bloqueou a gravação na pasta: {pasta}. Tente rodar como Administrador."
        except Exception as e:
            return False, f"Erro de permissão na pasta: {e}"

        # 3. Checar Certificados do Sicredi
        pasta_certificados = Path("certificados")
        if not pasta_certificados.exists():
            try:
                pasta_certificados.mkdir()
                return False, "Pasta 'certificados' não existia. Ela foi criada. Por favor, coloque seu certificado (.pem/.pfx) lá dentro."
            except Exception as e:
                return False, f"Falha ao criar pasta de certificados: {e}"

        # Procura por qualquer arquivo .pem, .pfx ou .crt
        certificados_validos = list(pasta_certificados.glob("*.pem")) + \
                               list(pasta_certificados.glob("*.pfx")) + \
                               list(pasta_certificados.glob("*.crt"))

        if not certificados_validos:
            return False, "Nenhum certificado digital encontrado na pasta 'certificados'. Necessário para o Sicredi."

        return True, "Ambiente validado com sucesso. Permissões e certificados OK."