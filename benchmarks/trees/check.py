"""Check node data, links, serialization and editing against an upstream checkout."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys


def inputs():
    from bs4 import SoupStrainer

    bodies = (
        "", "A &amp; B &#65; &copy;", "\r\n\t \f", "\xa0\u2003\v", "é中🙂",
        "<!--note-->tail", "<script>x < y</script><style>.x{}</style>",
        "<span>a</span> mixed <b>text</b> after", "<pre>\t\n  </pre> \n",
        "<b><i>broken</b></i><br/>end", "<template>text</template>",
        "<ruby>漢<rt>kan</rt></ruby>", "<textarea>\n  a\nb </textarea>",
        "<p>loose <a href>link</a>", "<![CDATA[a < b]]>", "<hr><img src='x'/>",
    )
    attrs = ("", ' class=" a  b\tc " id="s"', ' class="" data-x="1 &amp; 2"',
             ' data-x="red\u2003blue" hidden', ' class="x" class="y"')
    for parser in ("html.parser", "lxml", "html5lib"):
        for body in bodies:
            for attr in attrs:
                doc = f"<main><div{attr}>{body}</div><p>кінець</p></main>"
                yield parser, doc, {}
                yield parser, doc.encode(), {"from_encoding": "utf-8"}
                yield parser, doc, {"multi_valued_attributes": {"div": {"data-x"}}}
                if parser != "html5lib":
                    yield parser, doc, {"parse_only": SoupStrainer("div")}
    for ns in ("", ' xmlns="urn:doc"'):
        for body in ("", "Ї &amp; 題", "<x:n/>tail", "<![CDATA[ <test> ]]>",
                     '<b xmlns:x="urn:other" x:k="z"/>', "a<!--comment-->b<?pi test?>"):
            for attr in ("", ' x:ref="1"', ' xml:lang="uk" a="b"', ' class="a b"'):
                doc = f'<r xmlns:x="urn:x"{ns}><a{attr}>{body}</a><x:n x:k="v"/></r>'
                yield "xml", doc, {}
                yield "xml", doc.encode(), {"from_encoding": "utf-8"}


def snapshot(tree):
    from bs4 import Tag

    nodes = [tree, *tree.descendants]
    position = {id(n): i for i, n in enumerate(nodes)}
    position[id(None)] = None
    structure = []
    for node in nodes:
        links = [position[id(getattr(node, k))] for k in (
            "parent", "previous_element", "next_element", "previous_sibling", "next_sibling"
        )]
        entry = [type(node).__name__, links, node.hidden]
        if isinstance(node, Tag):
            attrs = [(type(k).__name__, k, getattr(k, "namespace", None),
                      type(v).__name__, v) for k, v in node.attrs.items()]
            entry.extend([node.name, node.prefix, node.namespace, node._namespaces,
                          node.sourceline, node.sourcepos, attrs,
                          [position[id(child)] for child in node.contents]])
        else:
            entry.append(str(node))
        structure.append(entry)
    return [structure, tree.decode(), tree.get_text("|", strip=True)]


def probe():
    from bs4 import BeautifulSoup

    for parser, data, options in inputs():
        soup = BeautifulSoup(data, parser, **options)
        initial = snapshot(soup)
        nodes = soup.find_all(True)
        if nodes:
            nodes[0].append(soup.new_string("added"))
            if len(nodes) > 1:
                nodes[0].append(nodes[-1].extract())
        encoded = json.dumps([initial, snapshot(soup)], sort_keys=True).encode()
        yield sha256(encoded).hexdigest()


def check():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("deps", type=Path)
    p.add_argument("upstream", type=Path)
    p.add_argument("candidate", type=Path)
    args = p.parse_args()
    results = []
    for source in (args.upstream, args.candidate):
        cmd = [sys.executable, "-I", "-S", __file__, "worker",
               str(source.resolve()), str(args.deps.resolve())]
        output = subprocess.check_output(cmd)
        values = json.loads(output)
        print(source.name, len(values), sha256(output).hexdigest())
        results.append(values)
    for index, (a, b) in enumerate(zip(*results, strict=True)):
        if a != b:
            raise AssertionError(f"Mismatch at input {index}: {a} vs {b}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["worker"]:
        sys.path[:0] = sys.argv[2:]
        print(json.dumps(list(probe())))
    else:
        check()
