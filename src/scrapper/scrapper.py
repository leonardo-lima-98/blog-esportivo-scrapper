"""
Gerenciador do Playwright para web scraping.
"""

from contextlib import contextmanager
from typing import Generator, List, Optional, Dict, Any
from playwright.sync_api import sync_playwright, Browser, BrowserContext, Page
from src.config import settings


class PlaywrightManager:
    """Gerenciador de instâncias do Playwright."""
    
    def __init__(self):
        self.playwright = None
        self.browser = None
        
    def _get_browser_config(self) -> Dict[str, Any]:
        """Retorna configurações do browser baseado no ambiente."""
        config = {
            "headless": settings.PLAYWRIGHT_HEADLESS,
            "timeout": settings.PLAYWRIGHT_TIMEOUT,
            "slow_mo": settings.PLAYWRIGHT_SLOW_MO if settings.DEBUG else 0,
        }
        
        # Configurações específicas para produção
        if not settings.DEBUG:
            config.update({
                "args": [
                    "--no-sandbox",
                    "--disable-setuid-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-gpu",
                    "--no-first-run",
                    "--no-zygote",
                    "--single-process",  # Para ambientes com pouca memória
                ]
            })
        
        return config
    
    def _get_context_config(self) -> Dict[str, Any]:
        """Retorna configurações do contexto."""
        return {
            # "user_agent": settings.USER_AGENT,
            "viewport": {"width": 1900, "height": 1000},
            "ignore_https_errors": True,
            "java_script_enabled": True,
            "accept_downloads": False,  # Segurança
            "extra_http_headers": {
                "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8"
            }
        }
    
    def start_playwright(self) -> None:
        """Inicia o Playwright e browser."""
        if self.playwright is None:
            self.playwright = sync_playwright().start()
            
        if self.browser is None:
            browser_config = self._get_browser_config()
            self.browser = self.playwright.chromium.launch(**browser_config)
            
            if settings.DEBUG:
                print(f"🌐 Browser iniciado - Headless: {browser_config['headless']}")
    
    def stop_playwright(self) -> None:
        """Para o Playwright e browser."""
        if self.browser:
            self.browser.close()
            self.browser = None
            
        if self.playwright:
            self.playwright.stop()
            self.playwright = None
            
        if settings.DEBUG:
            print("🔒 Browser fechado")
    
    def create_context(self) -> BrowserContext:
        """Cria um novo contexto do browser."""
        if not self.browser:
            raise RuntimeError("Browser não foi iniciado. Chame start_playwright() primeiro.")
            
        context_config = self._get_context_config()
        return self.browser.new_context(**context_config)
    
    def create_page(self, context: Optional[BrowserContext] = None) -> Page:
        """Cria uma nova página."""
        if context is None:
            context = self.create_context()
            
        page = context.new_page()
        
        # Configurações da página
        page.set_default_timeout(settings.PLAYWRIGHT_TIMEOUT)
        
        # Intercepta console logs em modo DEBUG
        if settings.DEBUG:
            page.on("console", lambda msg: print(f"🔍 Console: {msg.text}"))
            page.on("pageerror", lambda error: print(f"❌ Page Error: {error}"))
        
        return page


# Instância global
pw_manager = PlaywrightManager()


# Context Managers para uso fácil
@contextmanager
def get_playwright_browser() -> Generator[Browser, None, None]:
    """Context manager para browser do Playwright."""
    pw_manager.start_playwright()
    try:
        yield pw_manager.browser
    finally:
        pw_manager.stop_playwright()


@contextmanager
def get_playwright_context() -> Generator[BrowserContext, None, None]:
    """Context manager para contexto do Playwright."""
    pw_manager.start_playwright()
    context = pw_manager.create_context()
    try:
        yield context
    finally:
        context.close()


@contextmanager
def get_playwright_page() -> Generator[Page, None, None]:
    """Context manager para página do Playwright."""
    pw_manager.start_playwright()
    context = pw_manager.create_context()
    page = pw_manager.create_page(context)
    try:
        yield page
    finally:
        context.close()


# Funções de conveniência
def create_browser_session():
    """Cria uma sessão completa do browser (manual)."""
    pw_manager.start_playwright()
    return pw_manager.browser


def close_browser_session():
    """Fecha a sessão do browser (manual)."""
    pw_manager.stop_playwright()


def navigate_with_retry(
        page: Page,
        url: str,
        max_retries: int = settings.MAX_RETRY_ATTEMPTS
    ) -> bool:
    """Navega para URL com retry automático."""
    for attempt in range(max_retries):
        try:
            print(f"🌐 Tentativa {attempt + 1}: {url}")
            page.goto(url, wait_until="domcontentloaded")
            return True
            
        except Exception as e:
            print(f"⚠️  Tentativa {attempt + 1} falhou: {e}")
            if attempt < max_retries - 1:
                import time
                time.sleep(settings.SCRAPING_DELAY * (attempt + 1))  # Backoff exponencial
            else:
                print(f"❌ Falha após {max_retries} tentativas")
                return False
    
    return False


# Função para configurar interceptação de requests (opcional)
def setup_request_interception(
        page: Page,
        block_resources: bool = True
    ):
    """Configura interceptação para otimizar performance."""
    if not block_resources:
        return
    
    def handle_request(request):
        # Bloqueia recursos desnecessários em produção
        resource_type = request.resource_type
        if resource_type in ["image", "media", "font", "stylesheet"] and not settings.DEBUG:
            request.abort()
        else:
            request.continue_()
    
    page.route("**/*", handle_request)


# Para debug e testes
def screenshot_page(page: Page, filename: str = "debug_screenshot.png"):
    """Tira screenshot da página atual (apenas em DEBUG)."""
    if settings.DEBUG:
        try:
            page.screenshot(path=filename)
            print(f"📸 Screenshot salvo: {filename}")
        except Exception as e:
            print(f"❌ Erro ao salvar screenshot: {e}")


def print_page_info(page: Page):
    """Imprime informações da página atual (apenas em DEBUG)."""
    if settings.DEBUG:
        print(f"📄 Título: {page.title()}")
        print(f"🔗 URL: {page.url}")


# Cleanup automático em caso de erro
import atexit
atexit.register(lambda: pw_manager.stop_playwright())