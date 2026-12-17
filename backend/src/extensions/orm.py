from typing import cast
from collections.abc import Generator
from contextlib import contextmanager
from flask import Flask, g
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.exc import IntegrityError
from psycopg import DatabaseError

class ORMapper:
    def __init__(self, app: Flask|None = None) -> None:
        if app is not None:
            self.init_app(app)

    def init_app(self, app: Flask) -> None:
        self.engine: Engine = create_engine(
            app.config['ORM_ENGINE_URL'], **app.config['ORM_ENGINE_OPTIONS']
        )
        self._sessionmaker: sessionmaker[Session] = sessionmaker(self.engine)
        app.teardown_appcontext(self.remove_session)
        app.extensions['orm'] = self

    @contextmanager
    def transaction(self) -> Generator[None, None, None]:
        try:
            yield
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise

    @property
    def session(self) -> Session:
        if 'orm_session' not in g:
            g.orm_session = self._sessionmaker()
        return cast(Session, g.orm_session)

    @staticmethod
    def remove_session(e: BaseException|None = None) -> None:
        session: Session|None = g.pop('orm_session', None)
        if session is not None:
            session.close()

    @staticmethod
    def get_constraint_name(e: IntegrityError) -> str|None:
        if isinstance(e.orig, DatabaseError):
            return e.orig.diag.constraint_name
