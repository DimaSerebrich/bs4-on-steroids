"""Compare search results, object positions and callback traces in fresh processes."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys


def probe(mode=None):
    from bs4 import BeautifulSoup, SoupStrainer, Tag

    docs = {
        "html.parser": '<main>t<a class="hot red" id="1">1</a><b><a class="hot">2</a>'
                       '<a class="">3</a></b><a>4</a><!--c--><x:a id="5"/></main>',
        "xml": '<main xmlns:x="urn:one" xmlns:y="urn:two">'
               '<x:a id="1"/><y:a/><b><a class="hot red">1</a></b><a/>txt</main>'
    }
    docs["lxml"] = docs["html.parser"]
    docs["html5lib"] = docs["html.parser"]
    for parser, doc in docs.items():
        tree = BeautifulSoup(doc, parser)
        main = tree.find("main")
        # Object positions distinguish distinct nodes with identical markup.
        index = {id(tag): pos for pos, tag in enumerate(tree.descendants)}

        def snapshot(found):
            if found is None:
                return None
            if isinstance(found, list):
                return [type(found).__name__, type(found.source).__name__,
                        [index[id(tag)] for tag in found]]
            return index[id(found)]

        names = ("a", "b", "x:a", "y:a", "missing", True, None, b"a", re.compile("a$"),
                 ["a", "b"], SoupStrainer("a"), lambda tag: tag.name == "b")
        if mode:
            # Exercise literal, presence, shorthand and compound rules. Keep
            # the earlier search prototype's observation set independent.
            queries = [
                {}, {"attrs": {}}, {"attrs": "hot"}, {"attrs": {"class_": "hot"}},
                {"attrs": {"id": "1"}}, {"attrs": {"class": "red"}, "class_": "hot"},
                {"id": "1", "class_": "hot"}, {"id": ["1", "5"]},
            ]
            for key in ("class_", "id", "unknown", "string"):
                for rule in (True, False, None, "", "1", "t", "c", "hot", "hot red", "red"):
                    queries.append({key: rule})
            for node in (tree, main, main.find("b")):
                for name in (*names, "", False):
                    for recursive in (False, True):
                        for filters in queries:
                            if mode == "--find-all":
                                for limit in (None, 0, 1, 2, -1, True):
                                    yield snapshot(node.find_all(
                                        name, recursive=recursive, limit=limit, **filters
                                    ))
                            else:
                                yield snapshot(node.find(name, recursive=recursive, **filters))
            continue
        for node in (main, main.find("b")):
            for name in names:
                for recursive in (False, True):
                    yield snapshot(node.find(name, recursive=recursive))
                    for limit in (None, 0, 1, 2, 5, -1, True):
                        yield snapshot(node.find_all(name, recursive=recursive, limit=limit))

        links = [item for item in main.descendants if isinstance(item, Tag) and item.name == "a"]
        for node in links:
            for method in ("find_next", "find_previous", "find_next_sibling",
                           "find_previous_sibling", "find_parent"):
                for name in ("a", "b", "main", "x:a"):
                    yield snapshot(getattr(node, method)(name))

        events = []

        def capture(value):
            events.append(value)
            return value in ("hot red", "1")

        for key in ("class_", "id", "unknown"):
            for rule in (True, False, "", "hot", "hot red", ["hot", "1"], re.compile("o"),
                         capture, [capture, "hot"], ["red", capture]):
                for limit in (None, 1, 2):
                    events.clear()
                    result = main.find_all("a", limit=limit, **{key: rule})
                    yield snapshot(result), list(events)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group()
    group.add_argument("--find", dest="mode", action="store_const", const="--find")
    group.add_argument("--find-all", dest="mode", action="store_const", const="--find-all")
    p.add_argument("deps", type=Path)
    p.add_argument("sources", type=Path, nargs="+")
    args = p.parse_args()
    reference = None
    for source in args.sources:
        cmd = [sys.executable, "-I", "-S", __file__, "worker",
               str(source.resolve()), str(args.deps.resolve())]
        if args.mode:
            cmd.append(args.mode)
        output = subprocess.check_output(cmd)
        values = json.loads(output)
        if reference is not None and reference != values:
            for i, (a, b) in enumerate(zip(reference, values, strict=True)):
                if a != b:
                    raise AssertionError((source, i, a, b))
        reference = values
        print(source.name, len(values), hashlib.sha256(output).hexdigest())


if __name__ == "__main__":
    if sys.argv[1:2] == ["worker"]:
        sys.path[:0] = sys.argv[2:4]
        print(json.dumps(list(probe(*sys.argv[4:]))))
    else:
        main()
