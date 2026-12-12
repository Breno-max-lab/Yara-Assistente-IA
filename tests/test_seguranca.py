import json

import pytest

from yara.seguranca import esc, js_string, url_http_valida, youtube_id


def test_esc_neutraliza_html():
    assert esc('<img src=x onerror="alert(1)">') == "&lt;img src=x onerror=&quot;alert(1)&quot;&gt;"
    assert esc(None) == ""


def test_js_string_nao_fecha_script():
    literal = js_string("fim </script><script>alert(1)</script> `${x}`")
    assert "</script>" not in literal
    assert json.loads(literal.replace("<\\/", "</")) == "fim </script><script>alert(1)</script> `${x}`"


@pytest.mark.parametrize(
    "url, esperado",
    [
        ("https://www.youtube.com/watch?v=abcdefghijk", "abcdefghijk"),
        ("https://youtube.com/watch?v=abcdefghijk&t=30", "abcdefghijk"),
        ("https://youtu.be/abcdefghijk?si=xyz", "abcdefghijk"),
        ("https://m.youtube.com/shorts/abcdefghijk", "abcdefghijk"),
        ("https://www.youtube.com/embed/abcdefghijk", "abcdefghijk"),
        ("https://vimeo.com/abcdefghijk", None),
        ("https://evil.com/watch?v=abcdefghijk", None),
        ("https://www.youtube.com/watch?v=curto", None),
        ("", None),
        (None, None),
    ],
)
def test_youtube_id(url, esperado):
    assert youtube_id(url) == esperado


def test_url_http_valida():
    assert url_http_valida("https://exemplo.org/x")
    assert not url_http_valida("javascript:alert(1)")
    assert not url_http_valida("")
