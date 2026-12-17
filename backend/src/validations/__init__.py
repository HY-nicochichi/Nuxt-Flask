from typing import Any, TypedDict, LiteralString, Concatenate, cast, get_type_hints
from collections.abc import Callable
from functools import wraps
from re import fullmatch
from pydantic import BaseModel, ValidationError
from pydantic_core import PydanticCustomError
from flask import Response, make_response, request
from src import ReqHandler

type DataReqHandler[T: BaseModel] = Callable[Concatenate[T, ...], Response]

class ErrorInfo(TypedDict):
    input: Any
    loc: tuple[int|str, ...]
    msg: str

def validate_json[T: BaseModel](func: DataReqHandler[T]) -> ReqHandler:
    Schema = cast(type[T], get_type_hints(func)['data'])
    @wraps(func)
    def decorated(*args, **kwargs) -> Response:
        try:
            data: T = Schema.model_validate(request.get_json())
        except ValidationError as e:
            errors: list[ErrorInfo] = [
                ErrorInfo(input=error['input'], loc=error['loc'], msg=error['msg'])
                for error in e.errors()
            ]
            return make_response({'msg': 'Validation failed', 'errors': errors}, 422)
        return func(data, *args, **kwargs)
    return decorated

type ValidationFunc = Callable[[str], str]

def lower_str(func: ValidationFunc) -> ValidationFunc:
    def _lower_str(val: str) -> str:
        return func(val).lower()
    return _lower_str

def validate_str(regex: str, message: LiteralString) -> ValidationFunc:
    def _validate_str(val: str) -> str:
        if not fullmatch(regex, val):
            raise PydanticCustomError('value_error', message)
        return val
    return _validate_str

validate_email: ValidationFunc = validate_str(
    r'^(?=.{6,100}$)[a-zA-Z0-9._+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$',
    'Email must be 6-100 characters and in a standard email format'
)
validate_password: ValidationFunc = validate_str(
    r'^(?=.{15,75}$)(?=.*[a-zA-Z])(?=.*[0-9])[\x21-\x7E]+$',
    'Password must be 15-75 characters and include letters and numbers'
)
validate_name: ValidationFunc = validate_str(
    r'^.{1,30}$', 'Name must be 1-30 characters'
)
