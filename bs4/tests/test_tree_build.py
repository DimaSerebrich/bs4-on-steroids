"""Regression cases for the parser's text and attribute construction paths."""

import pytest

from bs4 import BeautifulSoup, SoupStrainer
from bs4.builder import HTMLTreeBuilder
from bs4.element import (
    AttributeDict,
    AttributeValueList,
    Comment,
    NavigableString,
    Script,
    Stylesheet,
)
from . import LXML_PRESENT


def links(node):
    return (node.parent, node.previous_element, node.next_element,
            node.previous_sibling, node.next_sibling)


def test_text_is_linked_once_and_standalone_strings_are_detached(monkeypatch):
    setups = []
    original = NavigableString.setup

    def observe(self, *args, **kwargs):
        if type(self) is NavigableString:
            setups.append(str(self))
        return original(self, *args, **kwargs)

    monkeypatch.setattr(NavigableString, "setup", observe)
    soup = BeautifulSoup("<p>a&amp;b<b>c</b>d</p>", "html.parser")
    assert setups == ["a&b", "c", "d"]
    p = soup.p
    left, bold, right = p.contents
    assert left.parent is p and right.parent is p
    assert left.next_element is left.next_sibling is bold
    assert right.previous_element is bold.string and right.previous_sibling is bold
    assert right.next_element is right.next_sibling is None
    assert not left.hidden
    assert links(soup.new_string("text")) == (None,) * 5
    assert links(NavigableString(b"text")) == (None,) * 5
    assert links(right.extract()) == (None,) * 5
    assert bold.next_sibling is None and bold.string.next_element is None


def test_custom_container_and_special_text():
    calls = []

    class CustomText(NavigableString):
        def setup(self, *args, **kwargs):
            super().setup(*args, **kwargs)
            calls.append(self.parent)

    soup = BeautifulSoup("<p>t</p>", "html.parser",
                         element_classes={NavigableString: CustomText})
    assert type(soup.p.string) is CustomText
    assert len(calls) == 2 and calls[0] is None and calls[1] is soup.p
    soup = BeautifulSoup("<script>1</script><style>p{}</style><!--x-->", "html.parser")
    assert [type(n) for n in soup.descendants if isinstance(n, NavigableString)] == [
        Script, Stylesheet, Comment
    ]


def test_insertion_hooks_receive_initialized_nodes():
    seen = []

    class Observer(BeautifulSoup):
        def object_was_parsed(self, node, *args, **kwargs):
            seen.append(links(node))
            return super().object_was_parsed(node, *args, **kwargs)

    Observer("<b>text</b>", "html.parser")
    soup = BeautifulSoup("", "html.parser")
    insert = soup.object_was_parsed

    def inspect(node):
        seen.append(links(node))
        insert(node)

    soup.object_was_parsed = inspect
    soup.handle_data("extra")
    soup.endData()
    assert seen == [(None,) * 5, (None,) * 5]


def test_filter_discards_buffer_before_next_text():
    soup = BeautifulSoup("ignore<a>ok&amp;more</a>skip<a>again</a>", "html.parser",
                         parse_only=SoupStrainer("a"))
    assert list(soup.strings) == ["ok&more", "again"]
    assert soup.current_data == []


def test_unicode_attributes_and_repeated_normalization():
    builder = HTMLTreeBuilder()
    attrs = AttributeDict({"class": " one\t two\u00a0三\u2003四\x1c", "rel": "  "})
    assert builder._replace_cdata_list_attribute_values("a", attrs) is attrs
    values = attrs["class"]
    assert type(values) is AttributeValueList and values == ["one", "two", "三", "四"]
    assert attrs["rel"] == []
    builder._replace_cdata_list_attribute_values("a", attrs)
    assert attrs["class"] is values


def test_custom_attributes_can_add_keys_while_splitting():
    class RecordingDict(AttributeDict):
        def __setitem__(self, key, value):
            super().__setitem__(key, value)
            if isinstance(value, list):
                self["tokens"] = len(value)

    attrs = RecordingDict({"class": "first second"})
    HTMLTreeBuilder()._replace_cdata_list_attribute_values("p", attrs)
    assert attrs == {"class": ["first", "second"], "tokens": 2}

    class RecordingList(AttributeValueList):
        def __init__(self, values):
            super().__init__(values)
            attrs["tokens"] = len(self)

    attrs = {"class": "one two"}
    builder = HTMLTreeBuilder(attribute_value_list_class=RecordingList)
    builder._replace_cdata_list_attribute_values("p", attrs)
    assert attrs["tokens"] == 2 and type(attrs["class"]) is RecordingList


@pytest.mark.skipif(not LXML_PRESENT, reason="requires lxml")
def test_inherited_and_rebound_attribute_namespaces():
    soup = BeautifulSoup(
        '<r xmlns:p="urn:a"><a p:x="1" y="2"/><b xmlns:p="urn:b" p:x="3"/>'
        '<c plain="4"/><d p:x="5"/></r>', "xml"
    )
    assert [t["p:x"] for t in (soup.a, soup.b, soup.d)] == ["1", "3", "5"]
    for node, expected in ((soup.a, "urn:a"), (soup.b, "urn:b"), (soup.d, "urn:a")):
        key = next(k for k in node.attrs if k == "p:x")
        assert key.namespace == expected
    assert soup.c.attrs == {"plain": "4"}
