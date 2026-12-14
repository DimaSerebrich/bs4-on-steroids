# BS4 on Steroids

This fork measures Beautiful Soup 4.15.0 on stock CPython 3.15.3 and [Python on Steroids](https://github.com/DimaSerebrich/python-on-steroids). The default branch, `codex/bs4-4.15.0`, keeps the upstream package and tests unchanged. It adds the benchmark, call trees and results. The [experimental branch](https://github.com/DimaSerebrich/bs4-on-steroids/tree/codex/bs4-search) changes limited name searches and attribute matching.

On a catalogue of 100 products, the prototype cut the time to find the last tag by **53.62% on stock Python and 54.26% on modified Python**. Reading the products from a parsed tree took **10.71% and 12.73% less time**. Parsing still accounts for most of the total work.

[Results for 16 workloads](benchmarks/README.md) · [Call stacks](benchmarks/README.md#where-the-time-goes) · [Reproduce the measurements](benchmarks/README.md#reproduce) · [Prototype diff and regression tests](https://github.com/DimaSerebrich/bs4-on-steroids/commit/651a91858d0bb574267e686a4c63b66e961b56a0)

To try the prototype in a fresh virtual environment, install the measured commit. Both branches use the upstream distribution name `beautifulsoup4` and import name `bs4`.

```sh
python -m pip install "beautifulsoup4 @ git+https://github.com/DimaSerebrich/bs4-on-steroids.git@651a91858d0bb574267e686a4c63b66e961b56a0"
```

## About Beautiful Soup

Beautiful Soup is a library that makes it easy to scrape information
from web pages. It sits atop an HTML or XML parser, providing Pythonic
idioms for iterating, searching, and modifying the parse tree.

# Quick start

```
>>> from bs4 import BeautifulSoup
>>> soup = BeautifulSoup("<p>Some<b>bad<i>HTML")
>>> print(soup.prettify())
<html>
 <body>
  <p>
   Some
   <b>
    bad
    <i>
     HTML
    </i>
   </b>
  </p>
 </body>
</html>
>>> soup.find(string="bad")
'bad'
>>> soup.i
<i>HTML</i>
#
>>> soup = BeautifulSoup("<tag1>Some<tag2/>bad<tag3>XML", "xml")
#
>>> print(soup.prettify())
<?xml version="1.0" encoding="utf-8"?>
<tag1>
 Some
 <tag2/>
 bad
 <tag3>
  XML
 </tag3>
</tag1>
```

To go beyond the basics, [comprehensive documentation is available](https://www.crummy.com/software/BeautifulSoup/bs4/doc/).

# Links

* [Homepage](https://www.crummy.com/software/BeautifulSoup/bs4/)
* [Documentation](https://www.crummy.com/software/BeautifulSoup/bs4/doc/)
* [Discussion group](https://groups.google.com/group/beautifulsoup/)
* [Development](https://code.launchpad.net/beautifulsoup/)
* [Bug tracker](https://bugs.launchpad.net/beautifulsoup/)
* [Complete changelog](https://git.launchpad.net/beautifulsoup/tree/CHANGELOG)

# Note on Python 2 sunsetting

Beautiful Soup's support for Python 2 was discontinued on December 31,
2020: one year after the sunset date for Python 2 itself. From this
point onward, new Beautiful Soup development will exclusively target
Python 3. The final release of Beautiful Soup 4 to support Python 2
was 4.9.3.

# Supporting the project

If you use Beautiful Soup as part of your professional work, please consider a
[Tidelift subscription](https://tidelift.com/subscription/pkg/pypi-beautifulsoup4?utm_source=pypi-beautifulsoup4&utm_medium=referral&utm_campaign=readme).
This will support many of the free software projects your organization
depends on, not just Beautiful Soup.

If you use Beautiful Soup for personal projects, the best way to say
thank you is to read
[Tool Safety](https://www.crummy.com/software/BeautifulSoup/zine/), a zine I
wrote about what Beautiful Soup has taught me about software
development.

# Building the documentation

The bs4/doc/ directory contains full documentation in Sphinx
format. Run `make html` in that directory to create HTML
documentation.

# Running the unit tests

Beautiful Soup supports unit test discovery using Pytest:

```
$ pytest
```

