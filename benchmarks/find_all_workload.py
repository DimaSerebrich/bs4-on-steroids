"""Multiple-result lookups on the same parsed 100-product catalogue."""

import re

from workload import CARDS, extract, parse


def cases():
    tree = parse()
    href = re.compile(r"^/item/\d+\?")
    links = tree.find_all("a")
    articles = tree.find_all("article")
    assert len(links) == len(articles) == CARDS
    assert tree.find_all("a", href=True) == tree.find_all("a", href=href) == links
    assert tree.find_all("a", class_="title", href=True) == links
    assert tree.find_all("article", class_="sale") == articles[::4]
    assert tree.find_all("article", class_="product sale") == articles[::4]
    assert tree.find_all("article", class_="sale", limit=5) == articles[:20:4]
    assert tree.find_all(id="p99") == articles[-1:]
    assert len(extract(tree)) == CARDS
    return {
        "class": (lambda: tree.find_all("article", class_="sale"), 75),
        "joined": (lambda: tree.find_all("article", class_="product sale"), 75),
        "id": (lambda: tree.find_all(id="p99"), 45),
        "href": (lambda: tree.find_all("a", href=True), 85),
        "miss": (lambda: tree.find_all("a", href=False), 85),
        "class_limit": (lambda: tree.find_all("article", class_="sale", limit=5), 320),
        "multi": (lambda: tree.find_all("a", class_="title", href=True), 65),
        "regex": (lambda: tree.find_all("a", href=href), 70),
        "name": (lambda: tree.find_all("a"), 250),
        "name_limit": (lambda: tree.find_all("a", limit=10), 800),
        "all_tags": (lambda: tree.find_all(True), 300),
        "extract": (lambda: extract(tree), 32),
    }
