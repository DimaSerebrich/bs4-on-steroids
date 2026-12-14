"""Compare two BS4 revisions on stock CPython 3.15 or on both builds."""

import argparse
import gc
import hashlib
import json
import math
import os
from pathlib import Path
import random
from statistics import median
import subprocess
import sys
import sysconfig
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
# Each variant occupies each position once. Each ordered pair is adjacent once.
ORDERS = ("ABDC", "BCAD", "CDBA", "DACB")
PAIRS = {"python": "AC", "classic_bs4": "AB", "modified_bs4": "CD"}


def fingerprint(folder):
    h = hashlib.sha256()
    for path in sorted(folder.rglob("*.py")):
        if "tests" not in path.relative_to(folder).parts:
            h.update(path.relative_to(folder).as_posix().encode() + b"\0")
            h.update(path.read_bytes())
    return h.hexdigest()


def worker(source, deps, seed, suite, books=None):
    sys.path[:0] = [str(HERE), source, deps]
    import bs4
    import lxml.etree
    import soupsieve
    from workload import HTML, digest
    if sys.version_info[:2] != (3, 15) or Path(bs4.__file__).parent != Path(source) / "bs4":
        raise RuntimeError("Wrong interpreter or BS4 import")
    page = Path(books).read_bytes() if books else None
    if suite == "combined":
        sys.path.insert(0, str(HERE.parent / "examples"))
        from find_workload import combined_cases
        jobs = combined_cases(page)
    else:
        if suite == "tree":
            from tree_workload import cases
        elif suite == "find":
            from find_workload import cases
        elif suite == "walk":
            from walk_workload import cases
        elif suite == "find_all":
            from find_all_workload import cases
        else:
            from workload import cases
        jobs = cases()
    common = {
        "bs4": bs4.__version__,
        "soupsieve": soupsieve.__version__,
        "lxml": lxml.etree.LXML_VERSION,
        "html_bytes": len(HTML.encode()),
        "html_sha256": hashlib.sha256(HTML.encode()).hexdigest(),
        "loops": {k: n for k, (fn, n) in jobs.items()},
        "sha256": {k: digest(fn()) for k, (fn, n) in jobs.items()},
    }
    if page is not None:
        common.update(books_bytes=len(page), books_sha256=hashlib.sha256(page).hexdigest())
    order = list(jobs)
    random.Random(seed).shuffle(order)
    timings = {}
    for key in order:
        fn, n = jobs[key]
        for _ in range(max(3, n // 10)):
            fn()
        gc.collect()
        gc.disable()
        try:
            start = perf_counter_ns()
            for _ in range(n):
                fn()
            timings[key] = (perf_counter_ns() - start) / n
        finally:
            gc.enable()
    config = {key: sysconfig.get_config_var(key) for key in
              ("CONFIG_ARGS", "CC", "CFLAGS", "Py_DEBUG", "Py_GIL_DISABLED")}
    print(json.dumps(dict(common=common, config=config, version=sys.version,
                          ns=timings)))


def summarize(data):
    rows = data["samples_ns"]
    # Largest zero-based trim with at most 2.5% probability in either tail.
    n = len(rows)
    k = 0
    tail = 0
    while 40 * (tail + math.comb(n, k)) <= 2**n:
        tail += math.comb(n, k)
        k += 1
    summary = {}
    for case in data["common"]["loops"]:
        times = {v: median(r[v][case] for r in rows) / 1000 for v in data["variants"]}
        changes = {}
        for label, (a, b) in PAIRS.items():
            if b not in times:
                continue
            values = sorted(100 * (r[b][case] / r[a][case] - 1) for r in rows)
            changes[label] = {"median": median(values), "low": values[k],
                              "high": values[-1-k], "wins": sum(v < 0 for v in values)}
        summary[case] = dict(median_us=times, delta_pct=changes)
    return summary


def pooled(paths):
    data = [json.loads(path.read_text()) for path in paths]
    for run in data[1:]:
        for key in ("bs4_sha256", "interpreters", "common", "variants", "config"):
            if run[key] != data[0][key]:
                raise ValueError(f"Cannot pool runs with different {key}")
        data[0]["samples_ns"].extend(run["samples_ns"])
        data[0]["orders"].extend(run["orders"])
    return summarize(data[0])


def report(paths):
    rows = pooled(paths)
    if len(next(iter(rows.values()))["median_us"]) == 2:
        print("Case              Release µs   Fork µs  Change %")
    else:
        print("Case                  A µs      B µs      C µs      D µs    A→C %     A→B %     C→D %")
    for key, row in rows.items():
        times = " ".join(f"{t:9.2f}" for t in row["median_us"].values())
        deltas = " ".join(f"{d['median']:+9.2f}" for d in row["delta_pct"].values())
        print(f"{key:17}{times}{deltas}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("classic", "deps", "upstream", "candidate", "output"):
        p.add_argument("--" + name, required=True, type=Path)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--modified", type=Path, help="also compare on this second CPython build")
    mode.add_argument("--stock-only", action="store_true", help="alternate the two libraries on --classic")
    p.add_argument("--suite", choices=("search", "tree", "find", "find_all", "walk", "combined"),
                   default="search")
    p.add_argument("--books", type=Path, help="local Books to Scrape HTML for --suite combined")
    p.add_argument("--rounds", type=int, default=16)
    p.add_argument("--seed", type=int, default=315)
    args = p.parse_args()
    if args.books and args.suite != "combined":
        p.error("--books requires --suite combined")
    if args.rounds < 8 or args.rounds % 4:
        p.error("Use a multiple of four rounds, at least eight")
    if args.modified and args.classic.samefile(args.modified):
        p.error("Choose distinct builds")
    orders = ("AB", "BA") if args.stock_only else ORDERS
    variants = {"A": "classic/upstream", "B": "classic/candidate"}
    if args.modified:
        variants.update(C="modified/upstream", D="modified/candidate")
    data = {
        "variants": variants,
        "bs4_sha256": {k: fingerprint(getattr(args, k) / "bs4")
                       for k in ("upstream", "candidate")},
        "interpreters": {}, "orders": [], "samples_ns": [],
    }
    for label in ("classic", "modified"):
        if getattr(args, label) is None:
            continue
        binary = getattr(args, label).resolve()
        rev = binary.parent.parent / "rev"
        data["interpreters"][label] = {
            "revision": rev.read_text().strip() if rev.exists() else None,
            "sha256": hashlib.sha256(binary.read_bytes()).hexdigest(),
        }
    for i in range(args.rounds):
        seed = args.seed + i
        order = orders[i % len(orders)]
        data["orders"].append(dict(seed=seed, order=order))
        row = {}
        for variant in order:
            py, lib = data["variants"][variant].split("/")
            cmd = [getattr(args, py).resolve(), "-P", "-S", Path(__file__).resolve(),
                   "worker", getattr(args, lib).resolve(), args.deps.resolve(), str(seed),
                   args.suite]
            if args.books:
                cmd.append(args.books.resolve())
            env = dict(os.environ, PYTHONHASHSEED=str(seed))
            for key in ("PYTHONPATH", "PYTHONHOME", "PYTHONOPTIMIZE"):
                env.pop(key, None)
            run = json.loads(subprocess.check_output(cmd, env=env))
            for field in ("common", "config"):
                if data.setdefault(field, run[field]) != run[field]:
                    raise RuntimeError(f"{field} changed in round {i}, variant {variant}")
            if data["interpreters"][py].setdefault("version", run["version"]) != run["version"]:
                raise RuntimeError(f"Interpreter changed in round {i}")
            row[variant] = run["ns"]
        data["samples_ns"].append(row)
        print(f"Round {i+1}/{args.rounds} {order} matched", flush=True)
    data["summary"] = summarize(data)
    args.output.write_text(json.dumps(data, indent=2) + "\n")


if __name__ == "__main__":
    if sys.argv[1:2] == ["worker"]:
        worker(sys.argv[2], sys.argv[3], int(sys.argv[4]), *sys.argv[5:])
    elif sys.argv[1:2] == ["report"] and len(sys.argv) > 2:
        report([Path(p) for p in sys.argv[2:]])
    else:
        main()
