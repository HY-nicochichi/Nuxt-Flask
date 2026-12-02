from typing import Any, Literal
from os import environ
from datetime import timedelta
from src.extensions.jwt import TokenType

class Config:
    MAX_CONTENT_LENGTH: int = 1024
    JWT_SECRET_KEY: str = environ['JWT_SECRET_KEY']
    ORM_ENGINE_OPTIONS: dict[str, Any] = {
        'pool_size': int(environ['APP_CONCURRENCY']),
        'max_overflow': 0,
        'pool_timeout': 5,
        'pool_recycle': 300,
        'pool_pre_ping': True
    }

class ServerConfig(Config):
    ORM_ENGINE_URL: str = environ['ORM_ENGINE_URL']
    JWT_EXPIRES: dict[TokenType, timedelta] = {
        'access': timedelta(minutes=15.0), 'refresh': timedelta(days=14.0)
    }

class TestConfig(Config):
    TESTING: bool = True
    ORM_ENGINE_URL: str = f'{environ['ORM_ENGINE_URL']}_test'
    JWT_EXPIRES: dict[TokenType, timedelta] = {
        'access': timedelta(seconds=3.0), 'refresh': timedelta(seconds=10.0)
    }

type Mode = Literal['server', 'test']

configs: dict[Mode, Config] = {'server': ServerConfig(), 'test': TestConfig()}
