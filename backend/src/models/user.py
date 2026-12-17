from typing import Self, Any, cast
from uuid import UUID
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column
from werkzeug.local import LocalProxy
from src.extensions import jwt
from src.models import AppModel

pwd_hasher = PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1)

class User(AppModel):
    __tablename__ = 'users'
    email: Mapped[str] = mapped_column(String(100), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    name: Mapped[str] = mapped_column(String(30))

    @staticmethod
    def with_hashed_password(data: dict[str, Any]) -> dict[str, Any]:
        _data: dict[str, Any] = data.copy()
        if 'password' in _data:
            _data['password_hash'] = pwd_hasher.hash(_data.pop('password'))
        return _data

    @classmethod
    def authenticate(cls, email: str, password: str) -> Self|None:
        user: Self|None = cls.find_by(email=email)
        if user:
            if user.check_password(password):
                return user
        else:
            pwd_hasher.hash('Fake Hash Process')

    @classmethod
    def create(cls, **kwargs) -> Self:
        return super().create(**cls.with_hashed_password(kwargs))

    def update(self, **kwargs) -> None:
        super().update(**self.with_hashed_password(kwargs))

    def to_dict(
        self, include: set[str]|None = None, exclude: set[str]|None = None
    ) -> dict[str, Any]:
        return super().to_dict(include, (exclude or set())|{'password_hash'})

    def check_password(self, password: str) -> bool:
        try:
            return pwd_hasher.verify(self.password_hash, password)
        except VerifyMismatchError:
            return False

@jwt.user_loader
def load_user(identity: str) -> User|None:
    try:
        return User.find_by(id=UUID(identity))
    except ValueError:
        return None

current_user = cast(User, LocalProxy(jwt.get_current_user))
