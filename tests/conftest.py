"""Shared pytest fixtures for NavaKart automated and security tests."""

import pytest

from app import create_app


@pytest.fixture()
def app():
    """Create a fresh Flask app instance configured for testing."""
    application = create_app("testing")
    yield application


@pytest.fixture()
def client(app):
    """Return a Flask test client."""
    return app.test_client()


@pytest.fixture()
def runner(app):
    """Return a Flask CLI test runner."""
    return app.test_cli_runner()
