"""Full recursive scans plus limited and non-recursive control queries."""

from bs4 import BeautifulSoup
from workload import CARDS, parse


def cases():
    tree = parse()
    main = tree.find("main")
    wide = BeautifulSoup("<i></i>" * 1000, "html.parser")
    deep = BeautifulSoup("<div>" * 1200 + "<i></i>" + "</div>" * 1200, "html.parser")
    links = tree.find_all("a")
    assert len(list(tree.descendants)) == 1109
    assert len(tree.find_all(True)) == 606
    assert len(links) == CARDS and tree.find_all("a", href=True) == links
    assert len(tree.find_all("article", class_="sale")) == CARDS // 4
    assert not tree.find_all("aside") and not main.find_all("footer")
    assert len(wide.find_all("i")) == 1000 and len(deep.find_all("i")) == 1
    assert tree.find_all("a", limit=10) == links[:10]
    assert main.find_all("article", recursive=False) == main.contents
    return {
        "all_tags": (lambda: tree.find_all(True), 260),
        "name": (lambda: tree.find_all("a"), 280),
        "miss": (lambda: tree.find_all("aside"), 280),
        "class": (lambda: tree.find_all("article", class_="sale"), 140),
        "href": (lambda: tree.find_all("a", href=True), 160),
        "subtree": (lambda: main.find_all("footer"), 280),
        "wide": (lambda: wide.find_all("i"), 145),
        "deep": (lambda: deep.find_all("i"), 130),
        "limit": (lambda: tree.find_all("a", limit=10), 850),
        "direct": (lambda: main.find_all("article", recursive=False), 1100),
    }
