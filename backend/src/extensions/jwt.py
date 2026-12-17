from typing import Any, Literal
from collections.abc import Callable
from functools import wraps
from datetime import datetime, timedelta
from flask import Flask, Response, make_response, g, request
from jwt import InvalidTokenError, decode, encode
from pydantic import BaseModel, ValidationError
from src import ReqHandler, utc_now

type TokenType = Literal['access', 'refresh']

type UserLoader = Callable[[str], Any|None]

class Payload(BaseModel):
    type: TokenType
    sub: str
    exp: datetime

class JWTError(Exception):
    msg: str
    www_authenticate: str

class AuthorizationHeaderError(JWTError):
    msg: str = 'Authorization header missing or invalid'
    www_authenticate: str = 'Bearer'

class TokenError(JWTError):
    msg: str = 'Token expired or invalid'
    www_authenticate: str = 'Bearer error="invalid_token"'

class JWTAuth:
    def __init__(self, app: Flask|None = None) -> None:
        self._user_loader: UserLoader|None = None
        if app is not None:
            self.init_app(app)

    def init_app(self, app: Flask) -> None:
        self._secret_key: str = app.config['JWT_SECRET_KEY']
        self._expires: dict[TokenType, timedelta] = app.config['JWT_EXPIRES']
        app.register_error_handler(JWTError, self.handle_jwt_error)
        app.extensions['jwt'] = self

    def required(self, type: TokenType) -> Callable[[ReqHandler], ReqHandler]:
        def _required(func: ReqHandler) -> ReqHandler:
            @wraps(func)
            def decorated(*args, **kwargs) -> Response:
                if self._user_loader is None:
                    raise RuntimeError('JWTAuth user loader not set')
                authorization: str = request.headers.get('Authorization', '')
                auth_info: list[str] = authorization.split()
                if len(auth_info) != 2 or auth_info[0].lower() != 'bearer':
                    raise AuthorizationHeaderError
                payload: Payload = self.decode(auth_info[1])
                if payload.type != type:
                    raise TokenError
                user: Any|None = self._user_loader(payload.sub)
                if user is None:
                    raise TokenError
                g.current_user = user
                return func(*args, **kwargs)
            return decorated
        return _required

    def create(self, type: TokenType, identity: str) -> str:
        payload = Payload(type=type, sub=identity, exp=utc_now() + self._expires[type])
        return encode(payload.model_dump(), self._secret_key, 'HS256')

    def decode(self, token: str) -> Payload:
        try:
            return Payload.model_validate(decode(token, self._secret_key, ['HS256']))
        except InvalidTokenError, ValidationError:
            raise TokenError

    def user_loader(self, func: UserLoader) -> UserLoader:
        self._user_loader = func
        return func

    @staticmethod
    def get_current_user() -> Any:
        current_user: Any|None = g.get('current_user')
        if current_user is None:
            raise RuntimeError('g.current_user not set')
        return current_user

    @staticmethod
    def handle_jwt_error(e: JWTError) -> Response:
        return make_response(
            {'msg': e.msg}, 401, {'WWW-Authenticate': e.www_authenticate}
        )
