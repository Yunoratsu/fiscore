import customtkinter as ctk
from cryptography.hazmat.primitives.serialization import pkcs12
from cryptography.hazmat.primitives import serialization
from pathlib import Path
from tkinter import filedialog, messagebox
import os

class ExtratorPFX(ctk.CTkToplevel):
    def __init__(self, master, on_success_callback):
        super().__init__(master)
        self.on_success_callback = on_success_callback

        self.title("Assistente Sicoob - Extrair PFX")
        self.geometry("500x280")
        self.resizable(False, False)
        self.attributes("-topmost", True)
        self.grab_set()

        self.pfx_path = ctk.StringVar()
        self.pfx_senha = ctk.StringVar()

        ctk.CTkLabel(self, text="🪄 Extração de Certificado Sicoob", font=ctk.CTkFont(size=18, weight="bold"),
                     text_color="#4da6ff").pack(pady=(15, 10))
        ctk.CTkLabel(self, text="Selecione o arquivo .pfx e digite a senha fornecida pelo banco.",
                     font=ctk.CTkFont(size=12, slant="italic")).pack(pady=(0, 15))

        frame_arquivo = ctk.CTkFrame(self, fg_color="transparent")
        frame_arquivo.pack(fill="x", padx=20, pady=5)
        ctk.CTkEntry(frame_arquivo, textvariable=self.pfx_path, width=350, state="readonly").pack(side="left",
                                                                                                  padx=(0, 10))
        ctk.CTkButton(frame_arquivo, text="Procurar .PFX", width=100, command=self.selecionar_pfx, fg_color="#333333",
                      hover_color="#555555").pack(side="right")

        frame_senha = ctk.CTkFrame(self, fg_color="transparent")
        frame_senha.pack(fill="x", padx=20, pady=(10, 20))
        ctk.CTkLabel(frame_senha, text="Senha do Certificado:", font=ctk.CTkFont(weight="bold")).pack(side="left",
                                                                                                      padx=(0, 10))
        ctk.CTkEntry(frame_senha, textvariable=self.pfx_senha, show="*", width=200).pack(side="left")

        self.btn_processar = ctk.CTkButton(self, text="⚡ Extrair e Configurar Automático",
                                           font=ctk.CTkFont(weight="bold"), fg_color="#b35900", hover_color="#804000",
                                           command=self.processar_pfx)
        self.btn_processar.pack(fill="x", padx=20, pady=10)

    def selecionar_pfx(self):
        caminho = filedialog.askopenfilename(
            parent=self,  # <--- Adicione isso aqui
            title="Selecione o certificado PFX",
            filetypes=[("Certificado PFX", "*.pfx"), ("Todos", "*.*")]
        )
        if caminho:
            self.pfx_path.set(caminho)

    def processar_pfx(self):
        caminho = self.pfx_path.get()
        senha = self.pfx_senha.get()

        if not caminho or not senha:
            messagebox.showwarning("Aviso", "Selecione o arquivo .pfx e digite a senha!")
            return

        self.btn_processar.configure(state="disabled", text="Extraindo...")
        self.update()

        try:
            with open(caminho, "rb") as f:
                pfx_data = f.read()

            senha_bytes = senha.encode('utf-8')
            private_key, certificate, _ = pkcs12.load_key_and_certificates(pfx_data, senha_bytes)

            cert_path = str(Path(os.getcwd()) / "certificado.pem")
            key_path = str(Path(os.getcwd()) / "chave_privada.pem")

            with open(key_path, "wb") as f:
                f.write(private_key.private_bytes(
                    encoding=serialization.Encoding.PEM,
                    format=serialization.PrivateFormat.TraditionalOpenSSL,
                    encryption_algorithm=serialization.NoEncryption(),
                ))

            with open(cert_path, "wb") as f:
                f.write(certificate.public_bytes(serialization.Encoding.PEM))

            messagebox.showinfo("Sucesso",
                                "✅ Arquivos .pem gerados com sucesso!\n\nAs credenciais foram inseridas no sistema.")
            self.on_success_callback(cert_path, key_path)
            self.destroy()

        except Exception as e:
            messagebox.showerror("Erro", f"Senha incorreta ou PFX inválido.\nDetalhes: {e}")
            self.btn_processar.configure(state="normal", text="⚡ Extrair e Configurar Automático")