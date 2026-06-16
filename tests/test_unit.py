import string
import pytest
from app.utils.shortener import generate_alias


def test_alias_default_length():
    assert len(generate_alias()) == 7


def test_alias_custom_length():
    assert len(generate_alias(10)) == 10


def test_alias_charset():
    valid = set(string.ascii_letters + string.digits)
    for _ in range(50):
        alias = generate_alias()
        assert all(c in valid for c in alias), f"Invalid chars in alias: {alias}"


def test_alias_uniqueness():
    aliases = [generate_alias() for _ in range(500)]
    unique = set(aliases)
    # With 3.5T possible values, collision rate should be negligible
    assert len(unique) == 500
