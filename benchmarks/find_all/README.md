# Measuring find_all() on CPython 3.15.3

The [new search implementation](https://github.com/DimaSerebrich/bs4-on-steroids/commit/8afbfe372e430100f1feb21757e47c2c4df47ab3) fills a `ResultSet` directly. It checks simple attribute values without building temporary lists for scalar values. This report separates the latest improvement from the combined effect of the fork.

| Experiment | Before (A and C) | After (B and D) |
| --- | --- | --- |
| `find_all` | [Previous fork](https://github.com/DimaSerebrich/bs4-on-steroids/commit/f7cd1b1188541ecf36cec457d67dcfcf8479bbfe), including the parser and `find()` changes | [Current fork](https://github.com/DimaSerebrich/bs4-on-steroids/commit/8afbfe372e430100f1feb21757e47c2c4df47ab3) |
| `combined` | [Beautiful Soup 4.15.0](https://git.launchpad.net/beautifulsoup/tag/?h=4.15.0) | Same current fork |

A and B run on stock CPython. C and D use Python on Steroids. The raw JSON uses `upstream` for the before column in both experiments. Each time column gives median microseconds before → after. **Negative changes mean less time.** Percentages are medians of 32 within-block changes. They may differ from ratios of the displayed medians. Brackets give distribution-free intervals for the median change with at least 95% nominal coverage per comparison, using binomial order statistics. The charts display savings as positive percentages.

## What find_all() saves

[The queries](../find_all_workload.py) run on a single `html.parser` tree from a [100-card catalogue](../workload.py) of 21,160 UTF-8 bytes. Each card has an anchor, a title, a price and a nested author field. Every fourth card is on sale. The URL pattern `^/item/\d+\?` was compiled before timing. `href=False` returns no links. Extraction includes one `find_all()` call, 200 `find()` calls, attribute access and text extraction.

| Workload | Stock µs | Change | Modified µs | Change |
| --- | ---: | ---: | ---: | ---: |
| `find_all("article", class_="sale")` | 252.90 → 95.48 | −62.41% [−62.62, −61.89] | 251.47 → 94.94 | −62.12% [−62.31, −61.77] |
| `find_all("article", class_="product sale")` | 261.17 → 98.56 | −62.13% [−62.49, −61.79] | 259.85 → 98.06 | −62.18% [−62.49, −61.95] |
| `find_all(id="p99")` | 414.12 → 125.04 | −69.88% [−70.02, −69.45] | 417.45 → 125.96 | −70.01% [−70.38, −69.66] |
| `find_all("a", href=True)` | 222.84 → 91.90 | −58.70% [−58.86, −58.19] | 220.32 → 91.82 | −58.39% [−58.70, −58.00] |
| `find_all("a", href=False)` | 223.05 → 84.99 | −61.98% [−62.31, −61.49] | 220.08 → 84.71 | −61.61% [−61.84, −61.39] |
| `find_all("article", class_="sale", limit=5)` | 45.42 → 19.21 | −57.68% [−58.06, −57.32] | 45.06 → 19.15 | −57.52% [−57.88, −57.10] |
| `find_all("a", class_="title", href=True)` | 256.99 → 144.98 | −43.45% [−44.13, −42.89] | 255.08 → 146.76 | −42.82% [−43.06, −42.21] |
| `find_all("a", href=pattern)` | 235.47 → 135.14 | −42.69% [−43.23, −42.34] | 234.57 → 136.81 | −41.71% [−42.39, −41.45] |
| `find_all("a")` | 54.26 → 50.99 | −6.43% [−7.63, −5.00] | 53.88 → 51.54 | −5.42% [−6.47, −3.60] |
| `find_all("a", limit=10)` | 19.97 → 10.03 | −49.68% [−49.98, −48.95] | 19.57 → 10.04 | −48.42% [−49.65, −48.20] |
| `find_all(True)` | 48.72 → 44.43 | −7.64% [−9.65, −6.43] | 47.98 → 45.22 | −5.85% [−7.66, −4.43] |
| Extract 100 products | 471.69 → 338.86 | −27.86% [−28.38, −27.47] | 468.06 → 337.55 | −27.77% [−28.02, −27.48] |

![Time saved by the new multiple-result search](find_all.svg)

[Blocks 1–16](find_all-samples.json) · [Blocks 17–32](find_all-repeat.json)

## Full fork compared with Beautiful Soup 4.15.0

The first two rows measure parsing alone. Extraction alone starts from a previously parsed `html.parser` tree. The other rows build a fresh tree, then extract all records. The 100-product input is Unicode. The [Books to Scrape](https://books.toscrape.com/) example uses the original response bytes, so parsing includes decoding.

| Workload | Stock µs | Change | Modified µs | Change |
| --- | ---: | ---: | ---: | ---: |
| 100 products · html.parser | 4,488.41 → 4,104.08 | −8.33% [−8.97, −7.28] | 4,453.35 → 4,072.88 | −8.57% [−9.33, −7.70] |
| 100 products · lxml | 3,250.59 → 2,706.49 | −16.98% [−17.45, −16.34] | 3,244.72 → 2,698.15 | −17.09% [−18.07, −16.43] |
| 100 products · extract | 1,036.48 → 337.93 | −67.52% [−67.85, −67.26] | 1,037.60 → 337.26 | −67.51% [−67.66, −67.27] |
| 100 products · html.parser + extract | 5,533.45 → 4,464.40 | −19.14% [−19.61, −18.85] | 5,535.50 → 4,432.29 | −19.89% [−20.41, −19.16] |
| 100 products · lxml + extract | 4,340.55 → 3,055.22 | −29.20% [−29.60, −28.67] | 4,322.12 → 3,055.18 | −29.46% [−30.04, −28.39] |
| 20 books · extract | 580.70 → 237.01 | −59.23% [−59.44, −58.83] | 551.49 → 211.27 | −61.74% [−62.06, −61.54] |
| 20 books · html.parser + extract | 6,223.93 → 5,431.85 | −12.38% [−13.69, −11.72] | 6,185.64 → 5,380.77 | −12.58% [−12.89, −12.16] |
| 20 books · lxml + extract | 5,025.99 → 4,056.79 | −19.18% [−19.65, −18.84] | 4,987.27 → 4,002.56 | −19.36% [−20.65, −18.33] |

![Time saved when reading two catalogues](combined.svg)

The [example function](../../examples/books.py) reads 20 full titles, prices and absolute links. Both parsers produced the same rows. The page was downloaded once and read before the timers started. The local copy was 51,294 bytes with SHA-256 `9fdd63da34161ebd13408d7a85105f83ec3c9f351c5d77cd0aa578790e121c1e`. The runner records this hash because the site can change. Network and disk latency are excluded.

[Blocks 1–16](combined-samples.json) · [Blocks 17–32](combined-repeat.json)

## Call paths and allocations

For `find_all("article", class_="sale")`, the previous path was `Tag.find_all → PageElement._find_all → ElementFilter.find_all → ElementFilter.filter → SoupStrainer.match`. The general matcher ran 1,109 times, including 606 tag checks and 100 attribute checks. The 25 results were copied from a temporary list.

The [new path](../../bs4/element.py#L1337) is `Tag.find_all → PageElement._find_all → _find_tag → Tag.get`. It advances one iterator through the same document, checking the class on the 100 article tags. It appends each matching tag to the final `ResultSet` and retains the `SoupStrainer` as `source`. The two-attribute query still calls `matches_tag`, now 100 times instead of 606. [Attribute matching](../../bs4/filter.py#L619) checks individual tokens in rule order and only then tries the joined value. Even an empty token list can match the empty string.

| Workload | Allocation requests on both builds | Stock peak bytes | Modified peak bytes |
| --- | ---: | ---: | ---: |
| Class token | 793 → 214 | 4,592 → 4,032 | 4,592 → 4,032 |
| ID | 3,696 → 56 | 4,008 → 3,480 | 4,008 → 3,480 |
| Link with href | 673 → 69 | 5,216 → 4,312 | 5,208 → 4,304 |
| Two attributes | 981 → 276 | 5,608 → 4,872 | 5,600 → 4,864 |
| Link URL pattern | 973 → 569 | 6,166 → 5,598 | 6,142 → 5,566 |
| All tags | 66 → 65 | 12,736 → 7,936 | 12,728 → 7,928 |
| Extract 100 products | 2,086 → 1,583 | 27,140 → 27,204 | 27,132 → 27,196 |

Counts are medians of five probes of Python's MEM and OBJ allocation requests, including reallocations. Traced peak and live bytes come from separate `tracemalloc` passes. These measurements exclude the prebuilt tree and do not measure total process memory.

The all-tag query has a lower peak but retains 528 more traced bytes on each build when its result is still live. A list grown incrementally can keep spare capacity. Peak traced memory for extracting 100 products increased by 64 bytes on each build. The number of allocations and peak memory can move independently.

| Build | Previous call tree | Current call tree | Allocation samples |
| --- | --- | --- | --- |
| Stock | [Before](classic-before.txt) | [After](classic-after.txt) | [JSON](classic-probe.json) |
| Modified | [Before](modified-before.txt) | [After](modified-after.txt) | [JSON](modified-probe.json) |

## Validation

On each interpreter, **921 tests passed** with seven upstream html5lib fuzz skips and one encoding deprecation warning. [Nine new tests](../../bs4/tests/test_find_all.py) cover the result type, reusable filters, node identity, custom filters, callback order and exceptions, namespaces, limits and traversal. Upstream treats `limit=0` as unlimited for an ordinary name-only search. Attribute-filtered searches stop after the first match at that limit. The fork preserves both behaviors.

[The search checks](../check.py) matched 96,768 `find_all` observations, 16,128 `find` observations and 2,216 other search observations per interpreter against 4.15.0. The new matrix uses four parsers, three starting nodes, 14 name filters, both recursion settings, 48 filter combinations and six limits. It compares document positions, result types and source types. [Tree checks](../trees/check.py) matched 976 more inputs per interpreter.

## Method

Both release builds used the GIL, Clang 21 and `-O3` on an Apple M4 running macOS arm64. [Stock CPython 3.15.3](https://github.com/DimaSerebrich/python-on-steroids/commit/3c3c05ec04b647b404a16fc93ec6ab8bd2e1e2d3) and [Python on Steroids M06](https://github.com/DimaSerebrich/python-on-steroids/commit/777ca6524f34fc777c2b362b611124d39671e64a) used identical configuration flags and [dependencies](../requirements.txt).

The [runner](../compare.py) runs four fresh processes sequentially per block, rotating through ABDC, BCAD, CDBA and DACB. All four receive the same hash seed and shuffled case order within a block. Each experiment used two runs of 16 blocks. Results matched across all 128 processes per experiment. Imports, warm-up, cyclic garbage collection, profiling and output hashing were outside the timed batches.

## Reproduce

In a full clone, set `CLASSIC` and `MODIFIED` to the executables from the [build instructions](https://github.com/DimaSerebrich/python-on-steroids/tree/codex/cpython-3.15.3/benchmarks/applications/bs4). Optionally set `COUNTER` to the absolute path of `benchmarks/memory/m02/count.c` in that checkout. Use Bash and uv from the BS4 repository root.

```bash
set -eu
lab=$(mktemp -d)
mkdir "$lab/release" "$lab/before" "$lab/after"
git archive 4.15.0 bs4 | tar -xf - -C "$lab/release"
git archive f7cd1b1188541ecf36cec457d67dcfcf8479bbfe bs4 | tar -xf - -C "$lab/before"
git archive 8afbfe372e430100f1feb21757e47c2c4df47ab3 bs4 | tar -xf - -C "$lab/after"
uv pip install --python-version 3.15 --only-binary :all: --target "$lab/deps" -r benchmarks/requirements.txt
curl -fsSL --max-time 30 https://books.toscrape.com/ -o "$lab/books.html"

for variant in classic modified; do
    py="$CLASSIC"
    if [ "$variant" = modified ]; then py="$MODIFIED"; fi
    "$py" -I -S benchmarks/check.py --find-all "$lab/deps" "$lab/release" "$lab/before" "$lab/after"
    "$py" -I -S benchmarks/check.py --find "$lab/deps" "$lab/release" "$lab/before" "$lab/after"
    "$py" -I -S benchmarks/check.py "$lab/deps" "$lab/release" "$lab/before" "$lab/after"
    "$py" -I -S benchmarks/trees/check.py "$lab/deps" "$lab/release" "$lab/after"
    PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH="$lab/deps:$lab/after" \
        "$py" -P -s -m pytest -q -rs "$lab/after/bs4/tests"
    for lib in before after; do
        "$py" -I -S benchmarks/stacks.py --find-all "$lab/$lib" "$lab/deps" "$lab/$variant-$lib.txt"
    done
    if [ -n "${COUNTER:-}" ]; then
        "$py" -I -S benchmarks/trees/probe.py --find-all "$COUNTER" "$lab/deps" \
            "$lab/before" "$lab/after" "$lab/$variant-probe.json"
    fi
done

for seed in 315 1500; do
    "$CLASSIC" -I -S benchmarks/compare.py --suite find_all --seed "$seed" --rounds 16 \
        --classic "$CLASSIC" --modified "$MODIFIED" --deps "$lab/deps" \
        --upstream "$lab/before" --candidate "$lab/after" --output "$lab/find_all-$seed.json"
    "$CLASSIC" -I -S benchmarks/compare.py --suite combined --seed "$seed" --rounds 16 \
        --classic "$CLASSIC" --modified "$MODIFIED" --deps "$lab/deps" --books "$lab/books.html" \
        --upstream "$lab/release" --candidate "$lab/after" --output "$lab/combined-$seed.json"
done
for suite in find_all combined; do
    "$CLASSIC" -I -S benchmarks/compare.py report "$lab/$suite-315.json" "$lab/$suite-1500.json"
done
```

To run offline with the synthetic data, omit the `curl` command and the `--books "$lab/books.html"` option. To rebuild both SVG charts from the published JSON files, run `python benchmarks/find_all/charts.py`.
