from textutil import truncate_utf8


def nbytes(s):
    return len(s.encode("utf-8"))


def test_emoji_not_split():
    assert truncate_utf8("😀😀😀", 7) == "😀..."
    assert truncate_utf8("😀😀😀", 6) == "..."


def test_few_chars_many_bytes():
    out = truncate_utf8("ééééé", 6)
    assert out == "é..."
    assert nbytes(out) <= 6


def test_cjk():
    assert truncate_utf8("日本語テキスト", 10) == "日本..."


def test_exact_fit_unchanged():
    assert truncate_utf8("héllo", 6) == "héllo"


def test_multibyte_ellipsis_counts_in_bytes():
    out = truncate_utf8("abcdefgh", 6, ellipsis="…")
    assert out == "abc…"
    assert nbytes(out) == 6
    assert nbytes(truncate_utf8("abcdefgh", 2, ellipsis="…")) <= 2
