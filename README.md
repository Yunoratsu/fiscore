# 🚀 Fiscore — Automação ERP (Sicoob & Bling Integration)

<div align="center">

![Python](https://img.shields.io/badge/Python-3.12+-blue.svg?style=for-the-badge&logo=python&logoColor=white)
![CustomTkinter](https://img.shields.io/badge/UI-CustomTkinter-green.svg?style=for-the-badge)
![SQLite](https://img.shields.io/badge/Database-SQLite-lightgrey.svg?style=for-the-badge&logo=sqlite&logoColor=white)
![Status](https://img.shields.io/badge/Status-Em_Produção-success.svg?style=for-the-badge)

</div>

O **Fiscore** é uma ferramenta de automação desktop desenvolvida em Python com **CustomTkinter**, projetada para unificar a gestão financeira entre o **Bling ERP** e a **API de Cobrança Bancária V3 do Sicoob**. 

O sistema elimina o trabalho manual repetitivo, automatizando a emissão de boletos, o controle de status via banco de dados local (**SQLite**) e executando a conciliação e baixa automática de pagamentos sem travamentos de interface.

---

## 📸 Demonstração do Sistema

<div align="center">

<img src="Docs/demo.png" alt="Demonstração Fiscore" width="100%"/>

Aba Configurações (Credenciais e certificados)
<img src="Docs/demo.gif" alt="Aba Configurações" width="100%"/>


*Interface moderna em CustomTkinter com console de logs em tempo real e painel de controle otimizado.*

</div>

---

## ✨ Principais Diferenciais e Funcionalidades

- **🖥️ Configuração Completa via Interface:** Esqueça arquivos de texto complexos. O sistema conta com uma aba dedicada de configurações onde você insere credenciais e gerencia certificados com facilidade.
- **🔐 Conversor Inteligente de Certificados:** O próprio aplicativo possui ferramenta integrada na aba de ajustes para ler e processar arquivos de certificado digital (`.pfx`), preparando a conexão mTLS com o Sicoob de forma automatizada.
- **⚡ Conciliação Bancária Cirúrgica:** Em vez de varreduras ineficientes na API do banco, o SQLite atua como índice inteligente, consultando apenas os boletos pendentes.
- **🛡️ Travas Anti-Duplicidade:** Proteção contra emissões duplicadas de boletos e reprocessamentos desnecessários de baixas já efetuadas no Bling.
- **🧵 Arquitetura Multi-Threaded:** Interface 100% fluida, sem travamentos durante requisições pesadas às APIs.

---

## 📂 Arquitetura do Projeto

```text
Fiscore/
├── certificados/        # Gerenciamento de chaves de segurança mTLS
├── config/              # Parâmetros e configurações globais
├── gui/                 # Telas, componentes e estilização CustomTkinter
├── logs/                # Histórico e auditoria de execução
├── services/            
│   ├── api/             # Conectores REST (Sicoob V3 e Bling ERP)
│   ├── downloads/       # Manipulação e armazenamento de boletos PDF
│   └── playwright/      # Automações web de suporte
├── Tests/               # Arquivos de testes unitários
├── utils/               # Utilitários e formatadores de dados
├── main.py              # Ponto de entrada da aplicação
└── installer.iss        # Script de compilação para o Inno Setup
```
## 🚀 Instalação e Utilização (Para Usuários Finais)
O Fiscore possui um instalador nativo para Windows (.exe) desenvolvido via Inno Setup, garantindo uma instalação limpa com atalhos na Área de Trabalho.

1. Baixe a versão mais recente na aba Releases do repositório.

2. Execute o instalador Fiscore_Sicoob_Setup.exe.

3. Abra o aplicativo, acesse a aba de Configurações, preencha suas credenciais da API e importe seu certificado digital.

## 🛠️ Para Desenvolvedores (Ambiente de Desenvolvimento)
Se você deseja clonar o código e rodar o projeto localmente:
1. Clonar o repositório
git clone [https://github.com/Yunoratsu/fiscore.git](https://github.com/Yunoratsu/fiscore.git)
cd fiscore

2. Criar e ativar o ambiente virtual
python -m venv venv
venv\Scripts\activate

3. Instalar as dependências
pip install -r requirements.txt

4. Executar o sistema
python main.py

## 👤 Autor
Desenvolvido por Nicholas (https://github.com/Yunoratsu). Projeto focado em engenharia de software aplicada à automação financeira, integração de ERPs e sistemas bancários.
