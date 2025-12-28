import pytest

from src.server.codec import CoAPCodec

@pytest.fixture
def codec():
    return CoAPCodec()


def test_a_plus_b():
    assert 1 + 2, 3
