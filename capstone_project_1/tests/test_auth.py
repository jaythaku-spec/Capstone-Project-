import json
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.config import JWT_ALGORITHM, JWT_SECRET_KEY
from app.db import database
from app.db.models import UserRow
from app.logging_config import redact_sensitive_fields
from app.schemas import UserResponse
from app.security import create_access_token


DEVICE = {
    'device_id': 'AUTH-DEVICE', 'name': 'Test router', 'device_type': 'router',
    'ip_address': '192.168.8.1',
}
PROFILE_FIELDS = {'username', 'role', 'is_active', 'created_at'}


def bearer(token):
    return {'Authorization': f'Bearer {token}'}


def assert_unauthorized(response):
    assert response.status_code == 401
    assert response.json() == {'detail': 'Invalid credentials'}
    assert response.headers['WWW-Authenticate'] == 'Bearer'


def test_public_routes_and_protected_routes(anonymous_client):
    for path in ('/health', '/docs', '/openapi.json'):
        assert anonymous_client.get(path).status_code == 200
    for path in ('/auth/me', '/devices', '/devices/summary', '/devices/MISSING',
                 '/devices/MISSING/probe', '/alerts', '/analytics/devices'):
        assert_unauthorized(anonymous_client.get(path))
    assert_unauthorized(anonymous_client.post('/devices', json=DEVICE))
    assert_unauthorized(anonymous_client.patch('/devices/AUTH-DEVICE/status', json={'status': 'offline'}))


