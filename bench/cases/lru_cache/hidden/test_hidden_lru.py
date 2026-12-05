import random

from lru import LRUCache


def test_capacity_one_keeps_latest():
    cache = LRUCache(1)
    cache.put("a", 1)
    cache.put("b", 2)
    assert "a" not in cache
    assert cache.get("b") == 2
    assert len(cache) == 1


def test_longer_access_pattern_capacity_three():
    cache = LRUCache(3)
    cache.put("a", 1)
    cache.put("b", 2)
    cache.put("c", 3)
    cache.get("a")
    cache.put("d", 4)  # evicts b
    cache.get("c")
    cache.put("e", 5)  # evicts a
    assert "b" not in cache
    assert "a" not in cache
    assert [cache.get(k) for k in ("c", "d", "e")] == [3, 4, 5]


def test_update_refreshes_recency():
    cache = LRUCache(2)
    cache.put("a", 1)
    cache.put("b", 2)
    cache.put("a", 10)
    cache.put("c", 3)  # b is now least recently used
    assert "b" not in cache
    assert cache.get("a") == 10
    assert cache.get("c") == 3


def test_missing_get_does_not_change_eviction_order():
    cache = LRUCache(2)
    cache.put("x", 1)
    cache.put("y", 2)
    assert cache.get("zzz", "dflt") == "dflt"
    cache.put("z", 3)
    assert "x" not in cache
    assert "y" in cache and "z" in cache


def test_evicted_key_returns_default_and_falsy_values_kept():
    cache = LRUCache(2)
    cache.put(1, None)
    cache.put(2, 0)
    assert cache.get(1, "dflt") is None
    cache.put(3, "")  # evicts 2 (1 was just read)
    assert cache.get(2, "gone") == "gone"
    assert cache.get(1, "dflt") is None
    assert cache.get(3, "dflt") == ""
    assert len(cache) == 2


def test_matches_reference_model_on_random_ops():
    rng = random.Random(42)
    for capacity in (1, 2, 3, 5):
        cache = LRUCache(capacity)
        model = []  # list of [key, value], least recently used first
        for step in range(400):
            key = rng.randint(0, 7)
            if rng.random() < 0.5:
                for i, (k, _) in enumerate(model):
                    if k == key:
                        del model[i]
                        break
                else:
                    if len(model) >= capacity:
                        model.pop(0)
                model.append([key, step])
                cache.put(key, step)
            else:
                expected = None
                for i, (k, v) in enumerate(model):
                    if k == key:
                        expected = v
                        model.append(model.pop(i))
                        break
                assert cache.get(key) == expected
            assert len(cache) == len(model)
            assert sorted(k for k in range(8) if k in cache) == sorted(k for k, _ in model)
