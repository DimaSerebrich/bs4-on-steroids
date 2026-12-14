"""Regression cases for limited name searches and attribute matching."""

from bs4 import BeautifulSoup
from bs4.element import ResultSet, Tag
from bs4.filter import SoupStrainer


def test_limited_search_retains_source_and_distinct_nodes():
    tree = BeautifulSoup("<main><a></a><b><a></a></b><a></a></main>", "html.parser")
    main = tree.find("main")
    first, nested, last = main.find_all("a")
    result = main.find_all("a", limit=2)
    assert isinstance(result, ResultSet)
    assert isinstance(result.source, SoupStrainer)
    assert result.source.match(first) and not result.source.match(main)
    assert len(result) == 2 and result[0] is first and result[1] is nested
    assert main.find_all("a", recursive=False, limit=2)[1] is last
    assert last.find_previous("a") is nested
    assert first.find_next_sibling("a") is last
    assert first.find_parent("main") is main
    assert main.find("missing") is None


def test_limited_search_distinguishes_local_and_qualified_names():
    tree = BeautifulSoup("<main><a></a><a></a></main>", "html.parser")
    one, two = tree.find_all("a")
    one.prefix, two.prefix = "x", "y"
    assert tree.find("a") is one
    assert tree.find("y:a") is two
    assert tree.find_all("x:a", limit=2) == [one]


def test_limited_search_skips_falsey_tag():
    class Invisible(Tag):
        def __bool__(self):
            return False

    tree = BeautifulSoup("<a>visible</a>", "html.parser")
    visible = tree.find("a")
    tree.insert(0, Invisible(name="a"))
    assert tree.find("a") is visible


def test_multi_value_attribute_callback_order():
    tree = BeautifulSoup('<a class="hot red"></a><a class=""></a><a></a>', "html.parser")
    events = []

    def first(value):
        events.append((1, value))
        return False

    def second(value):
        events.append((2, value))
        return value == "hot red"

    assert tree.find_all("a", class_=[first, second]) == [tree.find("a")]
    assert events == [
        (1, "hot"), (1, "red"), (2, "hot"), (2, "red"),
        (1, "hot red"), (2, "hot red"), (1, ""), (2, ""),
        (1, None), (2, None),
    ]
