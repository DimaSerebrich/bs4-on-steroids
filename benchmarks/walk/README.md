# Full tree traversal with find_all()

Collecting 100 links from a parsed catalogue took **43.91% less time on standard CPython** and **43.83% less on Python on Steroids** than in the previous fork. The new traversal won all 32 comparisons for this query on each build. The [main charts](../../README.md) compare the complete fork with the official release on standard CPython.

## What changed

The [catalogue](../workload.py) has 1,109 descendants, including 606 tags. Previously `Tag.find_all` handed a `Tag.descendants` generator to `PageElement._find_all`. The profiler recorded 1,110 entries into the generator for `find_all("a")`, counting resumes and exhaustion. The [new loop](../../bs4/element.py#L3468) follows the same `next_element` links directly, with zero generator entries. It still visits every node once. No index needs to be built or updated.

The loop records the first node beyond the selected subtree. It saves the successor before evaluating each match, so a callback can remove the current tag. Matching tags go straight into the returned `ResultSet` in document order. The strainer remains available as `result.source`.

Calls with a limit, direct-child searches, custom iterators, qualified names and string queries retain their usual paths. A simple tag name can still narrow the candidates for a regular expression or callback on an attribute. The two control queries below showed no clear change.

## Traversal alone

Compare [the previous fork](https://github.com/DimaSerebrich/bs4-on-steroids/commit/9f81a334687b2146fa95fbfe384c97ae1de8f77b) with [the new traversal](https://github.com/DimaSerebrich/bs4-on-steroids/commit/f160303697f52e79662ba9c25f715b453c5a3cfa). Each time column shows the median in microseconds before → after. Negative changes mean less time. The percentages are medians of paired changes. Brackets show distribution-free intervals for each median change with at least 95% nominal coverage, using binomial order statistics.

| Workload | Standard µs | Change | Python on Steroids µs | Change |
| --- | ---: | ---: | ---: | ---: |
| `find_all(True)` | 45.20 → 33.14 | −26.68% [−27.54, −25.65] | 45.21 → 33.11 | −27.96% [−28.60, −25.88] |
| `find_all("a")` | 51.56 → 28.95 | −43.91% [−45.17, −43.01] | 51.20 → 29.14 | −43.83% [−44.71, −42.48] |
| `find_all("aside")`, no match | 46.94 → 29.25 | −37.72% [−38.96, −35.98] | 45.86 → 28.54 | −37.46% [−38.73, −36.97] |
| `find_all("article", class_="sale")` | 96.72 → 51.39 | −47.07% [−47.52, −46.04] | 95.47 → 50.86 | −46.59% [−47.18, −46.06] |
| `find_all("a", href=True)` | 93.39 → 42.34 | −54.47% [−55.08, −53.97] | 92.27 → 41.91 | −54.48% [−54.94, −53.91] |
| `main.find_all("footer")` | 45.67 → 28.35 | −37.61% [−38.73, −36.51] | 45.22 → 27.87 | −38.35% [−39.26, −37.21] |
| 1,000 siblings, all match | 46.98 → 34.68 | −26.35% [−26.95, −24.89] | 47.04 → 34.28 | −27.32% [−28.64, −26.52] |
| 1,200 levels, one match | 60.21 → 53.92 | −11.47% [−11.91, −9.12] | 59.47 → 52.40 | −11.43% [−12.32, −10.65] |
| `find_all("a", limit=10)` | 10.08 → 10.21 | +1.10% [−0.96, +2.84] | 10.10 → 10.13 | −0.02% [−2.00, +1.02] |
| `main.find_all("article", recursive=False)` | 6.18 → 6.19 | −0.26% [−1.62, +2.26] | 6.14 → 6.09 | −0.16% [−1.53, +0.62] |

[Raw samples](samples.json) · [Queries and fixtures](../walk_workload.py)

The subtree search starts at `main`. The footer comes immediately after it and must be excluded. The wide document has 1,000 adjacent `i` tags. The deep document contains a single `i` inside 1,200 nested `div` tags. All trees were parsed with `html.parser` before timing. These are in-memory search times, with no parsing or network traffic.

## Complete fork compared with Beautiful Soup 4.15.0

This second run uses the [official release](https://github.com/DimaSerebrich/bs4-on-steroids/tree/4.15.0) as the baseline for the same queries. Its [samples](release.json) were collected independently of the three [README charts](../stock/README.md), so the exact timings can differ.

| Workload | Standard µs | Change | Python on Steroids µs | Change |
| --- | ---: | ---: | ---: | ---: |
| `find_all(True)` | 48.33 → 32.58 | −33.03% [−34.31, −31.30] | 48.17 → 32.70 | −31.94% [−33.57, −30.91] |
| `find_all("a")` | 53.74 → 28.64 | −46.56% [−47.33, −45.98] | 53.92 → 28.69 | −46.64% [−47.57, −46.04] |
| `find_all("aside")`, no match | 49.33 → 28.81 | −41.78% [−42.72, −40.86] | 48.52 → 28.52 | −41.64% [−42.47, −40.51] |
| `find_all("article", class_="sale")` | 250.25 → 50.26 | −80.07% [−80.25, −79.76] | 251.12 → 49.96 | −80.13% [−80.17, −79.88] |
| `find_all("a", href=True)` | 221.37 → 41.51 | −81.30% [−81.45, −81.11] | 219.75 → 41.30 | −81.15% [−81.33, −80.98] |
| `main.find_all("footer")` | 48.39 → 27.59 | −42.87% [−43.60, −42.18] | 47.42 → 27.35 | −42.40% [−42.87, −41.90] |
| 1,000 siblings, all match | 40.43 → 33.96 | −15.62% [−17.24, −14.79] | 40.83 → 34.29 | −16.22% [−16.92, −15.19] |
| 1,200 levels, one match | 64.00 → 52.32 | −18.26% [−19.77, −17.34] | 63.96 → 51.80 | −18.93% [−20.01, −17.48] |
| `find_all("a", limit=10)` | 19.78 → 10.02 | −49.31% [−49.62, −48.99] | 19.66 → 10.01 | −49.34% [−49.71, −48.84] |
| `main.find_all("article", recursive=False)` | 5.44 → 6.06 | +11.19% [+9.63, +11.64] | 5.46 → 6.07 | +11.55% [+10.33, +12.20] |

The direct-child query is the one case here where the fork trails the release. It took 0.62 µs longer on standard CPython and 0.61 µs longer on Python on Steroids. The previous fork already used the same path for this query. The first experiment found no clear difference between the two fork revisions for direct children.

## Profiles and checks

For `find_all("a")`, Python memory allocation requests fell from 53 to 45 on both builds. Peak traced bytes fell from 3,384 to 2,656 on standard CPython and from 3,376 to 2,648 on Python on Steroids. Each query still constructed one `SoupStrainer` and one `ResultSet`. With `limit=10` both implementations entered the generator 110 times and made 45 allocation requests. The probes use separate profiling, allocator and `tracemalloc` passes outside the timing runs. Memory figures are medians of five observations.

| CPython 3.15.3 build | Call stacks before | Call stacks after | Allocation samples |
| --- | --- | --- | --- |
| [Standard](https://github.com/DimaSerebrich/python-on-steroids/commit/3c3c05ec04b647b404a16fc93ec6ab8bd2e1e2d3) | [Before](classic-before.txt) | [After](classic-after.txt) | [JSON](classic-probe.json) |
| [Python on Steroids M06](https://github.com/DimaSerebrich/python-on-steroids/commit/777ca6524f34fc777c2b362b611124d39671e64a) | [Before](modified-before.txt) | [After](modified-after.txt) | [JSON](modified-probe.json) |

Each interpreter passed 929 tests with seven upstream html5lib skips. The [new tests](../../bs4/tests/test_traversal.py) exercise subtree boundaries, edits during a search, deep and wide trees, subclasses and XML. On each build, 96,768 `find_all()` observations, 16,128 `find()` observations and 2,216 other search observations matched the official release and the previous fork. The tree check also matched the release on 976 inputs.

## Reproduce

The [runner](../compare.py) used an Apple M4 running macOS arm64 and two GIL-enabled CPython 3.15.3 builds with the same configuration. Each experiment ran 32 blocks of four fresh processes. A and B ran the baseline and candidate on standard CPython. C and D ran them on Python on Steroids. The baseline is called `upstream` in both JSON files. Process order rotated through `ABDC`, `BCAD`, `CDBA` and `DACB`. All four processes in a block used the same seed and shuffled query order. The runner checked result hashes outside the timed batches and disabled cyclic garbage collection during timing.

From a full checkout, set `CLASSIC` and `MODIFIED` to the executables from the [build instructions](https://github.com/DimaSerebrich/python-on-steroids/tree/codex/cpython-3.15.3/benchmarks/applications/bs4#reproduce). Optionally set `COUNTER` to the absolute path of `benchmarks/memory/m02/count.c` in that checkout. Run the following in Bash with uv installed.

```bash
set -eu
lab=$(mktemp -d)
mkdir "$lab/release" "$lab/before" "$lab/after"
git archive 4.15.0 bs4 | tar -xf - -C "$lab/release"
git archive 9f81a334687b2146fa95fbfe384c97ae1de8f77b bs4 | tar -xf - -C "$lab/before"
git archive f160303697f52e79662ba9c25f715b453c5a3cfa bs4 | tar -xf - -C "$lab/after"
uv pip install --python-version 3.15 --only-binary :all: --target "$lab/deps" -r benchmarks/requirements.txt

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
        "$py" -I -S benchmarks/stacks.py --walk "$lab/$lib" "$lab/deps" "$lab/$variant-$lib.txt"
    done
    if [ -n "${COUNTER:-}" ]; then
        "$py" -I -S benchmarks/trees/probe.py --walk "$COUNTER" "$lab/deps" \
            "$lab/before" "$lab/after" "$lab/$variant-probe.json"
    fi
done

for baseline in before release; do
    "$CLASSIC" -I -S benchmarks/compare.py --suite walk --seed 315 --rounds 32 \
        --classic "$CLASSIC" --modified "$MODIFIED" --deps "$lab/deps" \
        --upstream "$lab/$baseline" --candidate "$lab/after" --output "$lab/$baseline.json"
    "$CLASSIC" -I -S benchmarks/compare.py report "$lab/$baseline.json"
done
```