def test_login_active_user_and_safe_profile(anonymous_client, add_user, account_password):
    user_id = add_user('viewer', 'viewer')
    response = anonymous_client.post('/auth/login', json={'username': ' Viewer ', 'password': account_password})
    assert response.status_code == 200
    assert response.headers['Cache-Control'] == 'no-store'
    token = response.json()
    assert set(token) == {'access_token', 'token_type', 'expires_in'}
    assert (token['token_type'], token['expires_in']) == ('bearer', 1800)
    claims = jwt.decode(token['access_token'], JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
    assert claims == {'sub': user_id, 'iat': claims['iat'], 'exp': claims['iat'] + 1800}
    profile = anonymous_client.get('/auth/me', headers=bearer(token['access_token'])).json()
    assert set(profile) == PROFILE_FIELDS
    assert (profile['username'], profile['role'], profile['is_active']) == ('viewer', 'viewer', True)
    assert datetime.fromisoformat(profile['created_at']).utcoffset() == timedelta(0)


def test_uniform_invalid_credentials_and_malformed_hash(anonymous_client, add_user, account_password):
    add_user('viewer', 'viewer')
    add_user('disabled', 'viewer', active=False)
    add_user('broken', 'viewer', password_hash='invalid-stored-value')
    for username, password in (('unknown', account_password), ('viewer', 'wrong'),
                               ('disabled', account_password), ('broken', account_password)):
        assert_unauthorized(anonymous_client.post('/auth/login', json={'username': username, 'password': password}))


def test_invalid_expired_and_altered_tokens_are_denied(anonymous_client, add_user):
    user_id = add_user('viewer', 'viewer')
    now = datetime.now(UTC)
    expired = jwt.encode({'sub': user_id, 'iat': now - timedelta(hours=1), 'exp': now - timedelta(seconds=1)},
                         JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
    missing_exp = jwt.encode({'sub': user_id, 'iat': now}, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
    issued = create_access_token(user_id)
    head, payload, signature = issued.split('.')
    different = ('A' if signature[0] != 'A' else 'B') + signature[1:]
    for credential in (expired, missing_exp, f'{head}.{payload}.{different}', 'invalid-token'):
        assert_unauthorized(anonymous_client.get('/auth/me', headers=bearer(credential)))


@pytest.mark.parametrize('removed', [False, True])
def test_inactive_or_deleted_account_invalidates_token(anonymous_client, add_user, removed):
    user_id = add_user('viewer', 'viewer')
    headers = bearer(create_access_token(user_id))
    assert anonymous_client.get('/auth/me', headers=headers).status_code == 200
    with database.SessionLocal.begin() as session:
        account = session.get(UserRow, user_id)
        if removed:
            session.delete(account)
        else:
            account.is_active = False
    assert_unauthorized(anonymous_client.get('/auth/me', headers=headers))


def test_role_checked_against_current_database(anonymous_client, add_user):
    user_id = add_user('admin', 'admin')
    headers = bearer(create_access_token(user_id))
    with database.SessionLocal.begin() as session:
        session.get(UserRow, user_id).role = 'viewer'
    assert anonymous_client.get('/auth/me', headers=headers).json()['role'] == 'viewer'
    assert anonymous_client.post('/devices', headers=headers, json=DEVICE).status_code == 403


def test_admin_writes_viewer_reads_and_viewer_writes_do_not_modify_data(anonymous_client, add_user):
    admin = bearer(create_access_token(add_user('admin', 'admin')))
    viewer = bearer(create_access_token(add_user('viewer', 'viewer')))
    assert anonymous_client.post('/devices', headers=admin, json=DEVICE).status_code == 201
    for path in ('/devices', '/devices/summary', '/devices/AUTH-DEVICE', '/devices/AUTH-DEVICE/probe',
                 '/alerts', '/analytics/devices'):
        assert anonymous_client.get(path, headers=viewer).status_code == 200
    assert anonymous_client.get('/alerts', headers=viewer).json() == []
    denied_create = anonymous_client.post('/devices', headers=viewer, json={**DEVICE, 'device_id': 'DENIED'})
    denied_update = anonymous_client.patch('/devices/AUTH-DEVICE/status', headers=viewer, json={'status': 'offline'})
    for response in (denied_create, denied_update):
        assert response.status_code == 403
        assert response.json() == {'detail': 'Administrator access required'}
    assert len(anonymous_client.get('/devices', headers=viewer).json()) == 1
    assert anonymous_client.get('/devices/AUTH-DEVICE', headers=viewer).json()['status'] == 'online'
    assert anonymous_client.get('/alerts', headers=viewer).json() == []
    assert anonymous_client.patch('/devices/AUTH-DEVICE/status', headers=admin, json={'status': 'offline'}).status_code == 200
    assert len(anonymous_client.get('/alerts', headers=viewer).json()) == 1


@pytest.mark.parametrize('origin', ['http://localhost:5173', 'http://127.0.0.1:5173'])
def test_allowed_cors_and_headers_on_success_and_error(anonymous_client, origin):
    preflight = anonymous_client.options('/devices', headers={
        'Origin': origin, 'Access-Control-Request-Method': 'PATCH',
        'Access-Control-Request-Headers': 'authorization, content-type, x-request-id',
    })
    assert preflight.status_code == 200
    assert preflight.headers['X-Request-ID']
    responses = [preflight, *[anonymous_client.get(path, headers={'Origin': origin}) for path in ('/health', '/devices')]]
    for response in responses:
        assert response.headers['Access-Control-Allow-Origin'] == origin
        assert response.headers['X-Content-Type-Options'] == 'nosniff'
        assert response.headers['X-Frame-Options'] == 'DENY'
        assert response.headers['Referrer-Policy'] == 'strict-origin-when-cross-origin'


def test_cors_denies_unconfigured_origins_methods_and_headers(anonymous_client):
    preflight = {'Origin': 'http://127.0.0.1:5173', 'Access-Control-Request-Method': 'GET'}
    for changes in ({'Origin': 'https://unconfigured.example'}, {'Access-Control-Request-Method': 'DELETE'},
                    {'Access-Control-Request-Headers': 'x-unexpected-header'}):
        response = anonymous_client.options('/devices', headers={**preflight, **changes})
        assert response.status_code == 400
        assert response.headers['X-Request-ID']
        if 'Origin' in changes:
            assert 'Access-Control-Allow-Origin' not in response.headers


def test_validation_does_not_echo_passwords_tokens_or_invalid_fields(client, account_password, capfd):
    capfd.readouterr()
    invalid_login = client.post('/auth/login', json={'username': [], 'password': account_password})
    assert invalid_login.status_code == 422
    assert invalid_login.json() == {'detail': 'Enter a valid username and password.'}
    invalid_device = client.post('/devices', json={**DEVICE, 'name': ' ', 'status': account_password})
    assert invalid_device.status_code == 422
    assert all('input' not in issue for issue in invalid_device.json()['detail'])
    token = client.headers['Authorization'].split()[-1]
    raw = capfd.readouterr().out + invalid_device.text + invalid_login.text
    assert account_password not in raw
    assert token not in raw
    fields = {'hashed_password': 'sensitive', 'access_token': 'sensitive', 'JWT_SECRET_KEY': 'sensitive'}
    assert set(redact_sensitive_fields(None, None, fields).values()) == {'***'}


def test_database_constraints_and_public_schema(anonymous_client, add_user):
    user_id = add_user('viewer', 'viewer')
    with pytest.raises(IntegrityError):
        add_user('viewer', 'admin')
    with pytest.raises(IntegrityError):
        add_user('other', 'invalid')
    with database.SessionLocal() as session:
        user = session.get(UserRow, user_id)
        schema = UserResponse.model_validate(user)
        assert set(json.loads(schema.model_dump_json())) == PROFILE_FIELDS
        assert user.hashed_password.startswith('$argon2id$')


def test_seed_users_is_idempotent_and_keeps_existing_accounts(anonymous_client, add_user, account_password, monkeypatch):
    from scripts.seed_users import seed_users

    existing_id = add_user('viewer', 'viewer', active=False)
    monkeypatch.setenv('DEMO_ADMIN_PASSWORD', account_password)
    monkeypatch.delenv('DEMO_VIEWER_PASSWORD', raising=False)
    assert seed_users() == (1, 1)
    monkeypatch.delenv('DEMO_ADMIN_PASSWORD')
    assert seed_users() == (0, 2)
    with database.SessionLocal() as session:
        account = session.get(UserRow, existing_id)
        assert (account.username, account.is_active) == ('viewer', False)
        assert list(session.scalars(select(UserRow.role).order_by(UserRow.username))) == ['admin', 'viewer']


def test_missing_seed_password_rolls_back_the_batch(anonymous_client, account_password, monkeypatch):
    from scripts.seed_users import seed_users

    monkeypatch.setenv('DEMO_ADMIN_PASSWORD', account_password)
    monkeypatch.delenv('DEMO_VIEWER_PASSWORD', raising=False)
    with pytest.raises(ValueError, match='DEMO_VIEWER_PASSWORD'):
        seed_users()
    with database.SessionLocal() as session:
        assert list(session.scalars(select(UserRow))) == []
