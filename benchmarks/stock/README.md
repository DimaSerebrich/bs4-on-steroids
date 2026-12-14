# Beautiful Soup 4.15.0 vs BS4 on Steroids

The three [README charts](../../README.md) compare the [official 4.15.0 release](https://github.com/DimaSerebrich/bs4-on-steroids/tree/4.15.0) with [BS4 on Steroids at f160303](https://github.com/DimaSerebrich/bs4-on-steroids/commit/f160303697f52e79662ba9c25f715b453c5a3cfa). Both libraries ran on the same unmodified CPython 3.15.3 executable.

| Workload | Figure | Measurements | Source |
| --- | --- | --- | --- |
| Parsing and extraction | [Chart](combined.svg) | [JSON](combined.json) | [Catalogues](../find_workload.py) |
| Multiple results | [Chart](find_all.svg) | [JSON](find_all.json) | [find_all() cases](../find_all_workload.py) |
| First match | [Chart](find.svg) | [JSON](find.json) | [find() cases](../find_workload.py) |

## Reading the numbers

The time columns give the median duration of one operation for each library. The bars run from 0% to 100% and show the median percentage saved across pairs. For each pair the calculation is `100 × (1 − fork time / release time)`. Ratios of the displayed medians can differ slightly. The command-line report uses signed changes, so a negative number means less time.

The JSON files include every case, including controls omitted from the figures. For example, `find()` with a compiled tag-name regex showed no clear change. Its paired median was −0.70%, with an interval from −2.10% to +0.20%. The `find_all()` regex case tests an attribute on a literal tag name. See the [traversal report](../walk/README.md) for comparisons against the previous fork and the official release on both interpreter builds.

## Inputs and method

- The [synthetic catalogue](../workload.py) contains 100 products. Queries run on an existing `html.parser` tree. Parse-and-extract cases start from the same Unicode markup on each iteration.
- The [book example](../../examples/books.py) uses saved response bytes from [Books to Scrape](https://books.toscrape.com/). Both parsers returned the same 20 titles, prices and links. The page measured 51,294 bytes with SHA-256 `9fdd63da34161ebd13408d7a85105f83ec3c9f351c5d77cd0aa578790e121c1e`. A new download can differ.
- Each suite ran 32 pairs on an Apple M4, macOS arm64, with [CPython 3.15.3](https://github.com/DimaSerebrich/python-on-steroids/commit/3c3c05ec04b647b404a16fc93ec6ab8bd2e1e2d3) and the same [dependencies](../requirements.txt). Each pair ran two fresh processes sequentially, alternating release-first and fork-first. Both used the same hash seed and shuffled workload order. The [runner](../compare.py) checked input and result hashes outside the timed batches. Timings exclude imports, warm-up, cyclic garbage collection, disk and network I/O.

## Reproduce

From a full checkout of this fork, set `CLASSIC` to a standard CPython 3.15.3 executable. Use Bash and uv. The following commands write new measurements to a temporary directory.

```bash
set -e
lab=$(mktemp -d)
mkdir "$lab/release" "$lab/fork"
git archive 4.15.0 bs4 | tar -xf - -C "$lab/release"
git archive f160303697f52e79662ba9c25f715b453c5a3cfa bs4 | tar -xf - -C "$lab/fork"
uv pip install --python-version 3.15 --only-binary :all: --target "$lab/deps" -r benchmarks/requirements.txt
curl -fsSL --max-time 30 https://books.toscrape.com/ -o "$lab/books.html"

for suite in combined find_all find; do
    books=()
    if [ "$suite" = combined ]; then books=(--books "$lab/books.html"); fi
    "$CLASSIC" -I -S benchmarks/compare.py --stock-only --classic "$CLASSIC" \
        --suite "$suite" --rounds 32 --seed 315 --deps "$lab/deps" \
        --upstream "$lab/release" --candidate "$lab/fork" \
        --output "$lab/$suite.json" "${books[@]}"
    "$CLASSIC" -I -S benchmarks/compare.py report "$lab/$suite.json"
done
```

To regenerate the published figures from the saved samples, run `python benchmarks/stock/charts.py`. The generator verifies the package fingerprints and interpreter version before rendering.
