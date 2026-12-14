"""Regression coverage for collecting matches without an intermediate list."""

import re

import pytest

from bs4 import BeautifulSoup, SoupStrainer, Tag
from bs4.element import ResultSet
from bs4.filter import ElementFilter
from . import LXML_PRESENT


def test_simple_scans_keep_a_reusable_source_and_distinct_matches(monkeypatch):
    tree = BeautifulSoup(
        '<main><a class="hot red"></a><b><a class="hot red"></a></b>'
        '<a class="hot red"></a></main>', "html.parser"
    )
    main = tree.main
    first, nested, last = main.find_all("a")

    def unexpected(*args, **kwargs):
        pytest.fail("Simple attribute searches dispatched the generic matcher")

    with monkeypatch.context() as patch:
        patch.setattr(SoupStrainer, "match", unexpected)
        patch.setattr(SoupStrainer, "matches_tag", unexpected)
        matches = main.find_all("a", class_="hot", limit=2)
        direct = main.find_all("a", "hot red", recursive=False)
        empty = main.find_all(attrs={"id": "missing"})
    assert len(matches) == 2 and matches[0] is first and matches[1] is nested
    assert len(direct) == 2 and direct[0] is first and direct[1] is last
    assert isinstance(matches, ResultSet) and isinstance(matches.source, SoupStrainer)
    assert matches.source.match(last) and not matches.source.match(main)
    assert main.find_all(matches.source)[2] is last
    assert isinstance(empty, ResultSet) and not empty
    assert empty.source.match(tree.new_tag("p", id="missing"))


def test_no_temporary_result_list(monkeypatch):
    tree = BeautifulSoup('<a class="hot">1</a><a>2</a>', "html.parser")
    original = ResultSet.__init__

    def observe(self, source, result=()):
        assert not isinstance(result, list)
        original(self, source, result)

    monkeypatch.setattr(ResultSet, "__init__", observe)
    assert len(tree.find_all()) == 2
    assert len(tree.find_all("a")) == 2
    assert len(tree.find_all("a", limit=1)) == 1
    assert len(tree.find_all(class_="hot")) == 1
    assert len(tree.find_all(re.compile("a"))) == 2
    assert len(tree.find_all(string=True, limit=1)) == 1


def test_limits_and_lazy_attribute_access():
    calls = []

    class Watch(Tag):
        def get(self, key, default=None):
            calls.append((self.name, self.attrs.get("id")))
            return super().get(key, default)

    tree = BeautifulSoup(
        '<div><a id="1"></a><a id="2"></a><a id="3"></a></div>',
        "html.parser", element_classes={Tag: Watch},
    )
    # The upstream name-only shortcut treats zero as unlimited. Filtered
    # searches stop after the first match for a zero or negative limit.
    assert len(tree.find_all("a", limit=0)) == 3
    assert len(tree.find_all(True)) == 4
    for limit, count in [(0, 1), (-1, 1), (True, 1), (2, 2), (None, 3)]:
        calls.clear()
        assert len(tree.find_all("a", id=True, limit=limit)) == count
        assert calls == [("a", str(i+1)) for i in range(count)]


def test_class_tokens_empty_lists_and_combined_rules():
    tree = BeautifulSoup(
        '<a class="hot red" href=""></a><a class=""></a><a class_="hot"></a>',
        "html.parser",
    )
    first, empty, missing = tree.find_all("a")
    assert tree.find_all("a", class_="red") == [first]
    assert tree.find_all(attrs={"class": "hot red"}) == [first]
    assert tree.find_all("a", class_="red hot") == []
    assert tree.find_all(class_="") == [empty]
    assert tree.find_all(class_=False) == [missing]
    assert tree.find_all(class_=True) == [first, empty]
    assert tree.find_all(attrs={"class_": "hot"}) == [missing]
    assert tree.find_all("a", {"class": "other"}, class_="hot") == [first]
    assert tree.find_all("a", href=True, class_=re.compile("red")) == [first]
    assert tree.find_all("a", href=None) == [empty, missing]


def test_callable_order_and_short_circuit():
    tree = BeautifulSoup(
        '<b></b><a class="hot red"></a><a class=""></a><a></a>', "html.parser"
    )
    events = []

    def first(value):
        events.append((1, value))
        return False

    def second(value):
        events.append((2, value))
        return value == "hot red"

    expected = [
        (1, "hot"), (1, "red"), (2, "hot"), (2, "red"),
        (1, "hot red"), (2, "hot red"),
    ]
    assert tree.find_all("a", class_=[first, second], limit=1) == [tree.a]
    assert events == expected
    events.clear()
    assert tree.find_all("a", class_=[first, second]) == [tree.a]
    assert events == expected + [(1, ""), (2, ""), (1, None), (2, None)]


def test_exhausted_callback_is_an_error_and_does_not_end_the_search():
    tree = BeautifulSoup('<a href="1"></a><a href="2"></a>', "html.parser")
    decisions = iter([True])
    with pytest.raises(RuntimeError, match="generator raised StopIteration") as error:
        tree.find_all("a", href=lambda value: next(decisions))
    assert isinstance(error.value.__cause__, StopIteration)


def test_custom_filter_gets_original_generator_and_limit():
    class Custom(ElementFilter):
        def find_all(self, generator, limit):
            assert limit == 2
            return ResultSet(self, [next(generator)])

    tree = BeautifulSoup("text<b></b>", "html.parser")
    matcher = Custom()
    result = tree.find_all(matcher, limit=2)
    assert result.source is matcher and result[0] is tree.contents[0]


def test_reverse_and_sibling_queries_keep_document_order():
    tree = BeautifulSoup('<a id="1"></a><b><a id="2"></a></b><a id="3"></a>', "html.parser")
    first, middle, last = tree.find_all("a")
    assert last.find_all_previous("a", id=True) == [middle, first]
    assert first.find_all_next("a", id=True, limit=1) == [middle]
    assert first.find_next_siblings("a", id=True) == [last]
    assert last.find_previous_siblings("a", id=True) == [first]


@pytest.mark.skipif(not LXML_PRESENT, reason="requires lxml")
def test_xml_prefix_and_local_name_with_attributes():
    tree = BeautifulSoup(
        '<r xmlns:x="urn:x" xmlns:y="urn:y"><x:a id="1"/><y:a id="2"/></r>', "xml"
    )
    first, second = tree.r.contents
    assert tree.find_all("x:a") == [first]
    assert tree.find_all("a", id=True) == [first, second]
    assert tree.find_all("y:a", id=True, limit=1) == [second]
    assert tree.find_all("a", id=re.compile("2")) == [second]
