"""Fixed, offline catalogue. Only the callables in cases() are timed."""

from hashlib import sha256
import json

from bs4 import BeautifulSoup, Tag

CARDS = 100
HTML = (
    '<!DOCTYPE html><html><head><title>Каталог</title></head><body><main>'
    + "".join(
        f'<article id="p{i}" class="product {"sale" if i % 4 == 0 else "regular"}">'
        f'<h2><a class="title" href="/item/{i}?a=1&amp;b=2">Книга {i}</a></h2>'
        f'<span class="price">{100 + i} грн</span>'
        f'<p> Автор <b>{i % 17}</b> &amp; видавець </p></article>'
        for i in range(CARDS)
    )
    + '</main><footer>Кінець</footer></body></html>'
)


def parse():
    return BeautifulSoup(HTML, "html.parser")


def extract(tree):
    rows = []
    for item in tree.find_all("article", class_="product"):
        link = item.find("a")
        rows.append((link.get("href"), link.get_text(strip=True),
                     item.find("span", class_="price").get_text(strip=True)))
    return rows


def cases():
    tree = parse()
    links = tree.find_all("a")
    assert len(links) == CARDS
    assert extract(tree) == [
        (f"/item/{i}?a=1&b=2", f"Книга {i}", f"{100+i} грн") for i in range(CARDS)
    ]
    assert tree.select("article.sale") == tree.find_all("article", class_="sale")
    assert len(tree.find_all("article", class_="sale")) == CARDS // 4
    assert tree.find("footer").string == "Кінець" and tree.find("aside") is None
    assert tree.find(id="p99") is tree.select_one("#p99")
    assert tree.find_all("a", limit=10) == links[:10]
    # Operations per timed batch. Parsing creates cycles, so keep batches small.
    return {
        "parse_html": (parse, 3),
        "parse_lxml": (lambda: BeautifulSoup(HTML, "lxml"), 4),
        "find_first": (lambda: tree.find("title"), 3000),
        "find_last": (lambda: tree.find("footer"), 65),
        "find_miss": (lambda: tree.find("aside"), 65),
        "find_id": (lambda: tree.find(id="p99"), 25),
        "all_name": (lambda: tree.find_all("a"), 180),
        "all_limit": (lambda: tree.find_all("a", limit=10), 500),
        "all_class": (lambda: tree.find_all("article", class_="sale"), 40),
        "all_href": (lambda: tree.find_all("a", href=True), 40),
        "select": (lambda: tree.select("article.sale"), 25),
        "select_one": (lambda: tree.select_one("#p99"), 20),
        "get_href_100": (lambda: [a.get("href") for a in links], 1600),
        "get_text": (lambda: tree.get_text(" ", strip=True), 80),
        "extract": (lambda: extract(tree), 12),
        "parse_extract": (lambda: extract(parse()), 3),
    }


def digest(value):
    def tag(item):
        if not isinstance(item, Tag):
            raise TypeError(type(item))
        return [type(item).__name__, item.decode()]

    data = json.dumps(value, default=tag, ensure_ascii=False).encode()
    return sha256(data).hexdigest()
