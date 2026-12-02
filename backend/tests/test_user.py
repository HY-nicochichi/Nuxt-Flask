from time import sleep
from uuid import uuid7
from json import dumps
from werkzeug.test import TestResponse
from src.models import Q
from src.models.user import User
from src.routers.user import USER_ROUTE
from tests import (
    isolated_test_env, create_db_data, auth_header, client, user_data, json_header
)

class TestCreateUser:
    @isolated_test_env
    def test_Email_already_taken_409() -> None:
        user: User = create_db_data(User, **user_data)
        resp: TestResponse = client.post(
            USER_ROUTE, headers=json_header, data=dumps({
                'email': user.email, 'password': 'JiroPassword123', 'name': 'Jiro'
            })
        )
        assert resp.status_code == 409
        assert resp.get_json() == {'msg': 'Email already taken'}

    @isolated_test_env
    def test_Create_user_201() -> None:
        resp1: TestResponse = client.post(
            USER_ROUTE, headers=json_header, data=dumps(user_data)
        )
        resp2: TestResponse = client.post(
            USER_ROUTE, headers=json_header, data=dumps({
                'email': 'JIRO@email.com', 'password': 'JiroPassword123', 'name': 'Jiro'
            })
        )
        for resp in [resp1, resp2]:
            assert resp.status_code == 201
            assert 'Content-Type' not in resp.headers
            assert resp.headers['Location'] == f'{USER_ROUTE}/me'
        [user1, user2] = User.all(Q.order_by(User.created))
        assert user1.to_dict(include={'email', 'name'}) == {
            'email': user_data['email'], 'name': user_data['name']
        } and user1.check_password(user_data['password'])
        assert user2.to_dict(include={'email', 'name'}) == {
            'email': 'jiro@email.com', 'name': 'Jiro'
        } and user2.check_password('JiroPassword123')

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
        user: User = create_db_data(User, **user_data)
        expired_auth_header: dict[str, str] = auth_header('access', user.id)
        sleep(3.0)
        resp1: TestResponse = client.get(
            f'{USER_ROUTE}/me', headers=expired_auth_header
        )
        resp2: TestResponse = client.get(
            f'{USER_ROUTE}/me', headers={'Authorization': 'Bearer xxx.xxx.xxx'}
        )
        resp3: TestResponse = client.get(
            f'{USER_ROUTE}/me', headers=auth_header('access', uuid7())
        )
        resp4: TestResponse = client.get(
            f'{USER_ROUTE}/me', headers=auth_header('refresh', user.id)
        )
        for resp in [resp1, resp2, resp3, resp4]:
            assert resp.status_code == 401
            assert resp.headers['WWW-Authenticate'] == 'Bearer error="invalid_token"'
            assert resp.get_json() == {'msg': 'Token expired or invalid'}

    @isolated_test_env
    def test_Get_me_200() -> None:
        user: User = create_db_data(User, **user_data)
        resp: TestResponse = client.get(
            f'{USER_ROUTE}/me', headers=auth_header('access', user.id)
        )
        assert resp.status_code == 200
        assert resp.get_json() == user.to_dict(include={'email', 'name'})    

class TestUpdateMe:
    @isolated_test_env
    def test_No_values_to_update_422() -> None:
        user: User = create_db_data(User, **user_data)
        resp: TestResponse = client.patch(
            f'{USER_ROUTE}/me',
            headers=auth_header('access', user.id)|json_header,
            data=dumps({'current_password': user_data['password'], 'values': {}})
        )
        assert resp.status_code == 422
        assert resp.get_json() == {'msg': 'No values to update'}

    @isolated_test_env
    def test_Invalid_current_password_422() -> None:
        user: User = create_db_data(User, **user_data)
        resp: TestResponse = client.patch(
            f'{USER_ROUTE}/me',
            headers=auth_header('access', user.id)|json_header,
            data=dumps({
                'current_password': 'WrongPassword123',
                'values': {'email': 'new-taro@email.com'}
            })
        )
        assert resp.status_code == 422
        assert resp.get_json() == {'msg': 'Invalid current password'}

    @isolated_test_env
    def test_Email_already_taken_409() -> None:
        user1: User = create_db_data(User, **user_data)
        user2: User = create_db_data(
            User, email='jiro@email.com', password='JiroPassword123', name='Jiro'
        )
        resp: TestResponse = client.patch(
            f'{USER_ROUTE}/me',
            headers=auth_header('access', user1.id)|json_header,
            data=dumps({
                'current_password': user_data['password'],
                'values': {'email': user2.email}
            })
        )
        assert resp.status_code == 409
        assert resp.get_json() == {'msg': 'Email already taken'}

    @isolated_test_env
    def test_Update_me_204() -> None:
        user: User = create_db_data(User, **user_data)
        resp: TestResponse = client.patch(
            f'{USER_ROUTE}/me',
            headers=auth_header('access', user.id)|json_header,
            data=dumps({
                'current_password': user_data['password'],
                'values': {
                    'email': 'new-taro@email.com',
                    'password': 'NewTaroPassword123',
                    'name': 'New Taro'
                }
            })
        )
        assert resp.status_code == 204
        assert 'Content-Type' not in resp.headers
        [user] = User.all(Q.where(id=user.id))
        assert user.to_dict(include={'email', 'name'}) == {
            'email': 'new-taro@email.com', 'name': 'New Taro'
        } and user.check_password('NewTaroPassword123')

class TestDeleteMe:
    @isolated_test_env
    def test_Delete_me_204() -> None:
        user: User = create_db_data(User, **user_data)
        resp: TestResponse = client.delete(
            f'{USER_ROUTE}/me', headers=auth_header('access', user.id)
        )
        assert resp.status_code == 204
        assert 'Content-Type' not in resp.headers
        assert User.find_by(id=user.id) is None
