from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, field_validator, model_validator
from typing import Optional


class Settings(BaseSettings):
    """Configurações da aplicação usando Pydantic Settings."""

    model_config = SettingsConfigDict(
        # Arquivo .env será carregado automaticamente
        env_file = ".env",
        env_file_encoding = "utf-8",
        case_sensitive = True,
        
        # Permite campos extras (útil para configurações específicas)
        extra = "ignore"
    )
    
    # Configuração geral
    DEBUG: bool = Field(default=False, description="Modo debug")
    APP_NAME: str = Field(default="Post Scraper", description="Nome da aplicação")
    VERSION: str = Field(default="1.0.0", description="Versão da aplicação")
    
    # Configurações SQLite (desenvolvimento)
    SQLITE_PATH: str = Field(default="data/app.db", description="Caminho do arquivo SQLite")
    
    # Configurações PostgreSQL (produção)
    POSTGRES_HOST: str = Field(default="localhost", description="Host PostgreSQL")
    POSTGRES_PORT: int = Field(default=5432, description="Porta PostgreSQL")
    POSTGRES_DB: str = Field(default="", description="Nome do banco PostgreSQL")
    POSTGRES_USER: str = Field(default="", description="Usuário PostgreSQL")
    POSTGRES_PASSWORD: str = Field(default="", description="Senha PostgreSQL")
    
    # Configurações de conexão do banco
    DB_ECHO: bool = Field(default=False, description="Log de queries SQL")
    DB_POOL_SIZE: int = Field(default=5, description="Tamanho do pool de conexões")
    DB_MAX_OVERFLOW: int = Field(default=10, description="Overflow máximo do pool")
    DB_POOL_TIMEOUT: int = Field(default=30, description="Timeout do pool (segundos)")
    DB_POOL_RECYCLE: int = Field(default=3600, description="Recycle do pool (segundos)")
    
    # Configurações de cache
    CACHE_ENABLED: bool = Field(default=True, description="Habilita cache")
    CACHE_TTL: int = Field(default=3600, description="TTL do cache (segundos)")
    REDIS_URL: Optional[str] = Field(default=None, description="URL do Redis")
    REDIS_PORT: Optional[str] = Field(default=None, description="Porta do Redis")
    REDIS_DB: Optional[str] = Field(default=None, description="Nome do banco do Redis")

    
    # Configurações do Playwright
    PLAYWRIGHT_HEADLESS: Optional[bool] = Field(default=None, description="Modo headless do Playwright")
    PLAYWRIGHT_TIMEOUT: int = Field(default=30000, description="Timeout do Playwright (ms)")
    PLAYWRIGHT_SLOW_MO: int = Field(default=0, description="Slow motion do Playwright (ms)")
    
    # Configurações de scraping
    SCRAPING_DELAY: int = Field(default=1, description="Delay entre requests (segundos)")
    MAX_RETRY_ATTEMPTS: int = Field(default=3, description="Tentativas máximas de retry")
    USER_AGENT: str = Field(
        default="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
        description="User agent para scraping"
    )
    
    # Configurações de logging
    LOG_LEVEL: str = Field(default="INFO", description="Nível de log")
    LOG_FORMAT: str = Field(
        default="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        description="Formato do log"
    )
    LOG_FILE: Optional[str] = Field(default=None, description="Arquivo de log")
    
    # URLs de times (exemplo)
    DEFAULT_TEAMS: dict = Field(
        default={
            "atletico-mg": "https://ge.globo.com/futebol/times/atletico-mg/",
            "flamengo": "https://ge.globo.com/futebol/times/flamengo/",
            "palmeiras": "https://ge.globo.com/futebol/times/palmeiras/",
            "santos": "https://ge.globo.com/futebol/times/santos/",
        },
        description="URLs padrão dos times"
    )
    
    @field_validator("LOG_LEVEL")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Valida o nível de log."""
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if v.upper() not in valid_levels:
            raise ValueError(f"Log level deve ser um de: {valid_levels}")
        return v.upper()
    
    @model_validator(mode="after")
    def validate_model(self) -> "Settings":
        """Validações que dependem de múltiplos campos."""
        # Define headless baseado no DEBUG se não especificado
        if self.PLAYWRIGHT_HEADLESS is None:
            self.PLAYWRIGHT_HEADLESS = not self.DEBUG
        
        # Valida configurações PostgreSQL em produção
        if not self.DEBUG:
            postgres_fields = {
                "POSTGRES_USER": self.POSTGRES_USER,
                "POSTGRES_DB": self.POSTGRES_DB,
                "POSTGRES_PASSWORD": self.POSTGRES_PASSWORD
            }
            missing = [field for field, value in postgres_fields.items() if not value]
            if missing:
                raise ValueError(f"Em produção, configurações PostgreSQL são obrigatórias: {missing}")
        
        return self
    
    def get_database_url(self) -> str:
        """Retorna a URL do banco baseada no ambiente."""
        if self.DEBUG:
            return f"sqlite:///{self.SQLITE_PATH}"
        else:
            return (
                f"postgresql+psycopg2://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@"
                f"{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
            )
    
    def is_sqlite(self) -> bool:
        """Retorna True se estiver usando SQLite."""
        return self.DEBUG
    
    def is_postgresql(self) -> bool:
        """Retorna True se estiver usando PostgreSQL."""
        return not self.DEBUG


# Instância global das configurações
settings = Settings()

# Função para recarregar configurações (útil em testes)
def reload_settings():
    """Recarrega as configurações."""
    global settings
    settings = Settings()
    return settings

# Função para debug das configurações
def print_settings():
    """Imprime as configurações (ocultando senhas)."""
    config_dict = settings.model_dump()
    
    # Oculta informações sensíveis
    sensitive_fields = ["POSTGRES_PASSWORD", "REDIS_URL"]
    for field in sensitive_fields:
        if field in config_dict and config_dict[field]:
            config_dict[field] = "***"
    
    print("🔧 Configurações atuais:")
    for key, value in config_dict.items():
        print(f"  {key}: {value}")
    
    print(f"\n📊 Ambiente: {'Desenvolvimento (SQLite)' if settings.DEBUG else 'Produção (PostgreSQL)'}")
    print(f"🗄️  Database URL: {settings.get_database_url()}")


if __name__ == "__main__":
    print_settings()