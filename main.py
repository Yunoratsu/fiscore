import datetime
import multiprocessing
import os
import threading
from pathlib import Path
from tkinter import filedialog, messagebox

from cryptography import x509
from cryptography.hazmat.backends import default_backend
import customtkinter as ctk

from services.database import Database
from gui.extrator_pfx import ExtratorPFX
from utils.system_checker import SystemChecker
from config.settings import logger, BASE_OUTPUT_PATH
from services.api.bling_api import BlingAPI
from services.api.sicoob_api import SicoobAPI


# =========================================================================
# CLASSE PRINCIPAL DO APLICATIVO
# =========================================================================
class AutomationApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Database sendo iniciada
        self.db = Database()
        self.db.inicializar_banco()

        self.processo_ativo = False

        # --- CONFIGURAÇÕES DA JANELA ---
        self.title("Fiscore | Integração ERP & Sicoob")
        self.geometry("650x740")
        self.resizable(False, False)

        ctk.set_appearance_mode("Dark")
        ctk.set_default_color_theme("dark-blue")

        """self.DATA_LIMITE = datetime.datetime(2026, 6, 25)
        if datetime.datetime.now() > self.DATA_LIMITE:
            self.montar_tela_bloqueio()
            return"""

        if os.path.exists("fiscore.ico"):
            self.iconbitmap("fiscore.ico")

        # --- HEADER ---
        self.header_frame = ctk.CTkFrame(self, fg_color="#121212", corner_radius=0, height=60)
        self.header_frame.pack(fill="x", side="top")

        ctk.CTkLabel(self.header_frame, text="💾 FISCORE", font=ctk.CTkFont(size=24, weight="bold", family="Roboto"),
                     text_color="#4da6ff").pack(side="left", padx=20, pady=15)
        ctk.CTkLabel(self.header_frame, text="Sync API V3", font=ctk.CTkFont(size=12, slant="italic"),
                     text_color="#888888").pack(side="right", padx=20, pady=20)

        # --- TABVIEW ---
        self.tabview = ctk.CTkTabview(self, width=610, height=640, corner_radius=10)
        self.tabview.pack(pady=10, padx=20)

        self.tab_operacao = self.tabview.add("📊 Painel de Operação")
        self.tab_configs = self.tabview.add("⚙️ Credenciais")

        self.montar_aba_operacao()
        self.montar_aba_configuracoes()

        self.carregar_env_existente()

    def validar_certificado_sicoob(self):
        caminho_cert = self.sicoob_cert_entry.get()
        if not caminho_cert or not Path(caminho_cert).exists():
            return

        try:
            with open(caminho_cert, "rb") as f:
                cert_data = f.read()
                cert = x509.load_pem_x509_certificate(cert_data, default_backend())

            data_expiracao = cert.not_valid_after_utc
            dias_restantes = (data_expiracao - datetime.datetime.now(datetime.timezone.utc)).days

            if dias_restantes < 30:
                self.atualizar_log(
                    f"⚠️ ATENÇÃO: Certificado Sicoob vence em {dias_restantes} dias! (Vencimento: {data_expiracao.strftime('%d/%m/%Y')})")
            else:
                self.atualizar_log(f"✅ Certificado Sicoob OK. Vence em {dias_restantes} dias.")

        except Exception as e:
            self.atualizar_log(f"❌ Erro ao validar certificado: {e}")

    def montar_tela_bloqueio(self):
        self.geometry("500x300")
        ctk.CTkLabel(self, text="⚠️", font=ctk.CTkFont(size=50)).pack(pady=(40, 10))
        ctk.CTkLabel(self, text="Licença de Teste Expirada", font=ctk.CTkFont(size=20, weight="bold"),
                     text_color="#ff4d4d").pack(pady=5)
        msg = "O período de avaliação terminou.\nPara liberar o acesso, fale com o desenvolvedor."
        ctk.CTkLabel(self, text=msg, font=ctk.CTkFont(size=13)).pack(pady=15)

    def toggle_dias_entry(self):
        if self.var_historico.get():
            self.dias_entry.configure(state="disabled")
        else:
            self.dias_entry.configure(state="normal")

    def montar_aba_operacao(self):
        ctk.CTkLabel(self.tab_operacao, text="Diretório de Saída:", font=ctk.CTkFont(weight="bold")).pack(anchor="w",
                                                                                                          padx=20,
                                                                                                          pady=(10, 0))
        self.frame_pasta = ctk.CTkFrame(self.tab_operacao, fg_color="transparent")
        self.frame_pasta.pack(fill="x", padx=20, pady=5)
        self.pasta_entry = ctk.CTkEntry(self.frame_pasta, width=420, corner_radius=6)
        self.pasta_entry.insert(0, str(BASE_OUTPUT_PATH))
        self.pasta_entry.pack(side="left", padx=(0, 10))
        self.btn_procurar = ctk.CTkButton(self.frame_pasta, text="📁 Alterar", width=90, corner_radius=6,
                                          fg_color="#333333", hover_color="#555555", command=self.selecionar_pasta)
        self.btn_procurar.pack(side="right")

        self.frame_opcoes_busca = ctk.CTkFrame(self.tab_operacao, fg_color="transparent")
        self.frame_opcoes_busca.pack(fill="x", padx=20, pady=(5, 0))

        self.var_historico = ctk.BooleanVar(value=False)
        self.switch_historico = ctk.CTkSwitch(self.frame_opcoes_busca, text="Varredura Completa",
                                              variable=self.var_historico, font=ctk.CTkFont(weight="bold"),
                                              button_color="#0059b3", progress_color="#0059b3",
                                              command=self.toggle_dias_entry)
        self.switch_historico.pack(side="left", padx=10)


        self.frame_dias = ctk.CTkFrame(self.frame_opcoes_busca, fg_color="transparent")
        self.frame_dias.pack(side="right")
        ctk.CTkLabel(self.frame_dias, text="Dias p/ Sincronizar:", font=ctk.CTkFont(weight="bold")).pack(side="left")
        self.dias_entry = ctk.CTkEntry(self.frame_dias, width=50, corner_radius=6, justify="center")
        self.dias_entry.insert(0, "3")
        self.dias_entry.pack(side="left", padx=(5, 0))

        self.frame_teste = ctk.CTkFrame(self.tab_operacao, fg_color="#1c1c1c", corner_radius=8, border_width=1,
                                        border_color="#333333")
        self.frame_teste.pack(fill="x", padx=20, pady=(12, 5), ipady=4)
        ctk.CTkLabel(self.frame_teste, text="🧪 Modo de Validação (Pedido Único)",
                     font=ctk.CTkFont(weight="bold", size=12), text_color="#4da6ff").pack(anchor="w", padx=15,
                                                                                          pady=(4, 0))

        frame_input_teste = ctk.CTkFrame(self.frame_teste, fg_color="transparent")
        frame_input_teste.pack(fill="x", padx=15, pady=4)
        ctk.CTkLabel(frame_input_teste, text="Nº do Pedido Bling:", font=ctk.CTkFont(size=12)).pack(side="left")
        self.pedido_unico_entry = ctk.CTkEntry(frame_input_teste, width=120, corner_radius=6,
                                               placeholder_text="Ex: 10452")
        self.pedido_unico_entry.pack(side="left", padx=(10, 0))
        ctk.CTkLabel(frame_input_teste, text="(Se preenchido, ignora o lote e roda só ele)",
                     font=ctk.CTkFont(size=11, slant="italic"), text_color="#777777").pack(side="left", padx=(10, 0))

        # --- ALTERAÇÃO NO FRAME DE BOTÕES ---
        self.frame_botoes = ctk.CTkFrame(self.tab_operacao, fg_color="transparent")
        self.frame_botoes.pack(fill="x", padx=20, pady=(10, 5))

        # --- O CHECKBOX DO BOLETO ---
        self.var_emitir_boleto = ctk.BooleanVar(value=True)  # Começa marcado por padrão
        self.chk_emitir_boleto = ctk.CTkCheckBox(self.frame_botoes, text="Emitir Boleto Sicoob",
                                                 variable=self.var_emitir_boleto, font=ctk.CTkFont(weight="bold"))
        self.chk_emitir_boleto.pack(side="left", padx=10)

        # Botão 1: Emissão em Massa (O que você já tinha)
        self.btn_sincronizar = ctk.CTkButton(self.frame_botoes, text=" RODAR ",
                                             command=self.iniciar_fluxo_massa_thread,
                                             font=ctk.CTkFont(size=12, weight="bold"), height=45, text_color="white",
                                             fg_color="#0059b3", hover_color="#004080", corner_radius=8)
        self.btn_sincronizar.pack(side="left", fill="x", expand=True, padx=(0, 5))

        # BOTÃO NOVO: Baixa/Conciliação de Pagamentos
        self.btn_conciliar = ctk.CTkButton(self.frame_botoes, text="💰 BAIXA AUTOMÁTICA",
                                           command=self.iniciar_conciliacao_thread,
                                           font=ctk.CTkFont(size=12, weight="bold"), height=45, text_color="white",
                                           fg_color="#006622", hover_color="#004d1a", corner_radius=8)
        self.btn_conciliar.pack(side="left", fill="x", expand=True, padx=(5, 5))

        # Botão de Stop (O que você já tinha)
        self.btn_stop = ctk.CTkButton(self.frame_botoes, text="⏹️", command=self.parar_processo, fg_color="#cc0000",
                                      hover_color="#990000", width=45, height=45, font=ctk.CTkFont(size=18),
                                      corner_radius=8, state="disabled")
        self.btn_stop.pack(side="right", padx=(5, 0))

        self.progress_bar = ctk.CTkProgressBar(self.tab_operacao, height=10, corner_radius=5, progress_color="#00cc66")
        self.progress_bar.pack(padx=20, pady=(5, 10), fill="x")
        self.progress_bar.set(0)

        ctk.CTkLabel(self.tab_operacao, text="Terminal de Processamento:",
                     font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w", padx=20)
        self.log_textbox = ctk.CTkTextbox(self.tab_operacao, width=560, height=200, state="disabled",
                                          fg_color="#0d0d0d", text_color="#00ff00",
                                          font=ctk.CTkFont(family="Consolas", size=12), corner_radius=8)
        self.log_textbox.pack(padx=20, pady=5)

    def montar_aba_configuracoes(self):
        self.frame_campos = ctk.CTkScrollableFrame(self.tab_configs, corner_radius=10)
        self.frame_campos.pack(fill="both", expand=True, padx=20, pady=20)

        font_label = ctk.CTkFont(size=12, weight="bold")

        ctk.CTkLabel(self.frame_campos, text="Bling Client ID (V3):", font=font_label).pack(anchor="w", padx=15,
                                                                                            pady=(15, 0))
        self.bling_id_entry = ctk.CTkEntry(self.frame_campos, width=480, corner_radius=6)
        self.bling_id_entry.pack(padx=15, pady=2)

        ctk.CTkLabel(self.frame_campos, text="Bling Client Secret:", font=font_label).pack(anchor="w", padx=15,
                                                                                           pady=(10, 0))
        self.bling_secret_entry = ctk.CTkEntry(self.frame_campos, show="*", width=480, corner_radius=6)
        self.bling_secret_entry.pack(padx=15, pady=2)

        ctk.CTkLabel(self.frame_campos, text="Bling Código Autorização (URL):", font=font_label).pack(anchor="w",
                                                                                                      padx=15,
                                                                                                      pady=(10, 0))
        self.bling_code_entry = ctk.CTkEntry(self.frame_campos, width=480, corner_radius=6)
        self.bling_code_entry.pack(padx=15, pady=2)

        ctk.CTkLabel(self.frame_campos, text="Sicoob Client ID:", font=font_label).pack(anchor="w", padx=15,
                                                                                        pady=(10, 0))
        self.sicoob_id_entry = ctk.CTkEntry(self.frame_campos, width=480, corner_radius=6)
        self.sicoob_id_entry.pack(padx=15, pady=2)

        ctk.CTkLabel(self.frame_campos, text="Sicoob Número do Contrato:", font=font_label).pack(anchor="w", padx=15,
                                                                                                 pady=(10, 0))
        self.sicoob_contrato_entry = ctk.CTkEntry(self.frame_campos, width=480, corner_radius=6)
        self.sicoob_contrato_entry.pack(padx=15, pady=2)

        # BENEFICIARIO SICOOB
        ctk.CTkLabel(self.frame_campos, text="Sicoob Número Beneficiário:", font=font_label).pack(anchor="w", padx=15, pady=(10, 0))
        self.sicoob_beneficiario_entry = ctk.CTkEntry(self.frame_campos, width=480, corner_radius=6)
        self.sicoob_beneficiario_entry.pack(padx=15, pady=2)


        ctk.CTkLabel(self.frame_campos, text="Sicoob Conta Corrente:", font=font_label).pack(anchor="w", padx=15,
                                                                                             pady=(10, 0))
        self.sicoob_conta_entry = ctk.CTkEntry(self.frame_campos, width=480, corner_radius=6)
        self.sicoob_conta_entry.pack(padx=15, pady=2)

        # --- BOTÃO NOVO: MÁGICA DO PFX ---
        ctk.CTkLabel(self.frame_campos, text="🔒 Configuração Automática de Certificado:", font=font_label).pack(
            anchor="w", padx=15, pady=(20, 0))
        self.btn_assistente_pfx = ctk.CTkButton(self.frame_campos, text="🪄 Assistente: Extrair do arquivo .PFX",
                                                fg_color="#b35900", hover_color="#804000",
                                                font=ctk.CTkFont(weight="bold"), command=self.abrir_assistente_pfx)
        self.btn_assistente_pfx.pack(fill="x", padx=15, pady=5)

        ctk.CTkLabel(self.frame_campos, text="Ou insira os arquivos .pem manualmente abaixo:",
                     font=ctk.CTkFont(size=11, slant="italic"), text_color="#777777").pack(anchor="w", padx=15,
                                                                                           pady=(5, 5))

        # Certificado e Chave
        ctk.CTkLabel(self.frame_campos, text="Certificado Sicoob (.pem):", font=font_label).pack(anchor="w", padx=15,
                                                                                                 pady=(5, 0))
        frame_cert = ctk.CTkFrame(self.frame_campos, fg_color="transparent")
        frame_cert.pack(fill="x", padx=15, pady=2)
        self.sicoob_cert_entry = ctk.CTkEntry(frame_cert, width=380, corner_radius=6)
        self.sicoob_cert_entry.pack(side="left", padx=(0, 10))
        ctk.CTkButton(frame_cert, text="Procurar", width=90, fg_color="#333333", hover_color="#555555",
                      command=self.selecionar_cert_pem).pack(side="right")

        ctk.CTkLabel(self.frame_campos, text="Chave Privada Sicoob (.pem):", font=font_label).pack(anchor="w", padx=15,
                                                                                                   pady=(10, 0))
        frame_key = ctk.CTkFrame(self.frame_campos, fg_color="transparent")
        frame_key.pack(fill="x", padx=15, pady=(2, 20))
        self.sicoob_key_entry = ctk.CTkEntry(frame_key, width=380, corner_radius=6)
        self.sicoob_key_entry.pack(side="left", padx=(0, 10))
        ctk.CTkButton(frame_key, text="Procurar", width=90, fg_color="#333333", hover_color="#555555",
                      command=self.selecionar_key_pem).pack(side="right")

        self.btn_salvar_env = ctk.CTkButton(self.tab_configs, text="💾 Salvar Credenciais Seguras",
                                            command=self.salvar_arquivo_env, fg_color="#006622", hover_color="#004d1a",
                                            font=ctk.CTkFont(weight="bold"), height=40, corner_radius=8)
        self.btn_salvar_env.pack(pady=(0, 20), padx=20, fill="x")

    def abrir_assistente_pfx(self):
        ExtratorPFX(self, on_success_callback=self.ao_extrair_pfx_sucesso)

    def ao_extrair_pfx_sucesso(self, cert_path, key_path):
        self.sicoob_cert_entry.delete(0, "end")
        self.sicoob_key_entry.delete(0, "end")
        self.sicoob_cert_entry.insert(0, cert_path)
        self.sicoob_key_entry.insert(0, key_path)
        self.salvar_arquivo_env()
        self.validar_certificado_sicoob()

    def selecionar_cert_pem(self):
        caminho = filedialog.askopenfilename(title="Selecione o Certificado PEM",
                                             filetypes=[("PEM Files", "*.pem"), ("All Files", "*.*")])
        if caminho:
            self.sicoob_cert_entry.delete(0, "end")
            self.sicoob_cert_entry.insert(0, str(Path(caminho)))

    def selecionar_key_pem(self):
        caminho = filedialog.askopenfilename(title="Selecione a Chave PEM",
                                             filetypes=[("PEM Files", "*.pem"), ("All Files", "*.*")])
        if caminho:
            self.sicoob_key_entry.delete(0, "end")
            self.sicoob_key_entry.insert(0, str(Path(caminho)))

    def salvar_arquivo_env(self):
        conteudo_env = f"""BLING_CLIENT_ID={self.bling_id_entry.get().strip()}
BLING_CLIENT_SECRET={self.bling_secret_entry.get().strip()}
BLING_INITIAL_CODE={self.bling_code_entry.get().strip()}
SICOOB_CLIENT_ID={self.sicoob_id_entry.get().strip()}
SICOOB_CONTRATO={self.sicoob_contrato_entry.get().strip()}
SICOOB_BENEFICIARIO={self.sicoob_beneficiario_entry.get().strip()}
SICOOB_CONTA_CORRENTE={self.sicoob_conta_entry.get().strip()}
SICOOB_CERT_PEM={self.sicoob_cert_entry.get().strip()}
SICOOB_KEY_PEM={self.sicoob_key_entry.get().strip()}
ULTIMO_DIRETORIO={self.pasta_entry.get().strip()}
"""
        try:
            with open(".env", "w", encoding="utf-8") as f:
                f.write(conteudo_env)

            from dotenv import load_dotenv
            load_dotenv(override=True)
            self.atualizar_log("✅ Credenciais e diretorio salvas com sucesso!")
        except Exception as e:
            self.atualizar_log(f"❌ Erro ao salvar as configurações: {e}")

    def carregar_env_existente(self):
        if Path(".env").exists():
            try:
                from dotenv import dotenv_values
                config = dotenv_values(".env")
                self.bling_id_entry.insert(0, config.get("BLING_CLIENT_ID", ""))
                self.bling_secret_entry.insert(0, config.get("BLING_CLIENT_SECRET", ""))
                self.bling_code_entry.insert(0, config.get("BLING_INITIAL_CODE", ""))
                self.sicoob_id_entry.insert(0, config.get("SICOOB_CLIENT_ID", ""))

                self.sicoob_contrato_entry.insert(0, config.get("SICOOB_CONTRATO", ""))
                self.sicoob_beneficiario_entry.insert(0, config.get("SICOOB_BENEFICIARIO", ""))
                self.sicoob_conta_entry.insert(0, config.get("SICOOB_CONTA_CORRENTE", ""))
                self.sicoob_cert_entry.insert(0, config.get("SICOOB_CERT_PEM", ""))
                self.sicoob_key_entry.insert(0, config.get("SICOOB_KEY_PEM", ""))

                pasta_salva = config.get("ULTIMO_DIRETORIO", str(BASE_OUTPUT_PATH))
                self.pasta_entry.delete(0, "end")
                self.pasta_entry.insert(0, pasta_salva)

                self.validar_certificado_sicoob()

            except Exception:
                pass
        else:
            self.atualizar_log(" IMPORTANTE!!! Configure suas credenciais na aba [⚙️ Credenciais] para começar.")

    def selecionar_pasta(self):
        pasta = filedialog.askdirectory(initialdir=self.pasta_entry.get())
        if pasta:
            self.pasta_entry.delete(0, "end")
            self.pasta_entry.insert(0, str(Path(pasta)))
            self.salvar_arquivo_env()

    def atualizar_log(self, mensagem: str):
        self.log_textbox.configure(state="normal")
        timestamp = datetime.datetime.now().strftime('%H:%M:%S')
        self.log_textbox.insert("end", f"[{timestamp}] ~> {mensagem}\n")
        self.log_textbox.see("end")
        self.log_textbox.configure(state="disabled")

    def parar_processo(self):
        self.processo_ativo = False
        self.btn_stop.configure(state="disabled")
        self.atualizar_log("⚠️ Solicitando interrupção... aguarde o ciclo atual terminar.")

    def iniciar_fluxo_massa_thread(self):
        if not Path(".env").exists():
            self.atualizar_log("❌ ERRO: Salve as credenciais na aba Configurações primeiro.")
            self.tabview.set("⚙️ Credenciais")
            return

        self.processo_ativo = True
        self.btn_sincronizar.configure(state="disabled", fg_color="#555555")
        self.btn_stop.configure(state="normal")
        self.progress_bar.set(0)
        self.atualizar_log("⚡ Inicializando Motor Fiscore...")
        threading.Thread(target=self.processar_lote_pedidos, daemon=True).start()

    def processar_lote_pedidos(self):
        try:
            pasta_base = Path(self.pasta_entry.get())
            ambiente_ok, mensagem_ambiente = SystemChecker.validar_ambiente(pasta_base)

            if not ambiente_ok:
                self.atualizar_log(f"❌ ERRO DE AMBIENTE: {mensagem_ambiente}")
                self.progress_bar.set(1)
                self.btn_sincronizar.configure(state="normal", fg_color="#0059b3")
                return

            self.atualizar_log("✅ " + mensagem_ambiente)
            self.atualizar_log("📡 Autenticando com Bling e Sicoob...")
            bling_api = BlingAPI()

            try:
                sicoob_api = SicoobAPI()
            except Exception as e:
                self.atualizar_log(f"❌ Falha ao conectar no Sicoob: {str(e)}")
                self.btn_sincronizar.configure(state="normal", fg_color="#0059b3")
                return

            if not pasta_base.exists():
                pasta_base.mkdir(parents=True, exist_ok=True)

            num_pedido_unico = self.pedido_unico_entry.get().strip()
            pedidos_do_erp = []

            if num_pedido_unico:
                self.atualizar_log(f"🔍 [MODO TESTE] Localizando exclusivamente o pedido nº {num_pedido_unico} no Bling...")
                pedido_encontrado = bling_api.buscar_pedido_por_numero(num_pedido_unico)
                if pedido_encontrado:
                    pedidos_do_erp = [pedido_encontrado]
                else:
                    self.atualizar_log(f"❌ Pedido {num_pedido_unico} não localizado ou não faturado no Bling.")
            else:
                buscar_tudo = self.var_historico.get()
                try:
                    dias_buscados = int(self.dias_entry.get().strip())
                    if dias_buscados < 0: dias_buscados = 3
                except ValueError:
                    dias_buscados = 3

                if buscar_tudo:
                    self.atualizar_log("⚠️ MODO VARREDURA COMPLETA ATIVADO. Buscando todo o histórico...")
                else:
                    self.atualizar_log(f"🕒 Buscando pedidos emitidos nos últimos {dias_buscados} dias...")

                pedidos_do_erp = bling_api.listar_pedidos_recentes(historico_completo=buscar_tudo, dias_retroativos=dias_buscados)

            if not pedidos_do_erp:
                self.atualizar_log("ℹ️ Nenhum pedido pronto para processamento nesta execução.")
                self.progress_bar.set(1)
                self.btn_sincronizar.configure(state="normal", fg_color="#0059b3")
                return

            total_pedidos = len(pedidos_do_erp)
            self.atualizar_log(f"📊 Foram encontrados {total_pedidos} pedidos para analisar.")

            for index, ped in enumerate(pedidos_do_erp):
                if not self.processo_ativo: break

                pedido_id = ped.get("id")
                num_pedido_limpo = str(ped.get("numero", "")).strip().lstrip('0')

                cliente_nome = ped.get("contato", {}).get("nome", f"Cliente_Desconhecido_{num_pedido_limpo}")
                cliente_nome_limpo = "".join(c for c in cliente_nome if c.isalnum() or c in " _-").strip()

                pasta_cliente = pasta_base / cliente_nome_limpo
                pasta_pedido_final = pasta_cliente / f"Pedido_{num_pedido_limpo}"

                self.atualizar_log(f"\n⚙️ Analisando Pedido {num_pedido_limpo} - {cliente_nome_limpo} ({index + 1}/{total_pedidos})")

                # --- 2. BLOCO DE GESTÃO DA NOTA FISCAL (INDEPENDENTE) ---
                nota_fiscal_info = ped.get("notaFiscal")

                print(f"DEBUG: Conteúdo do campo notaFiscal: {nota_fiscal_info}")
                dados_para_sicoob = ped  # Fallback: por padrão usamos o pedido

                # SE A NOTA VEIO VAZIA, TENTE BUSCAR O PEDIDO COMPLETO
                if not nota_fiscal_info:
                    self.atualizar_log(
                        f"🔍 Buscando detalhes completos do Pedido {num_pedido_limpo} para verificar NFe...")
                    pedido_completo = bling_api.consultar_pedido_completo(
                        pedido_id)  # Certifique-se que este método existe no seu bling_api
                    if pedido_completo:
                        nota_fiscal_info = pedido_completo.get("notaFiscal")


                if nota_fiscal_info and nota_fiscal_info.get("id"):
                    print("DEBUG: Entrou no IF da NFe")
                    self.atualizar_log(
                        f"📄 NFe detectada (ID: {nota_fiscal_info.get('id')}). Garantindo download...")
                    # Prepara o caminho (Garante que a pasta existe)
                    pasta_final = pasta_cliente / f"Pedido_{num_pedido_limpo}"
                    pasta_final.mkdir(parents=True, exist_ok=True)
                    # Tenta baixar/salvar. Se falhar, avisa, mas não mata o fluxo (se quiser que mate, coloque 'continue')
                    sucesso_nfe, retorno = bling_api.baixar_arquivos_nfe(num_pedido_limpo, pedido_id, pasta_final)
                    if sucesso_nfe:
                        self.atualizar_log(f"📥 [NFe] {retorno}")
                        # Se tem nota, usamos os dados completos da nota para o Sicoob
                        dados_para_sicoob = bling_api.consultar_pedido_completo(pedido_id)
                    else:
                        self.atualizar_log(
                            f"⚠️ [AVISO NFe] {retorno}. O boleto será emitido pelos dados do Pedido.")
                else:
                    print(f"DEBUG: O IF da NFe falhou. Conteúdo: {nota_fiscal_info}")
                    self.atualizar_log(f"⚠️ Pedido {num_pedido_limpo} sem NFe. Usando dados do Pedido de Venda.")

                # VERIFICAR EMISSAO BOLETO

                if self.db.boleto_ja_foi_emitido_local(num_pedido_limpo):
                    self.atualizar_log(f"🛑 [BLOQUEIO] Pedido {num_pedido_limpo} já emitido no banco local. Pulando...")
                    continue

                # --- 3. BLOCO DE EMISSÃO DO BOLETO ---
                if self.var_emitir_boleto.get():
                    self.atualizar_log(f"🎫 Chamando API Sicoob para gerar boleto...")

                    try:
                        # 1. Chama a API e garante que capturamos o retorno
                        resultado_api = (sicoob_api.gerar_boleto
                                         (dados_para_sicoob))

                        if resultado_api[0] is None:
                            self.atualizar_log("❌ Erro na API Sicoob: Verifique a conexão ou os dados enviados.")
                            return

                        # 2. Validação Crítica: O Sicoob retornou um número (erro)?
                        # Se o segundo item for int, abortamos imediatamente.
                        if isinstance(resultado_api[1], int):
                            self.atualizar_log(f"❌ [ERRO API SICOOB] Status: {resultado_api[1]}. Boleto não gerado.")
                            return  # Não prossegue, não registra na DB.

                        # 3. Se passou, desempacota
                        resposta_json, conteudo_boleto = resultado_api[0], resultado_api[1]

                        # Extrai dados do JSON para a DB
                        resultado = resposta_json.get("resultado", {}) if isinstance(resposta_json, dict) else {}
                        nosso_n = resultado.get("nossoNumero")
                        linha_d = resultado.get("linhaDigitavel")
                        codigo_b = resultado.get("codigoBarras")

                        # 4. Decisão: Duplicado ou Novo?
                        if conteudo_boleto == b"DUPLICADO":
                            self.atualizar_log(
                                f"⚠️ [AVISO] Pedido {num_pedido_limpo} já existe no Sicoob. Atualizando registro...")
                            self.db.registrar_boleto_emitido_local(num_pedido_limpo, nosso_n, linha_d, codigo_b)

                        elif isinstance(conteudo_boleto, bytes):
                            # Salva o arquivo (o caminho feliz)
                            pasta_pedido_final = pasta_cliente / f"Pedido_{num_pedido_limpo}"
                            pasta_pedido_final.mkdir(parents=True, exist_ok=True)
                            with open(pasta_pedido_final / f"Boleto_{num_pedido_limpo}.pdf", "wb") as f:
                                f.write(conteudo_boleto)

                            # REGISTRO NA DB (O ponto que você perguntou)
                            self.db.registrar_boleto_emitido_local(num_pedido_limpo, nosso_n, linha_d, codigo_b)
                            self.atualizar_log(f"✅ [SUCESSO] Boleto gerado e registrado na DB!")

                    except Exception as e:
                        self.atualizar_log(f"💥 [FALHA CRÍTICA] {str(e)}")

                else:
                    self.atualizar_log(f"ℹ️ Boleto não solicitado para o pedido {num_pedido_limpo}. Pulando.")

                progresso = (index + 1) / total_pedidos
                self.progress_bar.set(progresso)

            self.atualizar_log("\n🏁 Fim da esteira de processamento.")

        except Exception as e:
            if "TOKEN_EXPIRADO" in str(e):
                self.atualizar_log("❌ ACESSO EXPIRADO: O 'tokens.json' foi resetado.")
                self.atualizar_log("👉 Solução: Reinicie o programa, vá em Configurações e insira um novo código de autorização URL do Bling.")
            else:
                self.atualizar_log(f"💥 Crash na thread principal: {str(e)}")
        finally:
            self.btn_sincronizar.configure(state="normal", fg_color="#0059b3")
            self.progress_bar.set(1)

    def iniciar_conciliacao_thread(self):
        """Gatilha o processo de baixa automatizada em uma thread separada."""
        if not Path(".env").exists():
            self.atualizar_log("❌ ERRO: Salve as credenciais na aba Configurações primeiro.")
            self.tabview.set("⚙️ Credenciais")
            return

        self.processo_ativo = True
        self.btn_sincronizar.configure(state="disabled", fg_color="#555555")
        self.btn_conciliar.configure(state="disabled", fg_color="#555555")
        self.btn_stop.configure(state="normal")
        self.progress_bar.set(0)
        self.atualizar_log("⚡ Inicializando Motor de Baixa Automática (Sicoob -> Bling)...")
        threading.Thread(target=self.processar_conciliacao_pagamentos, daemon=True).start()

    def processar_conciliacao_pagamentos(self):
        """Orquestrador: Percorre os boletos pendentes e dispara a baixa."""
        try:
            bling_api = BlingAPI()
            sicoob_api = SicoobAPI()

            # 1. Busca os pendentes no DB (Muito mais rápido que loop de datas)
            boletos_pendentes = self.db.buscar_boletos_pendentes()
            num_pedido_unico = self.pedido_unico_entry.get().strip()

            # Se houver pedido único, filtra a lista
            if num_pedido_unico:
                boletos_pendentes = [b for b in boletos_pendentes if
                                     str(b['pedido_numero']) == num_pedido_unico.lstrip('0')]
                self.atualizar_log(f"🔍 [MODO TESTE] Focando no Pedido {num_pedido_unico}...")

            self.atualizar_log(f"⚡ Iniciando conciliação de {len(boletos_pendentes)} boletos...")

            for boleto in boletos_pendentes:
                if not self.processo_ativo: break

                nosso_numero = boleto.get("nosso_numero")
                pedido_numero = boleto.get("pedido_numero")

                self.atualizar_log(f"📡 Verificando Sicoob: Pedido {pedido_numero} (Nosso Nº: {nosso_numero})...")

                # 2. Consulta o status real no Sicoob
                dados_sicoob = sicoob_api.consultar_boleto(nosso_numero)

                if not dados_sicoob:
                    continue

                # Extração segura da situação
                resultado = dados_sicoob.get("resultado", {})
                situacao = resultado.get("situacaoBoleto")

                # 3. Se estiver pago, chama o executor de baixa
                if situacao == "Liquidado":
                    self._executar_baixa_bling(pedido_numero, bling_api)
                else:
                    self.atualizar_log(f"   ⏳ Pedido {pedido_numero} ainda está: {situacao}")

            self.atualizar_log("\n🏁 Fim da rotina de baixa automática.")

        except Exception as e:
            self.atualizar_log(f"💥 Erro crítico no motor: {str(e)}")
        finally:
            self._resetar_botoes()

    def _executar_baixa_bling(self, pedido_numero, bling_api):
        """Executor: Faz o trabalho sujo de falar com o Bling e atualizar o DB."""
        try:
            # Verifica se já processamos antes de gastar API do Bling
            if self.db.pedido_ja_processado(pedido_numero):
                return

            pedido_bling = bling_api.buscar_pedido_por_numero(pedido_numero)
            if not pedido_bling:
                self.atualizar_log(f"   ❌ Pedido {pedido_numero} não encontrado no Bling.")
                return

            # Verifica status no Bling
            sit_data = pedido_bling.get("situacao", {})
            id_situacao = sit_data.get("id") if isinstance(sit_data, dict) else sit_data

            if str(id_situacao) == "1":  # Já está pago/atendido
                self.db.salvar_pedido_processado(pedido_numero, 0.0)
                return

            # Executa a baixa real
            self.atualizar_log(f"   💰 Baixando Pedido {pedido_numero} no Bling...")
            sucesso = bling_api.atualizar_situacao_pedido(id_pedido=pedido_bling.get("id"), id_situacao=1)

            if sucesso:
                self.atualizar_log(f"   ✅ [OK] Pedido {pedido_numero} baixado!")
                self.db.salvar_pedido_processado(pedido_numero, 0.0)
            else:
                self.atualizar_log(f"   ❌ Falha ao atualizar {pedido_numero} no Bling.")

        except Exception as e:
            self.atualizar_log(f"   💥 Erro ao baixar pedido {pedido_numero}: {str(e)}")

    def _resetar_botoes(self):
        """Limpeza de UI (para evitar repetição de código no finally)."""
        self.processo_ativo = False
        self.btn_sincronizar.configure(state="normal", fg_color="#0059b3")
        self.btn_conciliar.configure(state="normal", fg_color="#006622")
        self.btn_stop.configure(state="disabled")
        self.progress_bar.set(1)

if __name__ == "__main__":
    multiprocessing.freeze_support()
    app = AutomationApp()
    app.mainloop()