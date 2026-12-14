# Beautiful Soup search prototype on CPython 3.15.3

See [Beautiful Soup 4.15.0 vs BS4 on Steroids on standard CPython](stock/README.md) for the current comparison. The [full traversal report](walk/README.md) measures the latest `find_all()` change on both Python builds. Earlier reports cover [attribute matching](find_all/README.md), [first-match searches](find/README.md) and [tree construction](trees/README.md). The results below document the original experimental branch.

Finding the last tag by name took **53.62% less time on stock Python and 54.26% less on Python on Steroids** with the [search prototype](https://github.com/DimaSerebrich/bs4-on-steroids/commit/651a91858d0bb574267e686a4c63b66e961b56a0). Extracting 100 products from a parsed tree took **10.71% and 12.73% less time**. Building the tree dominates the complete job. The smaller changes for parsing plus extraction varied across runs.

This experiment uses the [4.15.0](https://git.launchpad.net/beautifulsoup/tag/?h=4.15.0) release as its baseline. The default branch has since gained [tree construction improvements](trees/README.md). The `codex/bs4-search` branch contains the two changes and four regression tests. The [Beautiful Soup manual](https://www.crummy.com/software/BeautifulSoup/bs4/doc/#searching-the-tree) identifies `find` and `find_all` as the two most popular search methods. Other workloads cover common steps in a scraper. We have no usage telemetry.

## Measurements

[The catalogue](workload.py) contains 100 products, 25 on sale, in 21,160 UTF-8 bytes. Each product has a link with an escaped query string, a price, Cyrillic text and nested markup. Queries use the same warm `html.parser` tree. The two parse cases construct new trees from the same Unicode string. Extraction reads the link, title and price of every product.

All times are medians in **µs** over 32 blocks. A and C use upstream BS4. B and D use the prototype. The three percentage columns show the **median change within each block**. Negative means less time. Compare A→C to isolate Python, A→B or C→D to isolate BS4. Ratios of the displayed medians can differ from those percentages.

| Operation | Stock A | Stock B | Modified C | Modified D | Python A→C | BS4 A→B | BS4 C→D |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Parse with html.parser | 5,883.67 | 5,842.17 | 5,517.26 | 5,475.84 | +1.15% | −2.74% | −2.51% |
| Parse with lxml | 4,252.03 | 3,985.49 | 3,953.88 | 4,009.82 | +0.52% | −1.05% | −1.24% |
| `find("title")` early | 4.33 | 3.17 | 4.08 | 3.47 | −0.28% | −21.10% | −17.94% |
| `find("footer")` late | 191.65 | 84.63 | 180.71 | 88.05 | +3.22% | −53.62% | −54.26% |
| `find("aside")` miss | 193.09 | 86.47 | 182.83 | 85.01 | +0.56% | −53.46% | −54.91% |
| `find(id="p99")` | 514.29 | 354.62 | 514.08 | 363.71 | +1.80% | −31.94% | −33.98% |
| `find_all("a")` | 68.45 | 67.43 | 65.87 | 68.32 | +0.95% | −0.01% | −2.45% |
| `find_all("a", limit=10)` | 24.99 | 11.90 | 24.67 | 12.07 | +2.10% | −50.71% | −49.76% |
| `find_all("article", class_="sale")` | 316.03 | 263.61 | 312.79 | 273.54 | +4.27% | −12.26% | −15.84% |
| `find_all("a", href=True)` | 288.53 | 231.01 | 276.40 | 250.10 | −1.02% | −14.30% | −13.25% |
| `select("article.sale")` | 516.20 | 483.39 | 494.67 | 480.94 | +1.37% | +0.05% | −0.93% |
| `select_one("#p99")` | 716.28 | 671.03 | 684.63 | 687.57 | −0.44% | −2.54% | −4.55% |
| 100 × `get("href")` | 6.60 | 6.59 | 6.42 | 6.65 | +3.49% | −0.16% | −5.33% |
| `get_text(" ", strip=True)` | 136.09 | 125.81 | 125.15 | 127.59 | +1.30% | −0.75% | −0.49% |
| Extract 100 products | 1,372.61 | 1,169.56 | 1,270.03 | 1,205.92 | +3.12% | −10.71% | −12.73% |
| Parse with html.parser and extract | 7,182.67 | 6,620.05 | 6,901.28 | 6,837.49 | +3.64% | −1.58% | −3.72% |

**How repeatable was it?** The late hit, miss, ID lookup and ten-link query each won in all 32 blocks on both interpreters. For the late hit, the distribution-free intervals for the paired median were −55.56% to −52.27% and −58.03% to −53.29%. For extraction alone they were −14.52% to −8.34% and −16.76% to −7.27%. Every A→C interval included zero. This fixture gives no clear evidence that changing the interpreter alone improves BS4.

The first series ran more slowly and showed more variability than the repeat. For example, the stock A median for parsing was 7.02 ms and then 4.86 ms. Controls such as parsing alone and `get` on a prepared list bypass the changed search logic. Their fluctuations give a sense of measurement noise. The complete parse-and-extract intervals included zero in each individual series on both interpreters. Use the search gains for applications that spend time searching a tree.

[First 16 blocks](results/samples.json) · [Second 16 blocks](results/repeat.json) · [Comparison program](compare.py)

## Where the time goes

Each file lists the 15 largest self times per case, followed by the observed call tree for one warm operation. Indentation denotes a call, square brackets count entries including generator resumes. Self time excludes children. Inclusive time includes them. Profiling adds overhead, so use the uninstrumented measurements above for performance comparisons.

| Interpreter | BS4 4.15.0 | Search prototype |
| --- | --- | --- |
| Stock CPython | [All 16 profiles and stacks](results/classic-upstream.txt) | [All 16 profiles and stacks](results/classic-candidate.txt) |
| Python on Steroids | [All 16 profiles and stacks](results/modified-upstream.txt) | [All 16 profiles and stacks](results/modified-candidate.txt) |

### 1. A simple name with a positive limit

`find("footer")` calls [`_find_all`](https://github.com/DimaSerebrich/bs4-on-steroids/blob/4.15.0/bs4/element.py#L1338) with a limit of one. The upstream shortcut for a plain name is only used without a positive limit. [Before](results/classic-upstream.txt#L472) and [after](results/classic-candidate.txt#L461) show the same 1,108 visits to descendants, ending at the footer. The prototype compares the name directly and exits at the limit. It still builds a matcher for `ResultSet.source`. The general path handles qualified names, filter objects, attributes and string constraints.

```text
Tag.find / Tag.find_all
  PageElement._find_all
    SoupStrainer.__init__
    ElementFilter.find_all
      ElementFilter.filter
        next → Tag.descendants
        SoupStrainer.match                         1,108
          SoupStrainer.matches_tag                   606
            TagNameMatchRule.matches_tag               1
```

For [`find_all("a")`](results/classic-upstream.txt#L645) upstream already scans tags directly. Its timing barely changed. For [`find_all("a", limit=10)`](results/classic-upstream.txt#L690) the prototype removes 109 calls to `SoupStrainer.match`.

### 2. Attribute filters

[`find(id="p99")`](results/classic-upstream.txt#L580) reaches 600 tags before returning. [`SoupStrainer.matches_tag`](https://github.com/DimaSerebrich/bs4-on-steroids/blob/4.15.0/bs4/filter.py#L540) calls `Tag.get`, then [`_attribute_match`](https://github.com/DimaSerebrich/bs4-on-steroids/blob/4.15.0/bs4/filter.py#L618) calls a nested helper, `MatchRule.matches_string` and `_base_match`. Upstream wraps each missing or scalar attribute in a list and creates a helper function on every check. The [prototype](results/classic-candidate.txt#L550) checks scalar values directly, including `None`. For lists it tests each rule against the tokens, then tests the joined value when required.

[`find_all("article", class_="sale")`](results/classic-upstream.txt#L748) performs 100 attribute checks. The 75 misses try the joined class string as well. This behavior matters for exact class strings, empty lists and callbacks. The prototype preserves it.

### 3. Follow-up work identified by this profile

The default branch now includes [tree construction improvements](trees/README.md), [a direct first-match scan](find/README.md) and [faster attribute searches](find_all/README.md). The original observations follow.

1. **Tree construction.** [`BeautifulSoup.__init__ → _feed → HTMLParserTreeBuilder.feed → HTMLParser.feed → goahead → parse_starttag`](results/classic-upstream.txt#L22) leads to `BeautifulSoupHTMLParser.handle_starttag → BeautifulSoup.handle_starttag → Tag.__init__` 606 times. Both builders call [`_replace_cdata_list_attribute_values`](https://github.com/DimaSerebrich/bs4-on-steroids/blob/4.15.0/bs4/builder/__init__.py#L382) 606 times, with 300 key snapshots and 300 regex splits. Try avoiding the empty set default and key copy for standard attribute dictionaries. Check custom mappings, multi-value attributes and repeated html5lib setup. Text nodes also call `setup` during [construction](https://github.com/DimaSerebrich/bs4-on-steroids/blob/4.15.0/bs4/element.py#L1549) and again during [attachment](https://github.com/DimaSerebrich/bs4-on-steroids/blob/4.15.0/bs4/__init__.py#L875). Measure whether a single initialization for built-in strings helps while preserving tree links and subclass hooks.
2. **Short repeated searches.** [Extraction](results/classic-upstream.txt#L1164) constructs 201 strainers for one page. A dedicated first-result path for a simple name could skip building a `ResultSet` and matcher in `Tag.find`. Preserve custom filters, overrides, warnings and early exits. For an unlimited name search, test removing the repeated comparison when the local name and requested name are identical.
3. **Text and CSS.** [`get_text → _all_strings → descendants`](results/classic-upstream.txt#L1135) visits 1,109 nodes and strips 502 strings. Test moving the type policy outside the loop, including comments, CData, scripts and custom string types. [`Tag.select → CSS.select → SoupSieve.select → iselect → CSSMatch.select → match`](results/classic-upstream.txt#L881) spends most of its time in Soup Sieve. Profile that dependency separately before changing the BS4 adapter.

## Checks and method

Both interpreters ran the upstream tests with **898 passed, 7 skipped** and the prototype with **902 passed, 7 skipped**. The seven skips are upstream html5lib fuzz cases. One encoding deprecation warning appeared on both builds. The [differential check](check.py) matched 2,216 observations on each interpreter across html.parser, lxml HTML, html5lib and XML. It compares node identity by document position, return types, filter source types, limits, namespaces, relatives, regular expressions and callback order.

Runs used macOS arm64 on Apple M4, Clang 21, GIL-enabled release builds with matching configuration and `-O3`. [Stock 3.15.3](https://github.com/DimaSerebrich/python-on-steroids/commit/3c3c05ec04b647b404a16fc93ec6ab8bd2e1e2d3) and [modified 3.15.3](https://github.com/DimaSerebrich/python-on-steroids/commit/035e3e46f5fe2c3fbde2387cc60723c5cc1d8b60) were built in separate source trees. Soup Sieve 4.1.5 and lxml 6.2.1 came from the same dependency directory.

Each block used four fresh sequential processes. Orders rotated through ABDC, BCAD, CDBA and DACB. All four received the same hash seed and shuffled case order. Each process validated output hashes outside the timed section. The clock covered warm batches, excluding imports, network, input construction, profiling and cyclic collection. Cyclic GC was disabled during each batch and collected between cases. The reported intervals use binomial order statistics with at least 95% nominal coverage per comparison, without adjustment for multiple comparisons.

## Reproduce

Use a full clone of this repository on `codex/bs4-4.15.0`. Set `CLASSIC` and `MODIFIED` to the absolute paths of the two Python 3.15 executables. [Build instructions for both interpreters](https://github.com/DimaSerebrich/python-on-steroids/tree/01793492dcd480c99e50ef688693d7915ebde0b8/benchmarks/applications/bs4). The following commands use Bash, Git and uv.

```bash
set -eu
lab=$(mktemp -d)
mkdir "$lab/upstream" "$lab/candidate"
git archive 4.15.0 bs4 | tar -xf - -C "$lab/upstream"
git archive 651a91858d0bb574267e686a4c63b66e961b56a0 bs4 | tar -xf - -C "$lab/candidate"
uv pip install --python-version 3.15 --only-binary :all: --target "$lab/deps" -r benchmarks/requirements.txt

for variant in classic modified; do
    py="$CLASSIC"
    if [ "$variant" = modified ]; then py="$MODIFIED"; fi
    "$py" -I -S benchmarks/check.py "$lab/deps" "$lab/upstream" "$lab/candidate"
    for lib in upstream candidate; do
        PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH="$lab/deps:$lab/$lib" \
            "$py" -P -s -m pytest -q -rs "$lab/$lib/bs4/tests"
        "$py" -I -S benchmarks/stacks.py "$lab/$lib" "$lab/deps" "$lab/$variant-$lib.txt"
    done
done

for seed in 315 1500; do
    "$CLASSIC" -I -S benchmarks/compare.py --classic "$CLASSIC" --modified "$MODIFIED" \
        --upstream "$lab/upstream" --candidate "$lab/candidate" --deps "$lab/deps" \
        --seed "$seed" --rounds 16 --output "$lab/$seed.json"
done
"$CLASSIC" -I -S benchmarks/compare.py report "$lab/315.json" "$lab/1500.json"
```

To inspect the saved results without rebuilding, run `python3.15 benchmarks/compare.py report benchmarks/results/*.json`.
