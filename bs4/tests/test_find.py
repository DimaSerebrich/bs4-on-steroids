"""First-match shortcuts must behave like the original limit-one search."""

import re

import pytest

from bs4 import BeautifulSoup, SoupStrainer, Tag
from bs4.element import Comment, ResultSet
from bs4.filter import ElementFilter
from bs4._warnings import AttributeResemblesVariableWarning
from . import LXML_PRESENT


def test_simple_queries_skip_filter_and_result_set(monkeypatch):
    soup = BeautifulSoup(
        '<main>text<a class="hot red" href="">link</a><!--note-->'
        '<b id="last"></b></main>', "html.parser"
    )
    main = soup.contents[0]
    text, link, comment, last = main.contents

    def unexpected(*args, **kwargs):
        pytest.fail("A simple find() constructed a filter or result set")

    monkeypatch.setattr(SoupStrainer, "__init__", unexpected)
    monkeypatch.setattr(ResultSet, "__init__", unexpected)
    assert main.find() is main.find(True) is link
    assert soup.find("b") is soup.find(id="last") is last
    assert main.find("a", href=True) is link
    assert main.find(href=False) is last
    assert main.find("a", class_="red") is link
    assert main.find("a", "hot") is link
    assert main.find(attrs={"class": "hot red"}) is link
    assert main.find(string="text") is text
    assert main.find(string="note") is comment and isinstance(comment, Comment)
    assert soup.find("a", recursive=False) is None
    assert soup.find("missing") is main.find(id="missing") is None
    assert last.find() is None


def test_first_match_stays_inside_the_requested_subtree_after_edits():
    soup = BeautifulSoup("<div><p><a>1</a></p><a>2</a></div><a>3</a>", "html.parser")
    first, second, outside = soup.find_all("a")
    div = soup.div
    assert div.find("a") is first
    assert div.find("a", recursive=False) is second
    first.extract()
    assert div.find("a") is second
    second.extract()
    assert div.find("a") is None
    assert soup.find("a") is outside
    div.append(first)
    assert div.find("a") is first


def test_class_tokens_empty_attributes_and_literal_keyword_names():
    soup = BeautifulSoup(
        '<a class_="red"></a><a class=""></a><a class="blue red" href=""></a>',
        "html.parser",
    )
    literal, empty, both = soup.find_all("a")
    assert soup.find(attrs={"class_": "red"}) is literal
    assert soup.find(class_="") is soup.find(class_=True) is empty
    assert soup.find(class_=False) is literal
    assert soup.find(class_="red") is soup.find(class_="blue red") is both
    assert soup.find(class_="red blue") is None
    assert soup.find(href=True) is soup.find(href="") is both
    assert soup.find("a", {"class": "missing"}, class_="blue") is both


def test_complex_filters_and_empty_string_keep_their_rules():
    soup = BeautifulSoup('<p id="1">one</p><p id="2">two</p>', "html.parser")
    first, second = soup.find_all("p")
    seen = []

    def match(value):
        seen.append(value)
        return value == "2"

    assert soup.find("p", id=match) is second
    assert seen == ["1", "2"]
    assert soup.find(SoupStrainer("p", id="2")) is second
    assert soup.find(ElementFilter(lambda node: node is first.string)) is first.string
    assert soup.find(["p", "a"], string=re.compile("tw")) is second
    assert soup.find(string="") is None
    assert soup.find("p", id="1", string="two") is None
    assert soup.find(b"p", attrs={"id": ["2", "3"]}) is second
    result = soup.find_all("p", limit=1)
    assert isinstance(result, ResultSet) and isinstance(result.source, SoupStrainer)
    assert len(result) == 1 and result[0] is first


def test_warnings_and_reserved_arguments():
    soup = BeautifulSoup('<a _class="hot" limit="1" generator="g">link</a>', "html.parser")
    link = soup.a
    with pytest.warns(DeprecationWarning, match="text"):
        assert soup.find(text="link") is link.string
    with pytest.warns(AttributeResemblesVariableWarning):
        assert soup.find(_class="hot") is link
    for key in ("limit", "generator"):
        with pytest.raises(TypeError):
            soup.find(**{key: link[key]})
        assert soup.find(attrs={key: link[key]}) is link


def test_custom_search_and_attribute_hooks():
    class CustomSoup(BeautifulSoup):
        def _find_all(self, name, attrs, string, limit, generator, **kwargs):
            assert limit == 1
            return [self.contents[-1]]

    soup = CustomSoup("<p></p><a></a>", "html.parser")
    assert soup.find("p") is soup.contents[-1]

    class SpecialTag(Tag):
        def get(self, key, default):
            return "substitute" if key == "id" else super().get(key, default)

    soup = BeautifulSoup("<p></p>", "html.parser", element_classes={Tag: SpecialTag})
    assert soup.find(id="substitute") is soup.p
    soup._find_all = lambda *args, **kwargs: []
    assert soup.find("p") is None


@pytest.mark.skipif(not LXML_PRESENT, reason="requires lxml")
def test_local_and_qualified_names():
    soup = BeautifulSoup(
        '<r xmlns:x="urn:x" xmlns:y="urn:y"><x:a/><y:a id="2"/></r>', "xml"
    )
    first, second = soup.r.contents
    assert soup.find("a") is soup.find("x:a") is first
    assert soup.find("y:a") is soup.find("a", id="2") is second
    assert soup.find("z:a") is None
