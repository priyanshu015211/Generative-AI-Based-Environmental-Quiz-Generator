from __future__ import annotations

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from backend.app import main
from src.database import account_store


@pytest.fixture()
def phase_client():
    with TestClient(main.app) as test_client:
        yield test_client


def test_readiness_endpoint_checks_database_and_reports_dev_limiter(phase_client):
    response = phase_client.get('/api/health/ready')
    assert response.status_code == 200
    payload = response.json()
    assert payload['status'] == 'ready'
    assert payload['dependencies']['database'] == 'ok'
    assert payload['dependencies']['rate_limit_store'] == 'process-local-development-only'


def test_request_body_size_limit_is_enforced(phase_client):
    response = phase_client.post(
        '/api/auth/register',
        content=b'{}',
        headers={'Content-Type': 'application/json', 'Content-Length': str(512 * 1024 + 1)},
    )
    assert response.status_code == 413


def test_redis_daily_limits_use_hashed_keys_and_atomic_helper(monkeypatch):
    captured = {}

    def fake_enforce(keys, limits, *, ttl_seconds):
        captured.update(keys=list(keys), limits=list(limits), ttl=ttl_seconds)
        return 0, 0

    monkeypatch.setenv('REDIS_URL', 'redis://localhost:6379/0')
    monkeypatch.setattr(main, 'enforce_shared_daily_limits', fake_enforce)
    main._enforce_ai_daily_limit(
        'private-learner-id', '203.0.113.22', 'question generation',
        learner_limit=10, ip_limit=50, global_limit=100,
    )
    assert captured['limits'] == [10, 50, 100]
    assert captured['ttl'] > 0
    assert all('private-learner-id' not in key and '203.0.113.22' not in key for key in captured['keys'])


def test_redis_daily_limits_fail_closed_when_shared_store_is_unavailable(monkeypatch):
    monkeypatch.setenv('REDIS_URL', 'redis://localhost:6379/0')

    def unavailable(*args, **kwargs):
        raise RuntimeError('redis down')

    monkeypatch.setattr(main, 'enforce_shared_daily_limits', unavailable)
    with pytest.raises(HTTPException) as error:
        main._enforce_ai_daily_limit(
            'learner', '203.0.113.22', 'tutor messages',
            learner_limit=10, ip_limit=50, global_limit=100,
        )
    assert error.value.status_code == 503


def test_production_database_rejects_sqlite(monkeypatch):
    monkeypatch.setenv('APP_ENV', 'production')
    monkeypatch.setenv('DATABASE_URL', 'sqlite:///./data/ecoquiz.db')
    with pytest.raises(RuntimeError, match='MySQL PyMySQL driver'):
        account_store._database_url()


def test_production_host_configuration_requires_public_host_and_matching_https_origin():
    main._validate_production_host_configuration(
        ["ecoquiz.example.com"], ["https://ecoquiz.example.com"],
    )
    with pytest.raises(RuntimeError, match="public DNS hostnames"):
        main._validate_production_host_configuration(["localhost"], ["https://localhost"])
    with pytest.raises(RuntimeError, match="private, loopback"):
        main._validate_production_host_configuration(["127.0.0.1"], ["https://127.0.0.1"])
    with pytest.raises(RuntimeError, match="hostname must appear"):
        main._validate_production_host_configuration(["api.example.com"], ["https://untrusted.example.com"])
    with pytest.raises(RuntimeError, match="HTTPS"):
        main._validate_production_host_configuration(["ecoquiz.example.com"], ["http://ecoquiz.example.com"])


def test_production_mode_blocks_unverified_learner_workflows_but_allows_read_only_catalogue(phase_client, monkeypatch):
    monkeypatch.setattr(main, 'APP_ENV', 'production')
    blocked_paths = [
        ('post', '/api/parent/children'),
        ('post', '/api/profile/school'),
        ('post', '/api/quiz/evs'),
        ('get', '/api/analytics/summary'),
        ('post', '/api/ai/tutor/chat'),
        ('get', '/api/ai/question-drafts'),
        ('post', '/api/videos/recommendations'),
        ('get', '/api/educator/classrooms'),
    ]
    for method, path in blocked_paths:
        if method == 'post':
            response = phase_client.post(path, json={})
        else:
            response = phase_client.get(path)
        assert response.status_code == 503, (method, path, response.status_code)
        assert response.headers.get('cache-control') == 'no-store'

    catalogue = phase_client.get('/api/education/options')
    assert catalogue.status_code == 200
    assert phase_client.get('/api/health/live').status_code == 200


