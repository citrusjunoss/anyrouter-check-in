import json

from utils.config import AppConfig, ProviderConfig, load_accounts_config


def test_builtin_provider_profile_persistence_defaults(monkeypatch):
	monkeypatch.delenv('PROVIDERS', raising=False)

	config = AppConfig.load_from_env()

	assert config.providers['anyrouter'].persist_profile is True
	assert config.providers['agentrouter'].persist_profile is False


def test_builtin_anyrouter_newapi_v1_paths(monkeypatch):
	monkeypatch.delenv('PROVIDERS', raising=False)

	config = AppConfig.load_from_env()
	anyrouter = config.providers['anyrouter']
	agentrouter = config.providers['agentrouter']

	assert anyrouter.login_path == '/sign-in'
	assert anyrouter.console_path == '/profile'
	assert anyrouter.sign_in_path == '/api/user/checkin'
	assert set(anyrouter.waf_cookie_names or []) == {'acw_tc', 'cdn_sec_tc', 'acw_sc__v2'}

	assert agentrouter.login_path == '/login'
	assert agentrouter.console_path == '/console'
	assert agentrouter.sign_in_path is None


def test_provider_profile_persistence_can_override_builtin(monkeypatch):
	monkeypatch.setenv(
		'PROVIDERS',
		json.dumps(
			{
				'anyrouter': {'domain': 'https://anyrouter.top', 'persist_profile': False},
				'agentrouter': {'domain': 'https://agentrouter.org', 'persist_profile': True},
			}
		),
	)

	config = AppConfig.load_from_env()

	assert config.providers['anyrouter'].persist_profile is False
	assert config.providers['agentrouter'].persist_profile is True


def test_custom_provider_profile_persistence_defaults_to_false(monkeypatch):
	monkeypatch.setenv('PROVIDERS', json.dumps({'custom': {'domain': 'https://custom.example.com'}}))

	config = AppConfig.load_from_env()

	assert config.providers['custom'].persist_profile is False


def test_provider_from_dict_inherits_profile_persistence_from_defaults():
	defaults = ProviderConfig(
		name='custom',
		domain='https://old.example.com',
		console_path='/profile',
		persist_profile=True,
	)

	provider = ProviderConfig.from_dict(
		'custom',
		{'domain': 'https://new.example.com'},
		defaults=defaults,
	)

	assert provider.persist_profile is True
	assert provider.console_path == '/profile'


def test_load_accounts_config_supports_access_token(monkeypatch):
	monkeypatch.setenv(
		'ANYROUTER_ACCOUNTS',
		json.dumps([{'name': 'Token Account', 'access_token': 'pat_test_123', 'api_user': '42'}]),
	)

	accounts = load_accounts_config()

	assert accounts is not None
	assert len(accounts) == 1
	assert accounts[0].has_access_token() is True
	assert accounts[0].access_token == 'pat_test_123'
	assert accounts[0].api_user == '42'
