# BS4 on Steroids

A faster fork of [Beautiful Soup 4.15.0](https://www.crummy.com/software/BeautifulSoup/bs4/) for building HTML and XML trees, finding one element and collecting matches. Keep using `from bs4 import BeautifulSoup` with the parsers you already use.

[Install](#install) · [Scrape 20 books](#scrape-20-books) · [find_all()](#how-find_all-works) · [find()](#first-match-with-find) · [Reproduce the benchmarks](benchmarks/stock/README.md#reproduce)

## Beautiful Soup 4.15.0 vs BS4 on Steroids

**All charts use the same standard CPython 3.15.3 interpreter.** The two time columns compare the official Beautiful Soup release with this fork. Lower times are better. The green bars show the percentage of time saved by the fork.

![Library comparison on CPython 3.15.3. Extracting 100 products took 1.032 ms with Beautiful Soup and 0.292 ms with BS4 on Steroids.](benchmarks/stock/combined.svg)

On the [Books to Scrape](https://books.toscrape.com/) page used below, extracting 20 titles, prices and links from a parsed tree took **66.10% less time**. Including the cost of building the tree, the reduction was **12.49% with html.parser** and **20.68% with lxml**. Both the book page and the synthetic 100-product catalogue were in memory. Network latency is excluded.

## Install

Use a fresh virtual environment. This fork shares the upstream `beautifulsoup4` package name. The command installs the exact code used for the charts.

```sh
python -m pip install "beautifulsoup4 @ git+https://github.com/DimaSerebrich/bs4-on-steroids.git@f160303697f52e79662ba9c25f715b453c5a3cfa"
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

On the 100-product catalogue, `soup.find_all("a")` returns 100 links in document order. It took **54.81 µs with Beautiful Soup 4.15.0** and **28.54 µs with BS4 on Steroids**. Collecting all 606 tags with `soup.find_all(True)` took **32.59% less time**.

![find_all on CPython 3.15.3. The fork saved 47.43% for all links, 80.00% for sale items and 81.33% for links with an href.](benchmarks/stock/find_all.svg)

For a full scan, the fork follows `next_element` directly and stops at the end of the selected subtree. It visits each node once and appends matches to one `ResultSet`, preserving `result.source`. Searches with a limit can still stop early. The separate direct-child search, `main.find_all("article", recursive=False)`, took 6.06 µs in the fork versus 5.44 µs in the official release in the [traversal benchmark](benchmarks/walk/README.md#complete-fork-compared-with-beautiful-soup-4150).

For example, `soup.find_all("article", class_="sale")` checks the class on just the 100 article tags and returns 25 products. This took **250.38 µs** with the official release and **50.33 µs** with the fork. For multiple attributes, callbacks and regular expressions, a literal tag name narrows the candidates before the general matcher checks the attributes.

## First match with find()

For simple names, a single literal attribute or exact nonempty text, `find()` returns the first match directly. This avoids constructing a `SoupStrainer` and a `ResultSet` for a single answer.

![find on CPython 3.15.3. Looking up the last product by ID took 410.16 µs with Beautiful Soup and 118.93 µs with BS4 on Steroids.](benchmarks/stock/find.svg)

## Verification

The charts use 32 paired measurements per workload on an Apple M4. Both libraries processed identical inputs and returned matching results. We calculate the percentage saved for each pair before taking the median, so it can differ slightly from the ratio of the displayed times. [See the raw data and reproduce the charts](benchmarks/stock/README.md).

The measured fork passed **929 tests** with seven upstream skips. Across four parsers, 96,768 `find_all()` comparisons matched the original release. The [traversal report](benchmarks/walk/README.md) includes profiles, memory measurements and comparisons on both interpreter builds. Earlier reports cover [tree construction](benchmarks/trees/README.md), [first-match searches](benchmarks/find/README.md) and [attribute matching](benchmarks/find_all/README.md).

## Credits and support

Beautiful Soup is written by Leonard Richardson and contributors and distributed under the [MIT license](LICENSE). Report fork-specific issues [on GitHub](https://github.com/DimaSerebrich/bs4-on-steroids/issues).

[Beautiful Soup documentation](https://www.crummy.com/software/BeautifulSoup/bs4/doc/) · [Upstream project](https://code.launchpad.net/beautifulsoup/) · [Changelog](CHANGELOG) · [Discussion group](https://groups.google.com/group/beautifulsoup/) · [Support the original project](https://tidelift.com/subscription/pkg/pypi-beautifulsoup4)