def test_email_verification_tokens_are_hashed_single_use_and_expiring():
    account = account_store.register_account(
        email='verify-phase18@example.test', password='Phase18-Secure-Password!',
        display_name='Synthetic Parent', role='PARENT',
    )
    raw = account_store.issue_account_action_token(
        user_id=account['id'], purpose='VERIFY_EMAIL', ttl_minutes=60,
    )
    from sqlalchemy import select
    from src.database.account_store import AccountActionToken, session_scope
    with session_scope() as db:
        stored = db.scalar(select(AccountActionToken).where(AccountActionToken.user_id == account['id']))
        assert stored is not None and stored.token_hash != raw
        assert len(stored.token_hash) == 64
    assert account_store.verify_account_email_token(raw) is True
    assert account_store.verify_account_email_token(raw) is False


def test_password_reset_token_is_single_use_and_revokes_existing_sessions():
    account = account_store.register_account(
        email='reset-phase18@example.test', password='Phase18-Old-Password!',
        display_name='Synthetic Parent', role='PARENT',
    )
    user, raw_session, _ = account_store.login_account(
        email='reset-phase18@example.test', password='Phase18-Old-Password!',
    )
    token = account_store.issue_account_action_token(
        user_id=user['id'], purpose='RESET_PASSWORD', ttl_minutes=20,
    )
    assert account_store.get_auth_context(raw_session) is not None
    assert account_store.reset_password_with_token(
        raw_token=token, new_password='Phase18-New-Password!',
    ) is True
    assert account_store.reset_password_with_token(
        raw_token=token, new_password='Phase18-Another-Password!',
    ) is False
    assert account_store.get_auth_context(raw_session) is None
    new_user, new_session, _ = account_store.login_account(
        email='reset-phase18@example.test', password='Phase18-New-Password!',
    )
    assert new_user['id'] == user['id']
    assert account_store.get_auth_context(new_session) is not None


def test_account_email_delivery_builds_https_single_action_link(monkeypatch):
    from src.notifications.email_service import send_account_action_email

    captured = {}

    class FakeSMTP:
        def __init__(self, host, port, timeout):
            captured.update(host=host, port=port, timeout=timeout)
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def ehlo(self): pass
        def starttls(self): pass
        def login(self, username, password): captured['username'] = username
        def send_message(self, message): captured['message'] = message

    monkeypatch.setenv('SMTP_HOST', 'smtp.example.test')
    monkeypatch.setenv('SMTP_PORT', '587')
    monkeypatch.setenv('SMTP_FROM', 'no-reply@example.test')
    monkeypatch.setenv('SMTP_USER', 'smtp-user')
    monkeypatch.setenv('SMTP_PASSWORD', 'not-a-real-password')
    monkeypatch.setenv('ECOQUIZ_PUBLIC_URL', 'https://ecoquiz.example.test')
    monkeypatch.setattr('src.notifications.email_service.smtplib.SMTP', FakeSMTP)
    send_account_action_email(
        recipient='adult@example.test', display_name='Parent',
        token='single-use-test-token', purpose='VERIFY_EMAIL',
    )
    message = captured['message']
    assert message['To'] == 'adult@example.test'
    assert 'verify' in message['Subject'].lower() and 'email' in message['Subject'].lower()
    assert 'https://ecoquiz.example.test/#verify_email=single-use-test-token' in message.get_content()


