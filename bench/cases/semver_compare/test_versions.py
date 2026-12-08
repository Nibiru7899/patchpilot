from versions import compare, latest


def test_patch_bump():
    assert compare("1.2.3", "1.2.4") == -1


def test_prerelease_is_older():
    assert compare("1.0.0-rc1", "1.0.0") == -1


def test_two_digit_minor():
    assert compare("1.10.0", "1.9.0") == 1


def test_latest():
    assert latest(["1.9.0", "1.10.0", "1.2.0"]) == "1.10.0"
