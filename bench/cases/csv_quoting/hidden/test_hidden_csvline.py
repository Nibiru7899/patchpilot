from csvline import parse_line


def test_field_that_is_only_a_quote():
    assert parse_line('""""') == ['"']


def test_empty_quoted_field():
    assert parse_line('"",a') == ["", "a"]


def test_trailing_doubled_quote():
    assert parse_line('"say ""hi"""') == ['say "hi"']


def test_tab_separator_with_quotes():
    assert parse_line('a\t"b""\tc"\td', sep="\t") == ["a", 'b"\tc', "d"]


def test_many_escaped_quotes():
    assert parse_line('"""a"",""b"""') == ['"a","b"']
