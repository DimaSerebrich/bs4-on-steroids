"""Full recursive searches must follow the same links as Tag.descendants."""

import pytest

from bs4 import BeautifulSoup, NavigableString, Tag
from bs4.element import ResultSet
from . import LXML_PRESENT


def test_subtree_boundaries_after_edits():
    tree = BeautifulSoup(
        '<main>text<a id="1"></a><!-- note --><b><a id="2"></a></b></main>'
        '<a id="3"></a>', "html.parser"
    )
    main = tree.main
    first, nested, outside = tree.find_all("a")
    assert main.find_all(True) == [first, main.b, nested]
    assert main.find_all("a", recursive=False) == [first]
    assert main.find_all("a", id=True) == [first, nested]
    assert main.find_all("a", limit=1) == [first]

    main.extract()
    assert main.find_all("a") == [first, nested]
    assert tree.find_all("a") == [outside]
    main.append(outside)
    tree.append(main)
    assert tree.find_all("a") == [first, nested, outside]
    main.clear()
    result = main.find_all("a")
    assert isinstance(result, ResultSet) and not result
    assert result.source.match(tree.new_tag("a"))


def test_iterative_walk_on_deep_and_wide_branches():
    size = 1500
    tree = BeautifulSoup(
        "<div>" * size + "<i></i>" + "</div>" * size + "x<i></i>" * size,
        "html.parser",
    )
    tags = tree.find_all()
    assert len(tags) == size * 2 + 1
    assert tags[0] is tree.contents[0] and tags[-1] is tree.contents[-1]
    assert tags[0].find_all("i") == [tags[size]]
    assert len(tree.find_all("i")) == size + 1
    assert tree.find_all("missing") == []


def test_filter_saves_the_successor_before_detaching_the_current_node():
    tree = BeautifulSoup(
        '<main><i id="1"></i><i id="2"></i><i id="3"></i></main><i id="4"></i>',
        "html.parser",
    )
    main = tree.main
    original = list(main.contents)

    def remove_first(value):
        if value == "1":
            original[0].extract()
        return True

    assert main.find_all("i", id=remove_first) == original
    assert main.find_all("i") == original[1:]


def test_tag_and_string_subclasses_in_document_order():
    class CustomTag(Tag):
        pass

    class CustomString(NavigableString):
        pass

    tree = BeautifulSoup(
        "x<i>one</i><!-- gap --><i>two</i>", "html.parser",
        element_classes={Tag: CustomTag, NavigableString: CustomString},
    )
    expected = [tree.contents[1], tree.contents[3]]
    assert type(tree.contents[0]) is CustomString
    assert all(type(item) is CustomTag for item in expected)
    assert tree.find_all(True) == tree.find_all("i") == expected
    assert tree.find_all("i", id=False) == expected


def test_custom_descendants_are_respected():
    class LastOnly(Tag):
        @property
        def descendants(self):
            yield self.contents[-1]

    tree = BeautifulSoup(
        '<main><i id="1"></i><i id="2"></i></main>', "html.parser",
        element_classes={Tag: LastOnly},
    )
    main = tree.contents[0]
    assert main.find_all("i") == [main.contents[-1]]
    assert main.find_all(id=True) == [main.contents[-1]]


def test_custom_generator_is_respected():
    class ReverseChildren(Tag):
        def _generator_for_recursive(self, recursive):
            return reversed(self.contents)

    tree = BeautifulSoup(
        '<main><i id="1"></i><i id="2"></i></main>', "html.parser",
        element_classes={Tag: ReverseChildren},
    )
    main = tree.contents[0]
    assert main.find_all(True) == list(reversed(main.contents))


def test_instance_search_override_is_respected(monkeypatch):
    tree = BeautifulSoup("<a></a><a></a>", "html.parser")
    marker = ResultSet(None)
    monkeypatch.setattr(tree, "_find_all", lambda *args, **kwargs: marker)
    assert tree.find_all("a") is marker


@pytest.mark.skipif(not LXML_PRESENT, reason="requires lxml")
def test_xml_local_names_preserve_prefix_and_subtree_boundary():
    tree = BeautifulSoup(
        '<r xmlns:p="urn:p"><s><p:a/><a/></s><p:a/></r>', "xml"
    )
    section = tree.r.s
    first, second = section.contents
    assert section.find_all("a") == [first, second]
    assert section.find_all("p:a") == [first]
    assert section.find_all("a", id=False) == [first, second]
