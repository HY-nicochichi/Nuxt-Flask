from uuid import uuid7
from json import dumps
from jwt import encode
from datetime import datetime
from flask import current_app
from werkzeug.test import TestResponse
from src.extensions import jwt
from src.extensions.jwt import Payload
from src.models import Q
from src.models.user import User
from src.routers.user import USER_ROUTE
from tests import (
    isolated_test_env, create_db_data, auth_header,
    client, user_data1, user_data2, json_header
)

class TestCreateUser:
    @isolated_test_env
    def test_Email_already_taken_409() -> None:
        user: User = create_db_data(User, **user_data1)
        resp: TestResponse = client.post(
            USER_ROUTE, headers=json_header, data=dumps({
                'email': user.email,
                'password': user_data2['password'],
                'name': user_data2['name']
            })
        )
        assert resp.status_code == 409
        assert resp.get_json() == {'msg': 'Email already taken'}

    @isolated_test_env
    def test_Create_user_201() -> None:
        resp1: TestResponse = client.post(
            USER_ROUTE, headers=json_header, data=dumps(user_data1)
        )
        resp2: TestResponse = client.post(
            USER_ROUTE, headers=json_header, data=dumps({
                'email': user_data2['email'].upper(),
                'password': user_data2['password'],
                'name': user_data2['name']
            })
        )
        for resp in [resp1, resp2]:
            assert resp.status_code == 201
            assert 'Content-Type' not in resp.headers
            assert resp.headers['Location'] == f'{USER_ROUTE}/me'
        [user1, user2] = User.all(Q.order_by(User.created))
        for (user, data) in [(user1, user_data1), (user2, user_data2)]:
            assert user.to_dict(include={'email', 'name'}) == {
                'email': data['email'], 'name': data['name']
            } and user.check_password(data['password'])

class TestGetMe:
    @isolated_test_env
    def test_Authorization_header_missing_or_invalid_401() -> None:
        resp1: TestResponse = client.get(f'{USER_ROUTE}/me')
        resp2: TestResponse = client.get(
            f'{USER_ROUTE}/me', headers={'Authorization': 'Bearer '}
        )
        resp3: TestResponse = client.get(
            f'{USER_ROUTE}/me', headers={'Authorization': 'Basic xxx.xxx.xxx'}
        )
        for resp in [resp1, resp2, resp3]:
            assert resp.status_code == 401
            assert resp.headers['WWW-Authenticate'] == 'Bearer'
            assert resp.get_json() == {
                'msg': 'Authorization header missing or invalid'
            }

    @isolated_test_env
    def test_Token_expired_or_invalid_401() -> None:
        user: User = create_db_data(User, **user_data1)
        jwt_secret_key: str = current_app.config['JWT_SECRET_KEY']
        resp1: TestResponse = client.get(
            f'{USER_ROUTE}/me', headers={'Authorization': 'Bearer not.jwt.str'}
        )
        resp2: TestResponse = client.get(
            f'{USER_ROUTE}/me', headers={
                'Authorization': f'Bearer {
                    encode(Payload(
                        type='access', sub=str(user.id),
                        exp=datetime.fromisoformat('3000-01-01T00:00:00Z')
                    ).model_dump(), None, 'none')
                }'
            }
        )
        resp3: TestResponse = client.get(
            f'{USER_ROUTE}/me', headers={
                'Authorization': f'Bearer {
                    encode(Payload(
                        type='access', sub=str(user.id),
                        exp=datetime.fromisoformat('2000-01-01T00:00:00Z')
                    ).model_dump(), jwt_secret_key, 'HS256')
                }'
            }
        )
        resp4: TestResponse = client.get(
            f'{USER_ROUTE}/me', headers={
                'Authorization': f'Bearer {encode({}, jwt_secret_key, 'HS256')}'
            }
        )
        resp5: TestResponse = client.get(
            f'{USER_ROUTE}/me', headers={
                'Authorization': f'Bearer {jwt.create('refresh', str(user.id))}'
            }
        )
        resp6: TestResponse = client.get(
            f'{USER_ROUTE}/me', headers={
                'Authorization': f'Bearer {jwt.create('access', 'not-uuid-str')}'
            }
        )
        resp7: TestResponse = client.get(
            f'{USER_ROUTE}/me', headers={
                'Authorization': f'Bearer {jwt.create('access', str(uuid7()))}'
            }
        )
        for resp in [resp1, resp2, resp3, resp4, resp5, resp6, resp7]:
            assert resp.status_code == 401
            assert resp.headers['WWW-Authenticate'] == 'Bearer error="invalid_token"'
            assert resp.get_json() == {'msg': 'Token expired or invalid'}

    @isolated_test_env
    def test_Get_me_200() -> None:
        user: User = create_db_data(User, **user_data1)
        resp: TestResponse = client.get(
            f'{USER_ROUTE}/me', headers=auth_header('access', user.id)
        )
        assert resp.status_code == 200
        assert resp.get_json() == user.to_dict(include={'email', 'name'})    

class TestUpdateMe:
    @isolated_test_env
    def test_No_values_to_update_422() -> None:
        user: User = create_db_data(User, **user_data1)
        resp: TestResponse = client.patch(
            f'{USER_ROUTE}/me',
            headers=auth_header('access', user.id)|json_header,
            data=dumps({'current_password': user_data1['password'], 'values': {}})
        )
        assert resp.status_code == 422
        assert resp.get_json() == {'msg': 'No values to update'}

    @isolated_test_env
    def test_Invalid_current_password_422() -> None:
        user: User = create_db_data(User, **user_data1)
        resp: TestResponse = client.patch(
            f'{USER_ROUTE}/me',
            headers=auth_header('access', user.id)|json_header,
            data=dumps({
                'current_password': user_data2['password'],
                'values': {'email': user_data2['email']}
            })
        )
        assert resp.status_code == 422
        assert resp.get_json() == {'msg': 'Invalid current password'}

    @isolated_test_env
    def test_Email_already_taken_409() -> None:
        user1: User = create_db_data(User, **user_data1)
        user2: User = create_db_data(User, **user_data2)
        resp: TestResponse = client.patch(
            f'{USER_ROUTE}/me',
            headers=auth_header('access', user1.id)|json_header,
            data=dumps({
                'current_password': user_data1['password'],
                'values': {'email': user2.email}
            })
        )
        assert resp.status_code == 409
        assert resp.get_json() == {'msg': 'Email already taken'}

    @isolated_test_env
    def test_Update_me_204() -> None:
        user: User = create_db_data(User, **user_data1)
        resp: TestResponse = client.patch(
            f'{USER_ROUTE}/me',
            headers=auth_header('access', user.id)|json_header,
            data=dumps({
                'current_password': user_data1['password'], 'values': {
                    'email': user_data2['email'], 'password': user_data2['password']
                }
            })
        )
        assert resp.status_code == 204
        assert 'Content-Type' not in resp.headers
        [user] = User.all(Q.where(id=user.id))
        assert user.to_dict(include={'email', 'name'}) == {
            'email': user_data2['email'], 'name': user_data1['name']
        } and user.check_password(user_data2['password'])

class TestDeleteMe:
    @isolated_test_env
    def test_Delete_me_204() -> None:
        user: User = create_db_data(User, **user_data1)
        resp: TestResponse = client.delete(
            f'{USER_ROUTE}/me', headers=auth_header('access', user.id)
        )
        assert resp.status_code == 204
        assert 'Content-Type' not in resp.headers
        assert User.find_by(id=user.id) is None
