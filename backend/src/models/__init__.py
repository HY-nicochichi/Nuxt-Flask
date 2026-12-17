from typing import Self, Any, cast
from collections.abc import Callable
from datetime import datetime
from uuid import UUID, uuid7
from sqlalchemy import (
    MetaData, ColumnElement, Select, select, insert, update, delete, inspect
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from src.extensions import orm
from src import utc_now

type QueryFunc[T] = Callable[[Select[T]], Select[T]]

class AppModel(DeclarativeBase):
    __abstract__ = True
    metadata = MetaData(naming_convention={
        'ix': 'ix_%(column_0_label)s',
        'uq': 'uq_%(table_name)s_%(column_0_name)s',
        'ck': 'ck_%(table_name)s_%(constraint_name)s',
        'fk': 'fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s',
        'pk': 'pk_%(table_name)s'
    })

    id: Mapped[UUID] = mapped_column(default=uuid7, primary_key=True)
    created: Mapped[datetime] = mapped_column(default=utc_now)
    updated: Mapped[datetime] = mapped_column(default=utc_now, onupdate=utc_now)

    @classmethod
    def all(cls, *args: QueryFunc[Self]) -> list[Self]:
        statement: Select[Self] = select(cls)
        for arg in args:
            statement = arg(statement)
        return cast(list[Self], orm.session.scalars(statement).unique().all())

    @classmethod
    def calc[T](cls, element: ColumnElement[T], *args: QueryFunc[T]) -> T|None:
        statement: Select[T] = select(element).select_from(cls)
        for arg in args:
            statement = arg(statement)
        return orm.session.scalar(statement)

    @classmethod
    def bulk_create(cls, data_list: list[dict[str, Any]]) -> list[UUID]:
        now: datetime = utc_now()
        _data_list: list[dict[str, Any]] = [
            {'id': uuid7(), 'created': now, 'updated': now, **data}
            for data in data_list
        ]
        orm.session.execute(insert(cls), _data_list)
        return [data['id'] for data in _data_list]

    @classmethod
    def bulk_update(cls, data_list: list[dict[str, Any]]) -> None:
        now: datetime = utc_now()
        _data_list: list[dict[str, Any]] = [
            {'updated': now, **data} for data in data_list
        ]
        orm.session.execute(update(cls), _data_list)

    @classmethod
    def bulk_delete(cls, id_list: list[UUID]) -> None:
        orm.session.execute(delete(cls).where(cls.id.in_(id_list)))

    @classmethod
    def find_by(cls, **kwargs) -> Self|None:
        return orm.session.scalars(select(cls).filter_by(**kwargs)).one_or_none()

    @classmethod
    def create(cls, **kwargs) -> Self:
        instance: Self = cls(**kwargs)
        orm.session.add(instance)
        orm.session.flush()
        return instance

    def update(self, **kwargs) -> None:
        for key, val in kwargs.items():
            setattr(self, key, val)
        orm.session.flush()

    def delete(self) -> None:
        orm.session.delete(self)
        orm.session.flush()

    def to_dict(
        self, include: set[str]|None = None, exclude: set[str]|None = None
    ) -> dict[str, Any]:
        keys: set[str] = set(inspect(self).mapper.column_attrs.keys())
        if include:
            keys &= include
        if exclude:
            keys -= exclude
        return {key: getattr(self, key) for key in keys}

class Q:
    @staticmethod
    def where[T](*args, **kwargs) -> QueryFunc[T]:
        def _where(statement: Select[T]) -> Select[T]:
            if args:
                statement = statement.where(*args)
            if kwargs:
                statement = statement.filter_by(**kwargs)
            return statement
        return _where

    @staticmethod
    def offset_limit[T](
        offset: int|None = None, limit: int|None = None
    ) -> QueryFunc[T]:
        def _offset_limit(statement: Select[T]) -> Select[T]:
            if offset:
                statement = statement.offset(offset)
            if limit:
                statement = statement.limit(limit)
            return statement
        return _offset_limit

    @staticmethod
    def order_by[T](*args) -> QueryFunc[T]:
        def _order_by(statement: Select[T]) -> Select[T]:
            return statement.order_by(*args)
        return _order_by

    @staticmethod
    def group_by[T](*args) -> QueryFunc[T]:
        def _group_by(statement: Select[T]) -> Select[T]:
            return statement.group_by(*args)
        return _group_by

    @staticmethod
    def having[T](*args) -> QueryFunc[T]:
        def _having(statement: Select[T]) -> Select[T]:
            return statement.having(*args)
        return _having

    @staticmethod
    def join[T](*args, **kwargs) -> QueryFunc[T]:
        def _join(statement: Select[T]) -> Select[T]:
            return statement.join(*args, **kwargs)
        return _join

    @staticmethod
    def options[T](*args) -> QueryFunc[T]:
        def _options(statement: Select[T]) -> Select[T]:
            return statement.options(*args)
        return _options
