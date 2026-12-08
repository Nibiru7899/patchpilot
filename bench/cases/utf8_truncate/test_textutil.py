from textutil import truncate_utf8


def test_short_ascii_unchanged():
    assert truncate_utf8("hello", 10) == "hello"


def test_ascii_cut_with_ellipsis():
    assert truncate_utf8("hello world", 8) == "hello..."


def test_accented_text_fits_in_bytes():
    out = truncate_utf8("héllo wörld", 8)
    assert len(out.encode("utf-8")) <= 8
    assert out == "héll..."
