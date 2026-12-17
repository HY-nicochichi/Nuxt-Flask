from typing import Any
from flask import Blueprint, Response, make_response
from sqlalchemy.exc import IntegrityError
from src.models.user import User, current_user
from src.validations import validate_json
from src.validations.user import CreateUser, UpdateMe
from src.extensions import orm, jwt

USER_ROUTE: str = '/users'
bp_user = Blueprint('bp_user', __name__, url_prefix=USER_ROUTE)

@bp_user.post('')
@validate_json
def create_user(data: CreateUser) -> Response:
    try:
        with orm.transaction():
            User.create(**data.model_dump())
        return make_response('', 201, {'Location': f'{USER_ROUTE}/me'})
    except IntegrityError as e:
        if orm.get_constraint_name(e) == 'uq_users_email':
            return make_response({'msg': 'Email already taken'}, 409)
        raise

@bp_user.get('/me')
@jwt.required('access')
def get_me() -> Response:
    return make_response(current_user.to_dict({'email', 'name'}), 200)

@bp_user.patch('/me')
@jwt.required('access')
@validate_json
def update_me(data: UpdateMe) -> Response:
    values: dict[str, Any] = data.values.model_dump(exclude_none=True)
    if not values:
        return make_response({'msg': 'No values to update'}, 422)
    if not current_user.check_password(data.current_password):
        return make_response({'msg': 'Invalid current password'}, 422)
    try:
        with orm.transaction():
            current_user.update(**values)
        return make_response('', 204)
    except IntegrityError as e:
        if orm.get_constraint_name(e) == 'uq_users_email':
            return make_response({'msg': 'Email already taken'}, 409)
        raise

@bp_user.delete('/me')
@jwt.required('access')
def delete_me() -> Response:
    with orm.transaction():
        current_user.delete()
    return make_response('', 204)
