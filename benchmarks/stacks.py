"""Collect a call tree and self/inclusive profiles outside timed runs."""

from collections import Counter
import gc
from pathlib import Path
from profiling.tracing import Profile
import re
import sys


def label(code):
    if isinstance(code, str):
        return re.sub(r" at 0x[0-9a-fA-F]+", "", code)
    filename = code.co_filename
    for module in ("Lib", "soupsieve", "lxml", "benchmarks", "bs4"):
        marker = "/" + module + "/"
        if marker in filename:
            filename = module + "/" + filename.rsplit(marker, 1)[1]
            break
    else:
        filename = Path(filename).name
    return f"{filename}:{code.co_firstlineno} {code.co_qualname}"


def paths(fn):
    counts = Counter()
    stack = []

    def hook(frame, event, arg):
        if event == "call":
            name = label(frame.f_code)
        elif event == "c_call":
            if arg is sys.setprofile:
                return
            name = f"{arg.__module__ or ''}.{arg.__qualname__}".lstrip(".")
        elif event in ("return", "c_return", "c_exception"):
            stack.pop()
            return
        else:
            return
        stack.append(name)
        counts[tuple(stack)] += 1

    sys.setprofile(hook)
    try:
        fn()
    finally:
        sys.setprofile(None)
    assert not stack
    return [f"{'  ' * (len(path)-1)}{path[-1]} [{counts[path]}]" for path in sorted(counts)]


def collect(jobs, output):
    report = []
    for key, (fn, loops) in jobs.items():
        for _ in range(3):
            fn()
        gc.collect()
        gc.disable()
        try:
            tree = paths(fn)
            runs = max(3, loops // 4)
            profiler = Profile()
            profiler.enable()
            for _ in range(runs):
                fn()
            profiler.disable()
            entries = profiler.getstats()
        finally:
            gc.enable()
        total = sum(x.inlinetime for x in entries)
        report.extend([f"=== {key} ===", f"Top self times over {runs} runs",
                       "   self%    incl%  calls/run  function"])
        for row in sorted(entries, key=lambda x: -x.inlinetime)[:15]:
            report.append(f"{row.inlinetime / total:8.2%} {row.totaltime / total:8.2%}"
                          f" {row.callcount / runs:10.1f}  {label(row.code)}")
        report.extend(["", "One warm call [entries including generator resumes]", *tree, ""])
    output.write_text("\n".join(report), encoding="utf-8")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--find", action="store_true", help="profile single-result lookups")
    group.add_argument("--find-all", action="store_true", help="profile multiple-result lookups")
    group.add_argument("--walk", action="store_true", help="profile full tree scans")
    parser.add_argument("source", type=Path)
    parser.add_argument("deps", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    sys.path[:0] = [str(Path(__file__).resolve().parent), str(args.source.resolve()),
                    str(args.deps.resolve())]
    if args.walk:
        from walk_workload import cases
        jobs = cases()
    elif args.find_all:
        from find_all_workload import cases
        jobs = cases()
    elif args.find:
        from find_workload import cases
        jobs = cases()
        del jobs["parse_extract"]
    else:
        from workload import cases
        jobs = cases()
    collect(jobs, args.output)
