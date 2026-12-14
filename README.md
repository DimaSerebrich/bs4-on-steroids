# BS4 on Steroids

A performance fork of [Beautiful Soup 4.15.0](https://www.crummy.com/software/BeautifulSoup/bs4/). It builds HTML and XML trees faster and returns the first match directly for common `find()` calls. Your code keeps using `from bs4 import BeautifulSoup`.

On a saved [Books to Scrape](https://books.toscrape.com/) page, reading 20 titles, prices and links from an existing tree took **40.41% less time on stock CPython 3.15.3** and **42.30% less on [Python on Steroids](https://github.com/DimaSerebrich/python-on-steroids)**. Including `html.parser` tree construction, the savings were **10.24% and 10.44%**.

[Install](#install) · [Try the example](#scrape-a-book-catalogue) · [Benchmarks](#performance) · [Measurements and raw data](benchmarks/find/README.md)

## Install

In a fresh virtual environment, install the measured revision directly from GitHub. The fork shares the `beautifulsoup4` package name with the upstream release.

```sh
python -m pip install "beautifulsoup4 @ git+https://github.com/DimaSerebrich/bs4-on-steroids.git@85a3f9e05127017dab08d6975225bda6596b1c84"
```

The example uses Python's built-in HTML parser. To use the optional lxml parser, run `python -m pip install lxml` and pass `"lxml"` to `BeautifulSoup`.

## Scrape a book catalogue

[Books to Scrape](https://books.toscrape.com/) is a practice site with demo prices. This script requests one page. It reads each book's full title from the link's `title` attribute because the visible heading can be truncated.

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

These are the first two rows from the measured page.

```text
A Light in the Attic | £51.77 | https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html
Tipping the Velvet | £53.74 | https://books.toscrape.com/catalogue/tipping-the-velvet_999/index.html
```

The [standalone script](examples/books.py) also exposes a `books(soup)` function. The benchmark calls that same function on a local copy of the page.

## Performance

### Parsing and extraction

Each bar shows the median percentage of elapsed time saved against upstream Beautiful Soup 4.15.0 **on the same interpreter**. Larger values mean less time. Stock is CPython 3.15.3. Modified is [Python on Steroids M06](https://github.com/DimaSerebrich/python-on-steroids/commit/777ca6524f34fc777c2b362b611124d39671e64a).

![Time saved on a synthetic 100-product catalogue and the Books to Scrape page. Parsing and extraction with lxml saved about 26% and 18% respectively.](benchmarks/find/combined.svg)

The scraper calls `find()` 200 times for the 100-product catalogue and 60 times for the example page. Building the tree takes most of the time on both pages, so a faster search has its biggest impact when the tree is reused. Network time is excluded.

### First-match searches

With the same tree builder on both sides, `find(id="p99")` dropped from **407 to 120 µs** on stock Python and **410 to 119 µs** on modified Python. For a direct child, the stock time went from **2.38 to 0.37 µs**.

![Time saved on seven simple find queries, from 56% for a late match to 85% for a direct child.](benchmarks/find/find.svg)

- **`find()`** scans the requested subtree or direct children and returns the first matching node. For simple names, one literal attribute or exact nonempty text, it skips `SoupStrainer` and `ResultSet`. Extracting 100 products now constructs one of each, down from 201. The remaining pair belongs to `find_all()`.
- **`BeautifulSoup()`** initializes ordinary text nodes once, reuses the text buffer and avoids temporary collections when normalizing common attributes. [Tree construction measurements](benchmarks/trees/README.md)
- **Complex filters** such as regular expressions, callbacks, qualified names and combined rules use the existing matcher. The regex control showed no clear timing change. `find_all()` and CSS selectors keep their existing implementations.

These measurements used an Apple M4, 32 paired blocks per comparison and two CPython 3.15.3 builds. Actual results depend on the page, parser and queries. [See absolute timings, intervals, allocation counts and call stacks](benchmarks/find/README.md). The [earlier search prototype](benchmarks/README.md) is a separate experiment.

## Verify the results

Both interpreters passed **912 tests** with seven upstream html5lib skips. Checks against the original release matched 16,128 `find()` results, 2,216 other search observations and 976 tree inputs per interpreter.

From a full clone, print the two reports or [run the experiments again](benchmarks/find/README.md#reproduce).

```sh
python benchmarks/compare.py report benchmarks/find/find-samples.json benchmarks/find/find-repeat.json
python benchmarks/compare.py report benchmarks/find/combined-samples.json benchmarks/find/combined-repeat.json
```

## Credits and support

Beautiful Soup is written by Leonard Richardson and contributors and distributed under the [MIT license](LICENSE). Please report fork-specific issues [here](https://github.com/DimaSerebrich/bs4-on-steroids/issues).

[Beautiful Soup documentation](https://www.crummy.com/software/BeautifulSoup/bs4/doc/) · [Upstream project](https://code.launchpad.net/beautifulsoup/) · [Changelog](CHANGELOG) · [Discussion group](https://groups.google.com/group/beautifulsoup/) · [Support the original project](https://tidelift.com/subscription/pkg/pypi-beautifulsoup4)
