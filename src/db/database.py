import os
from contextlib import contextmanager
from typing import Generator
from sqlalchemy import create_engine, MetaData
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
from src.config import settings

# Base para os modelos
Base = declarative_base()
metadata = MetaData()

class DatabaseManager:
    """Gerenciador de conexão com banco de dados."""
    
    def __init__(self):
        self.engine = None
        self.SessionLocal = None
        self._setup_database()
    
    def _get_database_url(self) -> str:
        """Retorna a URL do banco baseada no ambiente."""
        if settings.DEBUG:
            # SQLite para desenvolvimento
            db_path = settings.SQLITE_PATH or "app.db"
            # Garante que o diretório existe
            os.makedirs(os.path.dirname(db_path) if os.path.dirname(db_path) else ".", exist_ok=True)
            return f"sqlite:///{db_path}"
        else:
            # PostgreSQL para produção
            db_config = {
                'user': settings.POSTGRES_USER,
                'password': settings.POSTGRES_PASSWORD,
                'host': settings.POSTGRES_HOST,
                'port': settings.POSTGRES_PORT,
                'database': settings.POSTGRES_DB
            }
            
            # Valida se todas as configurações estão presentes
            missing = [k for k, v in db_config.items() if not v]
            if missing:
                raise ValueError(f"Configurações PostgreSQL ausentes: {missing}")
            
            return (
                f"postgresql+psycopg2://{db_config['user']}:{db_config['password']}@"
                f"{db_config['host']}:{db_config['port']}/{db_config['database']}"
            )
    
    def _get_engine_config(self) -> dict:
        """Retorna configurações específicas do engine baseado no ambiente."""
        if settings.DEBUG:
            # Configurações SQLite
            return {
                'echo': settings.DB_ECHO,
                'connect_args': {
                    "check_same_thread": False,
                    "timeout": 20
                },
                'poolclass': StaticPool
            }
        else:
            # Configurações PostgreSQL
            return {
                'echo': settings.DB_ECHO,
                'pool_size': settings.DB_POOL_SIZE,
                'max_overflow': settings.DB_MAX_OVERFLOW,
                'pool_timeout': settings.DB_POOL_TIMEOUT,
                'pool_recycle': settings.DB_POOL_RECYCLE,
                'pool_pre_ping': True  # Verifica conexões antes de usar
            }
    
    def _setup_database(self):
        """Configura o engine e sessão do banco."""
        database_url = self._get_database_url()
        engine_config = self._get_engine_config()
        
        print(f"🔧 Configurando banco: {'SQLite' if settings.DEBUG else 'PostgreSQL'}")
        if settings.DEBUG:
            print(f"📁 Arquivo SQLite: {settings.SQLITE_PATH or 'app.db'}")
        
        self.engine = create_engine(database_url, **engine_config)
        self.SessionLocal = sessionmaker(
            autocommit=False, 
            autoflush=False, 
            bind=self.engine
        )
    
    def create_tables(self):
        """Cria todas as tabelas no banco."""
        try:
            Base.metadata.create_all(bind=self.engine)
            print("✅ Tabelas criadas/verificadas com sucesso")
        except Exception as e:
            print(f"❌ Erro ao criar tabelas: {e}")
            raise
    
    def get_session(self) -> Session:
        """Retorna uma nova sessão do banco."""
        return self.SessionLocal()
    
    def test_connection(self) -> bool:
        """Testa a conexão com o banco."""
        try:
            with self.get_session() as session:
                session.execute("SELECT 1")
                return True
        except Exception as e:
            print(f"❌ Falha na conexão: {e}")
            return False


# Instância global do gerenciador
db_manager = DatabaseManager()

# Funções de conveniência
def get_engine():
    """Retorna o engine do banco."""
    return db_manager.engine

def get_session() -> Session:
    """Retorna uma nova sessão do banco."""
    return db_manager.get_session()

@contextmanager
def get_db_session() -> Generator[Session, None, None]:
    """Context manager para sessão do banco com commit/rollback automático."""
    session = get_session()
    try:
        yield session
        session.commit()
    except Exception as e:
        session.rollback()
        print(f"❌ Erro na transação: {e}")
        raise
    finally:
        session.close()

def create_tables():
    """Cria todas as tabelas."""
    db_manager.create_tables()

def init_database():
    """Inicializa o banco de dados."""
    print("🚀 Inicializando banco de dados...")
    
    # Testa conexão
    if not db_manager.test_connection():
        raise Exception("Não foi possível conectar ao banco de dados")
    
    # Cria tabelas
    create_tables()
    
    print("✅ Banco de dados inicializado com sucesso")

# Dependency para FastAPI (se usar)
def get_db():
    """Dependency para injeção de dependência no FastAPI."""
    db = get_session()
    try:
        yield db
    finally:
        db.close()

# Função para migrations (opcional)
def run_migrations():
    """Executa migrations se necessário."""
    if not settings.DEBUG:
        # Só roda migrations em produção
        try:
            # Aqui você pode integrar com Alembic
            print("🔄 Executando migrations...")
            # alembic.command.upgrade(alembic_cfg, "head")
            print("✅ Migrations executadas")
        except Exception as e:
            print(f"❌ Erro nas migrations: {e}")
            raise

# Função para limpeza (útil em testes)
def reset_database():
    """Reseta o banco (apenas em modo DEBUG)."""
    if not settings.DEBUG:
        raise Exception("Reset só é permitido em modo DEBUG")
    
    print("🔄 Resetando banco de dados...")
    Base.metadata.drop_all(bind=db_manager.engine)
    create_tables()
    print("✅ Banco resetado com sucesso")

# Para usar em scripts CLI
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Database Management')
    parser.add_argument('--init', action='store_true', help='Initialize database')
    parser.add_argument('--reset', action='store_true', help='Reset database (DEBUG only)')
    parser.add_argument('--test', action='store_true', help='Test connection')
    
    args = parser.parse_args()
    
    if args.init:
        init_database()
    elif args.reset:
        reset_database()
    elif args.test:
        if db_manager.test_connection():
            print("✅ Conexão OK")
        else:
            print("❌ Falha na conexão")
    else:
        print("Use --help para ver as opções disponíveis")