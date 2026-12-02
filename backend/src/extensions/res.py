from flask import Flask, Response, make_response
from werkzeug.exceptions import HTTPException

class Res(Response):
    default_mimetype = None

class ResSetup:
    def __init__(self, app: Flask|None = None) -> None:
        if app is not None:
            self.init_app(app)

    def init_app(self, app: Flask) -> None:
        app.register_error_handler(HTTPException, self.handle_http_exc)
        app.response_class = Res
        app.extensions['res'] = self

    @staticmethod
    def handle_http_exc(e: HTTPException) -> Response:
        return make_response({'msg': e.name}, e.code or 500)
