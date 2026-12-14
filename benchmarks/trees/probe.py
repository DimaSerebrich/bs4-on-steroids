"""Count constructor calls, MEM/OBJ requests and traced bytes in separate passes."""
import argparse
import gc
import json
from pathlib import Path
from profiling.tracing import Profile
import shlex
from statistics import median
import subprocess
import sys
import sysconfig
from tempfile import TemporaryDirectory
import tracemalloc


def measure(counter, find_only=False):
    from workload import digest

    if find_only:
        from bs4.element import ResultSet, SoupStrainer
        from find_workload import cases
        calls = {
            "SoupStrainer": SoupStrainer.__init__.__code__,
            "ResultSet": ResultSet.__init__.__code__,
        }
    else:
        from bs4 import NavigableString, PageElement
        from bs4.element import XMLAttributeDict
        from tree_workload import cases
        calls = {
            "setup": PageElement.setup.__code__,
            "string_new": NavigableString.__new__.__code__,
            "xml_attr_write": XMLAttributeDict.__setitem__.__code__,
        }
    for key, (fn, _) in cases().items():
        if key == "parse_extract":
            continue
        for _ in range(3):
            fn()
        expected = digest(fn())
        gc.collect()
        gc.disable()
        try:
            profiler = Profile()
            profiler.runcall(fn)
            counts = {entry.code: entry.callcount for entry in profiler.getstats()}
            samples = []
            for _ in range(5):
                gc.collect()
                requests = counter.measure(lambda unused: fn(), "")
                gc.collect()
                tracemalloc.start()
                tree = fn()
                live, peak = tracemalloc.get_traced_memory()
                tracemalloc.stop()
                del tree
                samples.append([requests, live, peak])
        finally:
            gc.enable()
        yield key, {
            "sha256": expected,
            "calls": {name: counts.get(code, 0) for name, code in calls.items()},
            "samples": samples,
            "median": dict(zip(("requests", "live_bytes", "peak_bytes"),
                               map(median, zip(*samples)))),
        }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--find", action="store_true", help="measure the find() workloads")
    for key in ("counter", "deps", "upstream", "candidate", "output"):
        p.add_argument(key, type=Path)
    args = p.parse_args()
    if sysconfig.get_config_var("Py_GIL_DISABLED") or sysconfig.get_config_var("Py_DEBUG"):
        p.error("The allocator counter requires a GIL-enabled release build")
    with TemporaryDirectory() as tmp:
        binary = Path(tmp) / ("_m02count" + sysconfig.get_config_var("EXT_SUFFIX"))
        cmd = shlex.split(sysconfig.get_config_var("LDSHARED"))
        for k in ("include", "platinclude"):
            cmd.append("-I" + sysconfig.get_path(k))
        subprocess.run([*cmd, "-O2", "-fPIC", args.counter, "-o", binary], check=True)
        runs = {}
        for label in ("upstream", "candidate"):
            cmd = [sys.executable, "-I", "-S", __file__, "worker", tmp,
                   str(getattr(args, label).resolve()), str(args.deps.resolve())]
            if args.find:
                cmd.append("--find")
            runs[label] = json.loads(subprocess.check_output(cmd))
        for case, before in runs["upstream"].items():
            after = runs["candidate"][case]
            if before["sha256"] != after["sha256"]:
                raise AssertionError(case)
            print(case, before["median"], after["median"])
        args.output.write_text(json.dumps(runs, indent=2) + "\n")


if __name__ == "__main__":
    if sys.argv[1:2] == ["worker"]:
        sys.path[:0] = [str(Path(__file__).resolve().parents[1]), *sys.argv[2:5]]
        import _m02count
        print(json.dumps(dict(measure(_m02count, "--find" in sys.argv[5:]))))
    else:
        main()
