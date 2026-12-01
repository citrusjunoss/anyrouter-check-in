import sys
from types import SimpleNamespace
from typing import Any, cast

import pytest

from utils.browser import (
	_extract_access_token,
	_extract_bearer_token,
	_extract_user_profile,
	has_session_cookie,
	is_logged_in,
	launch_login_context,
	load_browser_login_settings,
	verify_browser_login,
)


def test_browser_login_settings_records_profile_persistence(monkeypatch, tmp_path):
	monkeypatch.setenv('CHECKIN_BROWSER_PROFILE_DIR', str(tmp_path))

	settings = load_browser_login_settings('Account 1', 'agentrouter', persist_profile=False)

	assert settings.persist_profile is False
	assert settings.profile_dir == tmp_path / 'agentrouter' / 'Account 1'


@pytest.mark.asyncio
async def test_launch_login_context_uses_persistent_context_when_enabled(monkeypatch, tmp_path):
	calls = {}
	context = SimpleNamespace()

	async def fake_launch_persistent_context_async(profile_dir, **kwargs):
		calls['profile_dir'] = profile_dir
		calls['kwargs'] = kwargs
		return context

	monkeypatch.setitem(
		sys.modules,
		'cloakbrowser',
		SimpleNamespace(launch_persistent_context_async=fake_launch_persistent_context_async),
	)

	settings = load_browser_login_settings('Account 1', 'anyrouter', persist_profile=True)
	settings = settings.__class__(
		headless=settings.headless,
		humanize=False,
		wait_timeout_ms=settings.wait_timeout_ms,
		profile_dir=tmp_path / 'profiles' / 'anyrouter' / 'Account 1',
		cloakbrowser_binary_path=settings.cloakbrowser_binary_path,
		persist_profile=settings.persist_profile,
	)

	result = await launch_login_context(settings)

	assert result is context
	assert calls['profile_dir'] == str(settings.profile_dir)


@pytest.mark.asyncio
async def test_launch_login_context_closes_browser_for_ephemeral_context(monkeypatch, tmp_path):
	class FakeContext:
		def __init__(self):
			self.closed = False

		async def close(self):
			self.closed = True

	class FakeBrowser:
		def __init__(self):
			self.context = FakeContext()
			self.closed = False
			self.context_kwargs = {}
			self.launch_kwargs = {}

		async def new_context(self, **kwargs):
			self.context_kwargs = kwargs
			return self.context

		async def close(self):
			self.closed = True

	browser = FakeBrowser()

	async def fake_launch_async(**kwargs):
		browser.launch_kwargs = kwargs
		return browser

	monkeypatch.setitem(
		sys.modules,
		'cloakbrowser',
		SimpleNamespace(launch_async=fake_launch_async),
	)

	settings = load_browser_login_settings('Account 1', 'agentrouter', persist_profile=False)
	settings = settings.__class__(
		headless=settings.headless,
		humanize=False,
		wait_timeout_ms=settings.wait_timeout_ms,
		profile_dir=tmp_path / 'profiles' / 'agentrouter' / 'Account 1',
		cloakbrowser_binary_path=settings.cloakbrowser_binary_path,
		persist_profile=settings.persist_profile,
	)

	context = await launch_login_context(settings)
	await context.close()

	assert context.closed is True
	assert browser.closed is True
	assert not settings.profile_dir.exists()


def test_extract_profile_and_access_token_supports_newapi_v1_and_legacy():
	v1_payload = {
		'success': True,
		'data': {
			'access_token': 'jwt_abc',
			'token_type': 'Bearer',
			'user': {'id': 42, 'username': 'alice'},
		},
	}
	legacy_payload = {'success': True, 'data': {'id': 99, 'username': 'bob'}}

	assert _extract_user_profile(v1_payload) == {'id': 42, 'username': 'alice'}
	assert _extract_access_token(v1_payload) == 'jwt_abc'
	assert _extract_user_profile(legacy_payload) == {'id': 99, 'username': 'bob'}
	assert _extract_access_token(legacy_payload) is None
	assert _extract_bearer_token({'Authorization': 'Bearer jwt_xyz'}) == 'jwt_xyz'
	assert _extract_bearer_token({'authorization': 'bearer jwt_lower'}) == 'jwt_lower'


@pytest.mark.asyncio
async def test_is_logged_in_and_has_session_cookie_support_newapi_v1():
	class FakeContext:
		def __init__(self, cookies):
			self._cookies = cookies

		async def cookies(self):
			return self._cookies

	class FakePage:
		def __init__(self, url: str, cookies: list[dict]):
			self.url = url
			self.context = FakeContext(cookies)

	assert await is_logged_in(cast(Any, FakePage('https://anyrouter.top/sign-in', []))) is False
	assert await is_logged_in(cast(Any, FakePage('https://anyrouter.top/profile', []))) is True
	assert await is_logged_in(cast(Any, FakePage('https://anyrouter.top/dashboard', []))) is True
	assert await is_logged_in(cast(Any, FakePage('https://agentrouter.org/console', []))) is True

	assert (
		await has_session_cookie(
			cast(Any, FakePage('https://anyrouter.top/', [{'name': 'new_api_has_session', 'value': '1'}]))
		)
		is True
	)
	assert (
		await has_session_cookie(cast(Any, FakePage('https://agentrouter.org/', [{'name': 'session', 'value': 'abc'}])))
		is True
	)
	assert (
		await has_session_cookie(cast(Any, FakePage('https://anyrouter.top/', [{'name': 'acw_tc', 'value': 'xyz'}])))
		is False
	)


@pytest.mark.asyncio
async def test_verify_browser_login_captures_v1_refresh_token_and_profile():
	class FakeRequest:
		def __init__(self, headers):
			self.headers = headers

	class FakeResponse:
		def __init__(self, url: str, status: int, payload: dict, headers: dict | None = None):
			self.url = url
			self.status = status
			self._payload = payload
			self.request = FakeRequest(headers or {})

		async def json(self):
			return self._payload

	class FakePage:
		def __init__(self):
			self.url = 'https://anyrouter.top/profile'
			self._listeners = []

		def on(self, event, callback):
			if event == 'response':
				self._listeners.append(callback)

		def remove_listener(self, event, callback):
			if event == 'response' and callback in self._listeners:
				self._listeners.remove(callback)

		async def goto(self, url, wait_until=None, timeout=None):
			self.url = url
			refresh_resp = FakeResponse(
				'https://anyrouter.top/api/user/auth/refresh',
				200,
				{
					'success': True,
					'data': {
						'access_token': 'fresh_jwt_token',
						'user': {'id': 1001, 'username': 'tester'},
					},
				},
			)
			for listener in list(self._listeners):
				await listener(refresh_resp)

		async def wait_for_load_state(self, state, timeout=None):
			return None

	verified = await verify_browser_login(cast(Any, FakePage()), 'https://anyrouter.top/profile', 5000)

	assert verified is not None
	assert verified.profile == {'id': 1001, 'username': 'tester'}
	assert verified.access_token == 'fresh_jwt_token'
