from typing import Literal
from uuid import UUID
from collections.abc import Callable
from functools import wraps
from flask import Flask
from flask.testing import FlaskClient
from src.models import AppModel
from src.core import create_app
from src.extensions import orm, jwt
from src.extensions.jwt import TokenType

app: Flask = create_app('test')
client: FlaskClient = app.test_client()

def isolated_test_env(func: Callable[..., None]) -> Callable[..., None]:
    @wraps(func)
    def decorated(*args, **kwargs) -> None:
        with app.app_context():
            try:
                AppModel.metadata.create_all(orm.engine)
                func(*args, **kwargs)
            finally:
                orm.remove_session()
                AppModel.metadata.drop_all(orm.engine)
    return staticmethod(decorated)

def create_db_data[T: AppModel](model: type[T], **kwargs) -> T:
    with orm.transaction():
        instance: T = model.create(**kwargs)
    orm.session.refresh(instance)
    return instance

type UserData = dict[Literal['email', 'password', 'name'], str]

user_data1: UserData = {
    'email': 'taro@email.com', 'password': 'TaroPassword123', 'name': 'Taro'
}
user_data2: UserData = {
    'email': 'jiro@email.com', 'password': 'JiroPassword123', 'name': 'Jiro'
}

def auth_header(type: TokenType, id: UUID) -> dict[str, str]:
    return {'Authorization': f'Bearer {jwt.create(type, str(id))}'}

json_header: dict[str, str] = {'Content-Type': 'application/json'}
