"""Single-result queries and extraction from the same 100-card tree."""

import re

from bs4 import BeautifulSoup
from workload import CARDS, HTML, extract, parse


def cases():
    tree = parse()
    card = tree.find("article")
    pattern = re.compile("^footer$")
    assert tree.find("footer").string == "Кінець"
    assert tree.find("aside") is None
    assert tree.find(id="p99") is tree.find_all("article")[-1]
    assert card.find("span", class_="price").string == "100 грн"
    assert card.find("h2", recursive=False) is card.contents[0]
    assert tree.find(string="Кінець") is tree.footer.string
    assert len(extract(tree)) == CARDS
    return {
        "first": (lambda: tree.find("title"), 4500),
        "last": (lambda: tree.find("footer"), 90),
        "miss": (lambda: tree.find("aside"), 90),
        "id": (lambda: tree.find(id="p99"), 45),
        "class": (lambda: card.find("span", class_="price"), 3000),
        "direct": (lambda: card.find("h2", recursive=False), 4500),
        "string": (lambda: tree.find(string="Кінець"), 75),
        "regex_control": (lambda: tree.find(pattern), 35),
        "extract": (lambda: extract(tree), 20),
        "parse_extract": (lambda: extract(parse()), 5),
    }


def combined_cases(page):
    """Compare both optimizations to upstream. HTTP is outside all timers."""
    tree = parse()
    jobs = {
        "parse_html": (parse, 5),
        "parse_lxml": (lambda: BeautifulSoup(HTML, "lxml"), 7),
        "extract": (lambda: extract(tree), 20),
        "parse_extract": (lambda: extract(parse()), 5),
        "lxml_extract": (lambda: extract(BeautifulSoup(HTML, "lxml")), 6),
    }
    if page is not None:
        from books import books

        catalogue = BeautifulSoup(page, "html.parser")
        rows = books(catalogue)
        if len(rows) != 20 or rows != books(BeautifulSoup(page, "lxml")):
            raise ValueError("Unexpected Books to Scrape page or parser mismatch")
        jobs.update({
            "books_extract": (lambda: books(catalogue), 30),
            "books_html": (lambda: books(BeautifulSoup(page, "html.parser")), 4),
            "books_lxml": (lambda: books(BeautifulSoup(page, "lxml")), 5),
        })
    return jobs
