# First-match searches on CPython 3.15.3

[`Tag.find`](https://github.com/DimaSerebrich/bs4-on-steroids/blob/85a3f9e05127017dab08d6975225bda6596b1c84/bs4/element.py#L3125) returns the first match on the original iterator, without constructing a `SoupStrainer` or `ResultSet` for simple queries. Two experiments distinguish the effect of this change from the total gain since Beautiful Soup 4.15.0.

| Experiment | Before (A and C) | After (B and D) |
| --- | --- | --- |
| `find` | [Previous fork with the same parser](https://github.com/DimaSerebrich/bs4-on-steroids/commit/9d07d65381ab7ad5524d89bb436ee49e51930d22) | [Direct first match](https://github.com/DimaSerebrich/bs4-on-steroids/commit/85a3f9e05127017dab08d6975225bda6596b1c84) |
| `combined` | [Upstream 4.15.0](https://git.launchpad.net/beautifulsoup/tag/?h=4.15.0) | Same revision with both [tree construction](../trees/README.md) and `find()` improvements |

A and B use stock CPython. C and D use Python on Steroids. The raw files call the comparison baseline `upstream` in both experiments. Each table shows median microseconds before → after. **Negative changes mean less time.** Each change is the median of 32 within-block percentages and may differ from the ratio of the displayed medians. Brackets give distribution-free intervals for the median change using binomial order statistics with at least 95% nominal coverage per comparison. The charts show the same changes as positive time savings.

## Isolating find()

The [100-card catalogue](../workload.py) contains 21,160 UTF-8 bytes. The [queries](../find_workload.py) use the same parsed `html.parser` tree, except for the final row. `card` is the first product. The regular expression is compiled before timing.

| Workload | Stock µs | Change | Modified µs | Change |
| --- | ---: | ---: | ---: | ---: |
| `find("title")` | 3.30 → 0.97 | −70.64% [−71.21, −70.15] | 3.29 → 0.97 | −70.50% [−71.59, −70.37] |
| `find("footer")` | 146.87 → 63.88 | −56.34% [−56.65, −55.90] | 147.52 → 63.68 | −56.81% [−57.59, −56.23] |
| `find("aside")` miss | 147.77 → 64.09 | −56.58% [−56.75, −55.81] | 147.54 → 63.56 | −56.85% [−57.53, −55.98] |
| `find(id="p99")` | 407.23 → 120.15 | −70.70% [−70.87, −70.35] | 410.30 → 119.09 | −70.95% [−71.23, −70.72] |
| `card.find("span", class_="price")` | 4.21 → 0.94 | −77.59% [−77.73, −77.39] | 4.21 → 0.94 | −77.65% [−77.82, −77.51] |
| `card.find("h2", recursive=False)` | 2.38 → 0.37 | −84.56% [−84.66, −84.32] | 2.36 → 0.36 | −84.57% [−84.68, −84.34] |
| `find(string="Кінець")` | 185.94 → 51.04 | −72.61% [−72.94, −72.33] | 185.56 → 50.03 | −73.14% [−73.35, −72.90] |
| `find(re.compile("^footer$"))` | 229.56 → 228.55 | −0.55% [−1.31, +0.06] | 230.92 → 229.68 | −0.57% [−2.00, +0.31] |
| Extract 100 products | 1,037.81 → 465.50 | −54.97% [−55.53, −54.57] | 1,034.66 → 463.67 | −55.28% [−55.56, −54.63] |
| Parse + extract 100 products | 5,195.90 → 4,621.54 | −10.93% [−11.36, −10.09] | 5,202.10 → 4,580.75 | −11.11% [−12.38, −10.53] |

![Elapsed time saved for each simple query](find.svg)

The regular expression still uses the general matcher. Both timing intervals for that control include zero. Reading the full catalogue from a parsed tree includes one `find_all`, 200 `find` calls, attribute access and text extraction. With a fresh tree on every iteration, the incremental improvement from `find` alone was 10.93% on stock and 11.11% on modified Python.

[Blocks 1–16](find-samples.json) · [Blocks 17–32](find-repeat.json)

## Both improvements against the release

HTML denotes the built-in `html.parser` backend. The lxml rows use its HTML builder. Extraction alone uses a prebuilt `html.parser` tree. The synthetic catalogue is passed as Unicode. The [Books to Scrape](https://books.toscrape.com/) page is passed as bytes to the [same extraction function as the example](../../examples/books.py). The function reads all 20 full titles, prices and absolute links.

| Workload | Stock µs | Change | Modified µs | Change |
| --- | ---: | ---: | ---: | ---: |
| 100 products · parse HTML | 4,474.12 → 4,107.63 | −8.47% [−8.92, −7.96] | 4,426.10 → 4,091.56 | −7.94% [−8.89, −6.94] |
| 100 products · parse lxml | 3,254.62 → 2,720.48 | −16.32% [−16.94, −15.98] | 3,267.50 → 2,703.42 | −17.32% [−18.09, −16.20] |
| 100 products · extract | 1,042.46 → 467.65 | −54.93% [−55.36, −54.66] | 1,036.25 → 464.06 | −54.74% [−55.36, −54.23] |
| 100 products · HTML + extract | 5,559.36 → 4,597.10 | −16.85% [−17.48, −16.60] | 5,519.55 → 4,601.24 | −16.25% [−16.84, −15.65] |
| 100 products · lxml + extract | 4,323.89 → 3,199.14 | −26.07% [−26.51, −25.42] | 4,324.78 → 3,178.30 | −26.36% [−26.85, −25.45] |
| 20 books · extract | 579.48 → 343.42 | −40.41% [−40.95, −40.09] | 550.29 → 316.43 | −42.30% [−42.81, −41.95] |
| 20 books · HTML + extract | 6,201.38 → 5,540.15 | −10.24% [−10.95, −9.89] | 6,162.20 → 5,504.64 | −10.44% [−11.21, −9.87] |
| 20 books · lxml + extract | 5,011.30 → 4,143.58 | −17.59% [−17.97, −16.76] | 4,952.62 → 4,100.62 | −17.56% [−18.01, −17.17] |

![Elapsed time saved when reading 100 products and 20 books](combined.svg)

HTTP and file I/O were outside the timers. The first page measured 51,294 bytes with SHA-256 `9fdd63da34161ebd13408d7a85105f83ec3c9f351c5d77cd0aa578790e121c1e`. A later download can differ. The runner records the input digest and checks the two parsers return the same 20 rows. The page is not redistributed.

[Blocks 1–16](combined-samples.json) · [Blocks 17–32](combined-repeat.json)

## Where the time went

Previously a name lookup followed `Tag.find → PageElement._find_all → SoupStrainer.__init__ → ElementFilter.find_all → ElementFilter.filter → SoupStrainer.match`, then built a `ResultSet` and returned its first entry.

The new [name and attribute scan](https://github.com/DimaSerebrich/bs4-on-steroids/blob/85a3f9e05127017dab08d6975225bda6596b1c84/bs4/element.py#L3415) follows `Tag.find → _find_tag → Tag.descendants` or `Tag.children`. A nonempty literal `string=` without other constraints scans text nodes directly. A single literal or boolean attribute rule supports token lists, space-joined values and keyword `class_`. XML names with a prefix, multiple rules, callbacks, regular expressions, custom search methods and deprecated arguments take the original path.

| Work per operation | SoupStrainer calls | ResultSet calls | Python allocation requests | Peak traced bytes on stock |
| --- | ---: | ---: | ---: | ---: |
| `find("title")` | 1 → 0 | 1 → 0 | 43 → 4 | 2,496 → 456 |
| `find(id="p99")` | 1 → 0 | 1 → 0 | 3,655 → 12 | 3,840 → 840 |
| `find("span", class_="price")` | 1 → 0 | 1 → 0 | 63 → 13 | 3,936 → 840 |
| Regex control | 1 → 1 | 1 → 1 | 751 → 751 | 3,598 → 3,822 |
| Extract 100 products | 201 → 1 | 201 → 1 | 7,485 → 2,086 | 41,900 → 27,268 |

Both builds had identical constructor and request counts. The final pair of objects in extraction belongs to `find_all`. The regex control's peak increased by 224 traced bytes on both builds. Request counts are medians of five probes of Python's MEM and OBJ allocators, including reallocations. Peak bytes come from separate `tracemalloc` passes. Neither metric measures whole-process memory. Profiling and allocation probes ran outside the timing blocks.

| Build | Before | After | Allocation samples |
| --- | --- | --- | --- |
| Stock | [Call tree](classic-before.txt) | [Call tree](classic-after.txt) | [JSON](classic-probe.json) |
| Modified | [Call tree](modified-before.txt) | [Call tree](modified-after.txt) | [JSON](modified-probe.json) |

## Validation and machine

Each build passed **912 tests**, including [seven new regression tests](../../bs4/tests/test_find.py). Seven upstream html5lib fuzz cases were skipped. One warning concerned deprecated non-ASCII encoding names. Against 4.15.0, [16,128 first-match observations and 2,216 broader search observations](../check.py) agreed per interpreter. The matrix compares positions within each document so that two identical tags remain distinguishable. The [tree check](../trees/check.py) matched another 976 inputs across html.parser, lxml, html5lib and XML.

Apple M4, macOS arm64, Clang 21, `-O3`, GIL-enabled release builds of [CPython 3.15.3](https://github.com/DimaSerebrich/python-on-steroids/commit/3c3c05ec04b647b404a16fc93ec6ab8bd2e1e2d3) and [Python on Steroids M06](https://github.com/DimaSerebrich/python-on-steroids/commit/777ca6524f34fc777c2b362b611124d39671e64a) shared the same build settings and [dependencies](../requirements.txt). Each experiment used two sets of 16 blocks. Four fresh processes ran sequentially in each block, rotating through ABDC, BCAD, CDBA and DACB. They shared the same hash seed and shuffled case order within each block. The [runner](../compare.py) verified all result digests across each experiment's 128 processes. Imports, warm-up, output checks and cyclic collection were outside timed batches.

## Reproduce

In a full clone, set `CLASSIC` and `MODIFIED` to the executables from the [build instructions](https://github.com/DimaSerebrich/python-on-steroids/tree/codex/cpython-3.15.3/benchmarks/applications/bs4). Optionally set `COUNTER` to the absolute path of `benchmarks/memory/m02/count.c` in that checkout. Use Bash and uv from the BS4 repository root.

```bash
set -eu
lab=$(mktemp -d)
mkdir "$lab/release" "$lab/before" "$lab/after"
git archive 4.15.0 bs4 | tar -xf - -C "$lab/release"
git archive 9d07d65381ab7ad5524d89bb436ee49e51930d22 bs4 | tar -xf - -C "$lab/before"
git archive 85a3f9e05127017dab08d6975225bda6596b1c84 bs4 | tar -xf - -C "$lab/after"
uv pip install --python-version 3.15 --only-binary :all: --target "$lab/deps" -r benchmarks/requirements.txt
curl -fsSL --max-time 30 https://books.toscrape.com/ -o "$lab/books.html"

for variant in classic modified; do
    py="$CLASSIC"
    if [ "$variant" = modified ]; then py="$MODIFIED"; fi
    "$py" -I -S benchmarks/check.py --find "$lab/deps" "$lab/release" "$lab/before" "$lab/after"
    "$py" -I -S benchmarks/check.py "$lab/deps" "$lab/release" "$lab/before" "$lab/after"
    "$py" -I -S benchmarks/trees/check.py "$lab/deps" "$lab/release" "$lab/after"
    PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH="$lab/deps:$lab/after" \
        "$py" -P -s -m pytest -q -rs "$lab/after/bs4/tests"
    for lib in before after; do
        "$py" -I -S benchmarks/stacks.py --find "$lab/$lib" "$lab/deps" "$lab/$variant-$lib.txt"
    done
    if [ -n "${COUNTER:-}" ]; then
        "$py" -I -S benchmarks/trees/probe.py --find "$COUNTER" "$lab/deps" \
            "$lab/before" "$lab/after" "$lab/$variant-probe.json"
    fi
done

for seed in 315 1500; do
    "$CLASSIC" -I -S benchmarks/compare.py --suite find --seed "$seed" --rounds 16 \
        --classic "$CLASSIC" --modified "$MODIFIED" --deps "$lab/deps" \
        --upstream "$lab/before" --candidate "$lab/after" --output "$lab/find-$seed.json"
    "$CLASSIC" -I -S benchmarks/compare.py --suite combined --seed "$seed" --rounds 16 \
        --classic "$CLASSIC" --modified "$MODIFIED" --deps "$lab/deps" --books "$lab/books.html" \
        --upstream "$lab/release" --candidate "$lab/after" --output "$lab/combined-$seed.json"
done
for suite in find combined; do
    "$CLASSIC" -I -S benchmarks/compare.py report "$lab/$suite-315.json" "$lab/$suite-1500.json"
done
```

To run offline with the synthetic data, omit the `curl` command and the `--books "$lab/books.html"` option. To rebuild both SVG charts from the published JSON files, run `python benchmarks/find/charts.py`.
