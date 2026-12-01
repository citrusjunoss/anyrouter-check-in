import sys
from pathlib import Path

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from checkin import execute_check_in, generate_balance_hash, run_check_in_requests
from utils.config import AccountConfig, ProviderConfig


class _FakeResponse:
	def __init__(self, status_code: int, payload: dict):
		self.status_code = status_code
		self._payload = payload
		self.text = str(payload)

	def json(self):
		return self._payload


def test_balance_hash_changes_when_quota_changes():
	before = {'account_1': {'quota': 100.0, 'used': 20.0}}
	after = {'account_1': {'quota': 125.0, 'used': 20.0}}

	assert generate_balance_hash(before) != generate_balance_hash(after)


def test_balance_hash_changes_when_used_quota_changes():
	before = {'account_1': {'quota': 100.0, 'used': 20.0}}
	after = {'account_1': {'quota': 100.0, 'used': 21.0}}

	assert generate_balance_hash(before) != generate_balance_hash(after)


def test_balance_hash_is_stable_for_equivalent_balances():
	left = {
		'account_2': {'quota': 50.0, 'used': 1.0},
		'account_1': {'quota': 100.0, 'used': 20.0},
	}
	right = {
		'account_1': {'used': 20.0, 'quota': 100.0},
		'account_2': {'used': 1.0, 'quota': 50.0},
	}

	assert generate_balance_hash(left) == generate_balance_hash(right)


def test_execute_check_in_handles_newapi_checkin_success():
	calls = []

	class FakeClient:
		def post(self, url, headers=None, timeout=None):
			calls.append((url, headers, timeout))
			return _FakeResponse(
				200,
				{
					'success': True,
					'message': '',
					'data': {'quota_awarded': 12500000, 'checkin_date': '2026-12-01'},
				},
			)

	provider = ProviderConfig(
		name='anyrouter',
		domain='https://anyrouter.top',
		login_path='/sign-in',
		console_path='/profile',
		sign_in_path='/api/user/checkin',
	)

	assert execute_check_in(FakeClient(), 'Main', provider, {'Authorization': 'Bearer jwt-1'}) is True
	assert calls[0][0] == 'https://anyrouter.top/api/user/checkin'
	assert calls[0][1]['Authorization'] == 'Bearer jwt-1'


def test_execute_check_in_handles_already_checked_in_messages():
	provider = ProviderConfig(
		name='anyrouter',
		domain='https://anyrouter.top',
		sign_in_path='/api/user/checkin',
	)

	for message in ('今日已签到', 'Already checked in today'):

		class FakeClient:
			def post(self, url, headers=None, timeout=None):
				return _FakeResponse(200, {'success': False, 'message': message})

		assert execute_check_in(FakeClient(), 'Main', provider, {}) is True


def test_execute_check_in_returns_false_on_401():
	provider = ProviderConfig(
		name='anyrouter',
		domain='https://anyrouter.top',
		sign_in_path='/api/user/checkin',
	)

	class FakeClient:
		def post(self, url, headers=None, timeout=None):
			return _FakeResponse(401, {'success': False, 'message': '未登录或登录已过期'})

	assert execute_check_in(FakeClient(), 'Main', provider, {}) is False


def test_run_check_in_requests_sends_bearer_token_and_profile_referer(monkeypatch):
	captured_headers = []

	class FakeHttpxClient:
		def __init__(self, **kwargs):
			self.cookies = {}

		def __enter__(self):
			return self

		def __exit__(self, exc_type, exc, tb):
			return False

		def get(self, url, headers=None, timeout=None):
			captured_headers.append(('GET', url, dict(headers or {})))
			return _FakeResponse(200, {'success': True, 'data': {'quota': 50000000, 'used_quota': 5000000}})

		def post(self, url, headers=None, timeout=None):
			captured_headers.append(('POST', url, dict(headers or {})))
			return _FakeResponse(200, {'success': True, 'message': '', 'data': {'quota_awarded': 12500000}})

	monkeypatch.setattr('checkin.httpx.Client', FakeHttpxClient)

	provider = ProviderConfig(
		name='anyrouter',
		domain='https://anyrouter.top',
		login_path='/sign-in',
		console_path='/profile',
		sign_in_path='/api/user/checkin',
	)
	account = AccountConfig(cookies=None, api_user='12345')

	success, before, after = run_check_in_requests(
		{'acw_tc': 'abc'},
		account,
		'Main',
		provider,
		access_token='Bearer jwt_token_xyz',
	)

	assert success is True
	assert before is not None and before['success'] is True
	assert after is not None and after['success'] is True
	assert captured_headers[0][1] == 'https://anyrouter.top/api/user/self'
	assert captured_headers[0][2]['Authorization'] == 'Bearer jwt_token_xyz'
	assert captured_headers[0][2]['Referer'] == 'https://anyrouter.top/profile'
	assert captured_headers[0][2]['new-api-user'] == '12345'
	assert captured_headers[1][0] == 'POST'
	assert captured_headers[1][1] == 'https://anyrouter.top/api/user/checkin'
	assert captured_headers[1][2]['Authorization'] == 'Bearer jwt_token_xyz'
