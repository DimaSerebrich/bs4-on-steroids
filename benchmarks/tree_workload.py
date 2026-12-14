"""Offline construction cases. Inputs are built before timing."""
from functools import partial

from bs4 import BeautifulSoup

from workload import HTML, extract, parse


TEXT = "<main>" + "<p>Київ <b>текст</b> далі <i>мова</i> кінець</p>\n" * 180 + "</main>"
ATTRS = "<main>" + (
    '<a class="tile hot wide" href="/go" rel="tag nofollow" title="link"></a>'
    '<input class="many  words" id="x" disabled type="text">'
) * 220 + "</main>"
EMPTY = "<main>" + "<div><br><span></span></div>" * 160 + "</main>"
XML = '<r xmlns:m="urn:test">' + (
    '<m:item m:id="甲" title="one">Київ</m:item><item ref="b">test</item>'
) * 180 + "</r>"
SMALL = '<p class="lead">Some <a href="/">text</a>.</p>'


def cases():
    return {
        "parse_html": (parse, 5),
        "parse_lxml": (partial(BeautifulSoup, HTML, "lxml"), 6),
        "text_html": (partial(BeautifulSoup, TEXT, "html.parser"), 5),
        "text_lxml": (partial(BeautifulSoup, TEXT, "lxml"), 6),
        "attrs_html": (partial(BeautifulSoup, ATTRS, "html.parser"), 5),
        "attrs_lxml": (partial(BeautifulSoup, ATTRS, "lxml"), 8),
        "empty_html": (partial(BeautifulSoup, EMPTY, "html.parser"), 8),
        "small_html": (partial(BeautifulSoup, SMALL, "html.parser"), 300),
        "xml": (partial(BeautifulSoup, XML, "xml"), 10),
        "parse_extract": (lambda: extract(parse()), 4),
    }
