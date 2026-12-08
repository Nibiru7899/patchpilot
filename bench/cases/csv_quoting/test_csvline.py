from csvline import parse_line


def test_plain_fields():
    assert parse_line("a,b,c") == ["a", "b", "c"]


def test_empty_fields():
    assert parse_line("a,,c,") == ["a", "", "c", ""]


def test_quoted_separator():
    assert parse_line('x,"1,000",y') == ["x", "1,000", "y"]


def test_doubled_quote_is_literal():
    assert parse_line('id,"He said ""no""",3') == ["id", 'He said "no"', "3"]
