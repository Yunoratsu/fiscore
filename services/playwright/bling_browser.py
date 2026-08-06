import sys
from pathlib import Path
from config.settings import logger, get_bling_user, get_bling_pass, BASE_OUTPUT_PATH
from playwright.sync_api import sync_playwright


class BlingBrowser:
    def __init__(self):
        self.base_url = "https://www.bling.com.br"

    def abrir_menu_de_acoes(self, page, pedido_numero):
        """Nova abordagem: Usa o '.filter()' do Playwright para achar a linha com precisão cirúrgica."""
        logger.info(f"Procurando a linha do pedido {pedido_numero}...")

        # 1. Pega TODAS as linhas da tabela, mas FILTRA apenas a que contém o número do pedido
        linha = page.locator("tbody tr").filter(has_text=pedido_numero).first

        # Garante que a linha carregou na tela
        linha.wait_for(state="visible", timeout=15000)

        # 2. Localiza o botão dentro dessa linha específica
        # Baseado no HTML que você mandou antes: <button class="btn-invisible dropdown-toggle">
        botao_3_pontos = linha.locator("button.dropdown-toggle").first

        # 3. Traz o botão para a tela (scroll)
        botao_3_pontos.scroll_into_view_if_needed()
        page.wait_for_timeout(500)  # Estabiliza a tela após o scroll

        # 4. Clica com força bruta do Playwright (ignora se tiver algo invisível na frente)
        logger.info("Clicando nos 3 pontinhos...")
        botao_3_pontos.click(force=True)

        # Pausa obrigatória para a animação do menu abrir na tela
        page.wait_for_timeout(1000)

    def emitir_e_baixar_arquivos(self, pedido_numero: str, pasta_cliente: Path):
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=False, slow_mo=50)
            context = browser.new_context(viewport={"width": 1366, "height": 768})
            page = context.new_page()

            try:
                # LOGIN
                page.goto(f"{self.base_url}/login")
                page.fill('input[type="text"], input[type="email"]', get_bling_user())
                page.fill('input[type="password"], input[name="senha"]', get_bling_pass())
                page.click('button[type="submit"], #btn-login')
                page.wait_for_load_state("networkidle")

                # LISTA DE VENDAS
                page.goto(f"{self.base_url}/vendas.php#list")
                # Espera a tabela principal do Bling carregar
                page.wait_for_selector("#datatable tbody, table tbody", timeout=20000)

                # --- AÇÃO 1: GERAR NOTA ---
                self.abrir_menu_de_acoes(page, pedido_numero)

                # Agora que o menu está aberto, clica na opção
                page.locator("a", has_text="Gerar nota fiscal").first.click(force=True)

                # Aguarda redirecionamento para o faturamento
                page.wait_for_url("**/notas.fiscais.php*", timeout=30000)
                page.locator('button:has-text("Salvar")').click()

                try:
                    page.wait_for_selector('button:has-text("Sim"), button:has-text("Emitir")', timeout=5000).click()
                except:
                    pass
                page.wait_for_selector(".alert-success", timeout=60000)

                # Salva arquivos XML e DANFE
                pasta_final = pasta_cliente / f"Pedido_{pedido_numero}"
                pasta_final.mkdir(parents=True, exist_ok=True)

                with page.expect_download() as d:
                    page.locator("a", has_text="XML").first.click()
                d.value.save_as(pasta_final / "nfe.xml")

                with page.expect_download() as d:
                    page.locator("a", has_text="PDF").first.click()
                d.value.save_as(pasta_final / "danfe.pdf")

                # --- AÇÃO 2: BOLETO ---
                logger.info("Voltando para a lista para gerar o boleto...")
                page.goto(f"{self.base_url}/vendas.php#list")
                page.wait_for_selector("#datatable tbody, table tbody", timeout=20000)

                # Abre o menu novamente
                self.abrir_menu_de_acoes(page, pedido_numero)

                # Estrutura correta para baixar após clicar no menu
                # Desativado para evitar emitir boleto via BLing (custo maior doq sicredi)
                #with page.expect_download(timeout=15000) as d:
                #    page.locator("a", has_text="Imprimir boleto").first.click(force=True)
                #d.value.save_as(pasta_final / "boleto.pdf")

                logger.info("✅ Sucesso total!")
                return pasta_final

            except Exception as e:
                logger.error(f"Erro na execução: {e}")
                page.screenshot(path=f"erro_critico_{pedido_numero}.png")
                return None
            finally:
                browser.close()