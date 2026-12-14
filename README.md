# BS4 on Steroids

A faster fork of [Beautiful Soup 4.15.0](https://www.crummy.com/software/BeautifulSoup/bs4/) for building HTML and XML trees, finding one element and collecting matches. Keep using `from bs4 import BeautifulSoup` with the parsers you already use.

[Install](#install) · [Scrape 20 books](#scrape-20-books) · [How find_all works](#how-find_all-works) · [Reproduce the benchmarks](benchmarks/find_all/README.md#reproduce)

## What changed for a scraper?

On a saved page from [Books to Scrape](https://books.toscrape.com/), extracting 20 titles, prices and links from an existing tree took **59.23% less time on stock CPython 3.15.3** and **61.74% less on [Python on Steroids](https://github.com/DimaSerebrich/python-on-steroids)**. Including the cost of building the tree with `html.parser`, the reductions were **12.38% and 12.58%**.

![Elapsed time saved when parsing and reading the synthetic catalogue and a Books to Scrape page, compared with Beautiful Soup 4.15.0.](benchmarks/find_all/combined.svg)

Each bar compares the fork with the official release **on the same interpreter**. A longer bar means more time saved. The 100-product page is a fixed synthetic catalogue. The book page is the one used in the example below. Both inputs were in memory, so the figures exclude network latency.

## Install

Use a fresh virtual environment. This fork shares the upstream `beautifulsoup4` package name. The command installs the exact code used for the charts.

```sh
python -m pip install "beautifulsoup4 @ git+https://github.com/DimaSerebrich/bs4-on-steroids.git@8afbfe372e430100f1feb21757e47c2c4df47ab3"
```

## Scrape 20 books

[Books to Scrape](https://books.toscrape.com/) is a practice catalogue. The example downloads one page, finds each product by CSS class and reads its price. Some visible headings are shortened, so it gets the full title from the link's `title` attribute.

```python
from urllib.parse import urljoin
from urllib.request import urlopen

from bs4 import BeautifulSoup

url = "https://books.toscrape.com/"
with urlopen(url, timeout=15) as response:
    soup = BeautifulSoup(response.read(), "html.parser")

for card in soup.find_all("article", class_="product_pod"):
    link = card.find("h3").find("a")
    price = card.find("p", class_="price_color").get_text(strip=True)
    print(f"{link['title']} | {price} | {urljoin(url, link['href'])}")
```

The first two rows on the measured page looked like this.

```text
A Light in the Attic | £51.77 | https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html
Tipping the Velvet | £53.74 | https://books.toscrape.com/catalogue/tipping-the-velvet_999/index.html
```

[Run the standalone example](examples/books.py) or import its `books(soup)` function to process a tree you already have. For the optional lxml backend, install `lxml` and change `"html.parser"` to `"lxml"`.

## How find_all works

On the 100-product page, `soup.find_all("article", class_="sale")` finds 25 products. The previous fork called the general matcher for 1,109 nodes. The new scan checks the name first, reads the attribute on 100 matching tags and writes the 25 hits directly into one `ResultSet`. It keeps the query in `result.source` and stops as soon as a positive limit is reached.

![Time saved by find_all on eight queries, including a class token, an ID, a regular expression and a limit.](benchmarks/find_all/find_all.svg)

This chart isolates the latest change against the [previous fork](https://github.com/DimaSerebrich/bs4-on-steroids/commit/f7cd1b1188541ecf36cec457d67dcfcf8479bbfe), which already includes the parser and `find()` improvements. On stock Python, the sale query dropped from **252.90 to 95.48 µs**. Collecting all links with an `href` took **91.90 µs**, down from **222.84 µs**.

For multiple attributes, callbacks and regular expressions, a literal tag name narrows the candidates before the general matcher checks the attributes. Custom filters retain control of their own searches. [See call stacks, allocation counts and compatibility checks](benchmarks/find_all/README.md).

## Earlier improvements

| Operation | Change | Report |
| --- | --- | --- |
| `BeautifulSoup(markup, parser)` | Initialize ordinary text nodes once and reduce temporary collections during attribute handling. | [Tree construction](benchmarks/trees/README.md) |
| `tag.find(...)` | Return the first simple match directly, skipping the filter and result collection. | [First-match timings and profiles](benchmarks/find/README.md) |

<details>
<summary>View the earlier measurements for find()</summary>

![Time saved by the direct first-match scan compared with the same tree builder before that change.](benchmarks/find/find.svg)

</details>

## Verification

We used an Apple M4 and 32 paired blocks per experiment with stock CPython 3.15.3 and [Python on Steroids M06](https://github.com/DimaSerebrich/python-on-steroids/commit/777ca6524f34fc777c2b362b611124d39671e64a). The charts show median percentage reductions. Results depend on the page, parser and query.

Each interpreter passed **921 tests** with seven upstream skips. Across four parsers, **96,768 `find_all()` comparisons** matched the original release per interpreter. [Inspect the raw measurements and reproduce the tests](benchmarks/find_all/README.md).

## Credits and support

Beautiful Soup is written by Leonard Richardson and contributors and distributed under the [MIT license](LICENSE). Report fork-specific issues [on GitHub](https://github.com/DimaSerebrich/bs4-on-steroids/issues).

[Beautiful Soup documentation](https://www.crummy.com/software/BeautifulSoup/bs4/doc/) · [Upstream project](https://code.launchpad.net/beautifulsoup/) · [Changelog](CHANGELOG) · [Discussion group](https://groups.google.com/group/beautifulsoup/) · [Support the original project](https://tidelift.com/subscription/pkg/pypi-beautifulsoup4)
