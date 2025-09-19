import redis
from uuid import UUID
from src.config import settings

# Conexão com Redis
redis_client = redis.Redis(
    host=settings.REDIS_URL,
    port=settings.REDIS_PORT,
    db=settings.REDIS_DB,
    decode_responses=True
    )

def set_cache(key: str, value: UUID | None):
    """Grava valor no cache"""
    redis_client.sadd(key, value)
    if value is None:
        return print(f'Cache key: {key} created!')
    else:
        return print(f'Post: {value} created!')

def get_cache(key: str, value: UUID | None):
    """Busca valor do cache"""
    cached = redis_client.sismember(key, value)
    return cached

def list_cache():
    """Lista chaves do cache"""
    cached_list = redis_client.keys("*")
    return print("Chaves no Redis:", cached_list)

def key_cache_exists(key):
    """Lista chaves do cache"""
    key_cache_result = redis_client.exists(key)
    return bool(key_cache_result)

def health_cache():
    """Teste simples de ping""" 
    pong = redis_client.ping()
    return print("Ping:", pong)

if __name__ == '__main__' and settings.DEBUG:
    def test_redis():
        # Teste simples de ping
        health_cache()
        
        # Teste de chaves existentes
        list_cache()

    test_redis()