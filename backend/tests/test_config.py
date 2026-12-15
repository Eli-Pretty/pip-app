import pytest
from pydantic import ValidationError

from app.config import Settings

ENV_KEYS = (
    "DATABASE_URL",
    "CLERK_JWKS_URL",
    "CLERK_ISSUER",
    "CLERK_AUTHORIZED_PARTIES",
    "ALLOWED_ORIGINS",
)


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for key in ENV_KEYS:
        monkeypatch.delenv(key, raising=False)


def make(**kwargs) -> Settings:
    # _env_file=None: ignore any real .env on the developer's machine.
    return Settings(_env_file=None, **kwargs)


def test_defaults_match_local_docker_setup():
    s = make()
    assert s.database_url == "postgresql+psycopg://pip:pip@localhost:5432/pip"
    assert s.clerk_jwks_url is None
    assert s.clerk_authorized_parties == []
    assert s.allowed_origins == ["http://localhost:3000"]


def test_environment_variables_override_defaults(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@db:5432/x")
    monkeypatch.setenv("CLERK_JWKS_URL", "https://a.example/.well-known/jwks.json")
    assert make().database_url == "postgresql+psycopg://u:p@db:5432/x"
    assert make().clerk_jwks_url == "https://a.example/.well-known/jwks.json"


def test_comma_separated_lists_are_split_and_trimmed(monkeypatch):
    monkeypatch.setenv("ALLOWED_ORIGINS", "https://a.com, https://b.com ,")
    monkeypatch.setenv("CLERK_AUTHORIZED_PARTIES", "https://a.com")
    s = make()
    assert s.allowed_origins == ["https://a.com", "https://b.com"]
    assert s.clerk_authorized_parties == ["https://a.com"]


def test_blank_clerk_values_mean_not_configured(monkeypatch):
    monkeypatch.setenv("CLERK_JWKS_URL", "")
    monkeypatch.setenv("CLERK_ISSUER", "   ")
    s = make()
    assert s.clerk_jwks_url is None
    assert s.clerk_issuer is None


def test_env_file_is_read_and_environment_wins(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text(
        "DATABASE_URL=postgresql+psycopg://pip:from-file@localhost/pip\n"
        "POSTGRES_PASSWORD=ignored-by-the-app\n"
    )
    assert "from-file" in Settings(_env_file=env_file).database_url
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://pip:from-shell@x/pip")
    assert "from-shell" in Settings(_env_file=env_file).database_url


def test_wrong_type_fails_loudly_at_startup():
    with pytest.raises(ValidationError):
        make(database_url=123)


def test_managed_host_urls_get_the_psycopg_driver():
    # Render/Heroku-style URLs must be pinned to psycopg 3.
    for given in ("postgres://u:p@host:5432/db", "postgresql://u:p@host:5432/db"):
        assert make(database_url=given).database_url == (
            "postgresql+psycopg://u:p@host:5432/db"
        )


def test_explicit_driver_is_left_alone():
    url = "postgresql+psycopg://u:p@host:5432/db"
    assert make(database_url=url).database_url == url
