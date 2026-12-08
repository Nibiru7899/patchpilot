from config import deep_merge


def test_nested_merge():
    base = {"db": {"host": "localhost", "port": 5432}, "debug": False}
    out = deep_merge(base, {"db": {"host": "prod"}, "debug": True})
    assert out == {"db": {"host": "prod", "port": 5432}, "debug": True}


def test_base_not_modified():
    base = {"db": {"host": "localhost", "port": 5432}}
    deep_merge(base, {"db": {"host": "prod"}})
    assert base == {"db": {"host": "localhost", "port": 5432}}
