"""Tests for the datahelpers."""

from relac.data_helpers import _format_isbn, _isbn10, _render_markdown


def test_format_isbn_none_value() -> None:
    """Test if we get a empty value when input is None."""
    assert _format_isbn(None) == ''


def test_format_isbn_int_value() -> None:
    """Test if we get the correct value when input is a integer."""
    assert _format_isbn(9781865150109) == '978-1-86515-010-9'


def test_format_isbn_str_value() -> None:
    """Test if we get the correct value when input is a string."""
    assert _format_isbn('9781865150109') == '978-1-86515-010-9'


def test_isbn13_to_isbn10_conversion_none_value() -> None:
    """Test if we can convert from ISBN-13 to ISBN-10."""
    assert _isbn10(None) is None


def test_isbn13_to_isbn10_conversion_correct_value() -> None:
    """Test if we can convert from ISBN-13 to ISBN-10."""
    assert _isbn10(9781865150109) == '186515010X'


def test_render_markdown_bold() -> None:
    """Test if we can render a trivial markdown into HTML."""
    assert (
        _render_markdown('**Test code**')
        == '<p><strong>Test code</strong></p>\n'
    )


def test_render_markdown_html() -> None:
    """Test if HTML get's escaped."""
    assert '<b>' not in _render_markdown('<b>test</b>')
    assert '<script>' not in _render_markdown('<script>alert("test");</script>')