def test_production_registration_issues_verification_email_and_one_use_endpoint(phase_client, monkeypatch):
    sent = {}
    monkeypatch.setattr(main, 'APP_ENV', 'production')
    monkeypatch.setenv('APP_ENV', 'production')
    test_database_url = account_store._ENGINE_URL
    assert test_database_url
    monkeypatch.setattr(account_store, '_database_url', lambda: test_database_url)
    monkeypatch.setattr(main, 'send_account_action_email', lambda **kwargs: sent.update(kwargs))
    origin = main.allowed_origins[0]
    response = phase_client.post('/api/auth/register', headers={'Origin': origin}, json={
        'email': 'smtp-register@example.test',
        'password': 'Phase18-Strong-Register!',
        'display_name': 'Synthetic Parent',
        'role': 'PARENT',
    })
    assert response.status_code == 200, response.text
    assert response.json()['requires_email_verification'] is True
    assert sent['purpose'] == 'VERIFY_EMAIL'
    assert sent['recipient'] == 'smtp-register@example.test'
    with pytest.raises(ValueError, match='Email verification is required'):
        account_store.login_account(email='smtp-register@example.test', password='Phase18-Strong-Register!')
    verified = phase_client.post('/api/auth/verify-email', headers={'Origin': origin}, json={'token': sent['token']})
    assert verified.status_code == 200, verified.text
    assert verified.json()['verified'] is True
    user, _session, _csrf = account_store.login_account(email='smtp-register@example.test', password='Phase18-Strong-Register!')
    assert user['email'] == 'smtp-register@example.test'
    replay = phase_client.post('/api/auth/verify-email', headers={'Origin': origin}, json={'token': sent['token']})
    assert replay.status_code == 400


def test_production_password_reset_request_is_generic_and_revokes_sessions(phase_client, monkeypatch):
    sent = {}
    account_store.register_account(
        email='smtp-reset@example.test', password='Phase18-Old-Password!',
        display_name='Synthetic Parent', role='PARENT',
    )
    _user, raw_session, _csrf = account_store.login_account(
        email='smtp-reset@example.test', password='Phase18-Old-Password!',
    )
    monkeypatch.setattr(main, 'APP_ENV', 'production')
    monkeypatch.setattr(main, 'send_account_action_email', lambda **kwargs: sent.update(kwargs))
    origin = main.allowed_origins[0]
    requested = phase_client.post('/api/auth/password-reset/request', headers={'Origin': origin}, json={
        'email': 'smtp-reset@example.test',
    })
    assert requested.status_code == 200
    assert 'If the account exists' in requested.json()['message']
    unknown_request = phase_client.post('/api/auth/password-reset/request', headers={'Origin': origin}, json={
        'email': 'no-such-account@example.test',
    })
    assert unknown_request.status_code == 200
    assert unknown_request.json()['message'] == requested.json()['message']
    reset = phase_client.post('/api/auth/password-reset/confirm', headers={'Origin': origin}, json={
        'token': sent['token'], 'new_password': 'Phase18-New-Password!',
    })
    assert reset.status_code == 200, reset.text
    assert account_store.get_auth_context(raw_session) is None
    replay = phase_client.post('/api/auth/password-reset/confirm', headers={'Origin': origin}, json={
        'token': sent['token'], 'new_password': 'Phase18-Another-Password!',
    })
    assert replay.status_code == 400


def test_expired_email_verification_token_is_rejected_and_consumed():
    from datetime import datetime, timedelta, timezone
    from sqlalchemy import select
    from src.database.account_store import AccountActionToken, session_scope

    account = account_store.register_account(
        email='expired-phase18@example.test', password='Phase18-Secure-Password!',
        display_name='Synthetic Parent', role='PARENT',
    )
    raw = account_store.issue_account_action_token(
        user_id=account['id'], purpose='VERIFY_EMAIL', ttl_minutes=60,
    )
    with session_scope() as db:
        stored = db.scalar(select(AccountActionToken).where(AccountActionToken.user_id == account['id']))
        stored.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
    assert account_store.verify_account_email_token(raw) is False
    with session_scope() as db:
        stored = db.scalar(select(AccountActionToken).where(AccountActionToken.user_id == account['id']))
        assert stored.consumed_at is not None
