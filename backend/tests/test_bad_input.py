from app.engine.network import _is_public
from app.engine.urls import extract_urls, parse


def test_impossible_port_is_dropped():
    assert parse("http://gtbank-verify.xyz:99999/login").url == "http://gtbank-verify.xyz/login"
    assert parse("http://a.com:abc/").url == "http://a.com/"


def test_unparseable_link_is_ignored():
    assert extract_urls("open http://[abc/ now") == []


def test_carrier_grade_nat_is_not_public():
    assert not _is_public("100.100.100.200")
    assert _is_public("8.8.8.8")
