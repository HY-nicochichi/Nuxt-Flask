from flask import Blueprint, Response, make_response
from src.models.user import User, current_user
from src.validations import validate_json
from src.validations.token import CreateToken
from src.extensions import jwt

TOKEN_ROUTE: str = '/tokens'
bp_token = Blueprint('bp_token', __name__, url_prefix=TOKEN_ROUTE)

@bp_token.post('')
@validate_json
def create_token(data: CreateToken) -> Response:
    user: User|None = User.authenticate(data.email, data.password)
    if user:
        return make_response({
            'token_type': 'Bearer',
            'access_token': jwt.create('access', str(user.id)),
            'refresh_token': jwt.create('refresh', str(user.id))
        }, 200)
    return make_response(
        {'msg': 'Invalid email or password'}, 401, {'WWW-Authenticate': 'Bearer'}
    )

@bp_token.post('/refresh')
@jwt.required('refresh')
def refresh_token() -> Response:
    return make_response({
        'token_type': 'Bearer',
        'access_token': jwt.create('access', str(current_user.id))
    }, 200)
