# Building a Beautiful Soup tree

[The parser changes](https://github.com/DimaSerebrich/bs4-on-steroids/commit/8fbd165a8ce0c81bf6cd8a5a6547851b449d0155) reduce the cost of creating text nodes, normalizing attributes and closing tags. On the 100-product catalogue, construction took **8.15% less time on stock CPython and 7.50% less on Python on Steroids** with `html.parser`. With lxml HTML the reductions were **16.20% and 16.51%**. Both comparisons use the same upstream search methods. The [search prototype](../README.md) remains a separate experiment.

## Timings

[The cases](../tree_workload.py) use in-memory Unicode strings. The catalogue is [21,160 UTF-8 bytes](../workload.py). Every timed operation builds a fresh tree. Only the last row includes the searches for product links, names and prices.

Each time column shows upstream 4.15.0 → fork in microseconds. Changes are medians of the paired percentages, so they can differ from ratios of the time medians. Negative values mean less time. Brackets give distribution-free intervals for the median paired change using binomial order statistics with at least 95% nominal coverage per comparison.

| Document | Stock µs | Change % | Modified µs | Change % |
| --- | ---: | ---: | ---: | ---: |
| 100 cards, `html.parser` | 5,257.5 → 4,763.5 | −8.15% [−12.97, −3.70] | 5,351.8 → 4,838.6 | −7.50% [−13.82, −2.68] |
| 100 cards, lxml HTML | 3,799.3 → 3,061.7 | −16.20% [−21.92, −14.02] | 3,954.6 → 3,261.7 | −16.51% [−20.56, −13.24] |
| 1,080 strings, `html.parser` | 4,575.2 → 4,109.2 | −9.76% [−16.16, −4.94] | 4,788.6 → 4,222.5 | −8.63% [−14.59, −4.78] |
| 1,080 strings, lxml HTML | 3,532.6 → 3,002.5 | −14.41% [−18.05, −12.10] | 3,745.9 → 3,055.8 | −14.33% [−17.24, −11.06] |
| Attribute-heavy HTML, `html.parser` | 4,102.4 → 3,827.6 | −8.46% [−11.56, −2.17] | 4,332.0 → 3,943.3 | −6.62% [−10.13, −2.99] |
| Attribute-heavy HTML, lxml | 3,320.6 → 2,443.0 | −29.57% [−33.37, −23.42] | 3,389.5 → 2,378.5 | −24.59% [−30.91, −21.95] |
| Empty elements, `html.parser` | 2,479.4 → 2,281.0 | −3.86% [−7.98, +0.45] | 2,510.7 → 2,375.2 | −2.54% [−8.83, +1.32] |
| Small fragment, `html.parser` | 26.6 → 24.2 | −5.25% [−8.87, −3.06] | 28.0 → 25.5 | −9.12% [−11.43, −2.43] |
| Namespaced XML, lxml | 2,527.8 → 2,319.5 | −10.22% [−15.19, −3.53] | 2,668.3 → 2,377.4 | −8.98% [−13.77, −2.39] |
| Parse and extract 100 cards, `html.parser` | 6,422.8 → 6,050.9 | −4.29% [−7.67, +1.45] | 6,512.7 → 6,052.7 | −5.14% [−12.20, +0.20] |

The intervals for empty elements and parsing plus extraction include zero on both interpreters. The complete job needs a more precise measurement to establish the size of its improvement. The largest reduction was on the lxml workload with 440 attribute-heavy elements. The result depends on the document and parser.

[First 16 blocks](samples.json) · [Second 16 blocks](repeat.json) · [Benchmark runner](../compare.py)

## What changed

- [Text nodes](../../bs4/__init__.py#L834). The parser creates ordinary `NavigableString` objects directly and lets `object_was_parsed` set their links once. Detached strings, special string containers, subclasses and instance-level insertion hooks keep normal construction. The standard parser clears its data buffer for reuse. On the catalogue this removed 502 of 1,613 calls to `PageElement.setup` with both parsers.
- [Tag handling](../../bs4/__init__.py#L973). Closing a tag walks the existing stack without a range iterator. Two hot type casts now use string annotations to avoid rebuilding generic type expressions.
- [Multi-valued attributes](../../bs4/builder/__init__.py#L383). The standard dictionaries can replace existing values while iterating. Custom mappings and list constructors still receive a key snapshot. Whitespace splitting uses `str.split`, and there is no eager empty set on lookup.
- [lxml attributes](../../bs4/builder/_lxml.py#L323). The standard builders reuse their mutable dictionary when keys require no namespace conversion. Qualified names, custom dictionaries and builder subclasses keep the conversion step. On the catalogue, writes through `XMLAttributeDict.__setitem__` fell from 1,300 to 800.

## Allocations per catalogue parse

| Python | Builder | MEM + OBJ requests | Peak traced bytes |
| --- | --- | ---: | ---: |
| Stock | html.parser | 44,914 → 43,611 (−2.90%) | 576,896 → 576,744 |
| Modified | html.parser | 42,699 → 41,396 (−3.05%) | 569,568 → 569,416 |
| Stock | lxml | 15,189 → 12,070 (−20.53%) | 533,473 → 528,624 |
| Modified | lxml | 15,186 → 12,067 (−20.54%) | 526,161 → 521,320 |

The [probe](probe.py) runs the tracing profiler, [CPython allocator counter](https://github.com/DimaSerebrich/python-on-steroids/blob/777ca6524f34fc777c2b362b611124d39671e64a/benchmarks/memory/m02/count.c) and `tracemalloc` separately. Each request and byte count is the median of five observations after warmup. Requests count malloc, calloc and realloc calls in the Python MEM and OBJ domains. The peak includes the live tree and excludes input creation. Native libxml2 allocations can be outside these measurements. Neither metric measures process RSS.

[Stock measurements](classic-probe.json) · [Modified measurements](modified-probe.json)

## Verification

On each interpreter the upstream suite passed 898 tests and the fork passed 905, including [seven new cases](../../bs4/tests/test_tree_build.py). Seven html5lib fuzz cases were skipped and one encoding deprecation warning appeared in each run. [The differential check](check.py) matched 976 inputs per interpreter for html.parser, lxml HTML, html5lib and XML. It checks types, ordered attributes, namespaces, parent and sibling links, document order, extracted text and serialization before and after edits.

The machine was an Apple M4 running macOS arm64. Both GIL-enabled CPython 3.15.3 release builds used Clang 21, `-O3` and the same configure flags. Stock was `3c3c05e` and modified was [M06](https://github.com/DimaSerebrich/python-on-steroids/commit/777ca6524f34fc777c2b362b611124d39671e64a). Each of 32 blocks ran four fresh processes with balanced order, a shared hash seed and the same shuffled case order. Outputs matched across all 128 processes. Warm timings exclude imports, output validation and cyclic GC. GC ran between workloads.

## Reproduce

From this repository at the revision containing this report, use Bash and uv. Set `CLASSIC` and `MODIFIED` to the two executables from the [build instructions](https://github.com/DimaSerebrich/python-on-steroids/tree/codex/cpython-3.15.3/benchmarks/applications/bs4). For allocation counts set `COUNTER` to the absolute path of `benchmarks/memory/m02/count.c` in the Python checkout.

```bash
set -eu
lab=$(mktemp -d)
mkdir "$lab/base" "$lab/candidate"
git archive 4.15.0 bs4 | tar -xf - -C "$lab/base"
git archive 8fbd165a8ce0c81bf6cd8a5a6547851b449d0155 bs4 | tar -xf - -C "$lab/candidate"
uv pip install --python-version 3.15 --only-binary :all: --target "$lab/deps" -r benchmarks/requirements.txt

for variant in classic modified; do
    py="$CLASSIC"
    if [ "$variant" = modified ]; then py="$MODIFIED"; fi
    "$py" -I -S benchmarks/trees/check.py "$lab/deps" "$lab/base" "$lab/candidate"
    for lib in base candidate; do
        PYTHONPATH="$lab/deps:$lab/$lib" PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 \
            "$py" -P -s -m pytest -q -rs "$lab/$lib/bs4/tests"
    done
    if [ -n "${COUNTER:-}" ]; then
        "$py" -I -S benchmarks/trees/probe.py "$COUNTER" "$lab/deps" \
            "$lab/base" "$lab/candidate" "$lab/$variant-probe.json"
    fi
done

for seed in 315 1500; do
    "$CLASSIC" -I -S benchmarks/compare.py --suite tree \
        --classic "$CLASSIC" --modified "$MODIFIED" --deps "$lab/deps" \
        --upstream "$lab/base" --candidate "$lab/candidate" \
        --seed "$seed" --rounds 16 --output "$lab/$seed.json"
done
"$CLASSIC" -I -S benchmarks/compare.py report "$lab/315.json" "$lab/1500.json"
```

To inspect the existing results, run `python3.15 benchmarks/compare.py report benchmarks/trees/{samples,repeat}.json` in Bash.
