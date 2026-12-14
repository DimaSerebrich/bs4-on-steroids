"""Build the three README charts from stock CPython library comparisons."""

from html import escape
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from compare import summarize

INK, MUTED, GREEN = "#132942", "#475d75", "#006954"
# Hashes of the measured 4.15.0 and f160303 packages, excluding tests.
PACKAGES = {
    "upstream": "3e8b41549beb20db3e95e81e5b93cd537cb4835a64ce00b5eaae6e2678d868e4",
    "candidate": "067f859dbb97b80d934b3a5225641db60afc418d6e1f78f17a68c1d734acd5f8",
}


def chart(suite, title, rows):
    run = json.loads((HERE / f"{suite}.json").read_text())
    if (run["variants"] != {"A": "classic/upstream", "B": "classic/candidate"}
            or run["bs4_sha256"] != PACKAGES
            or not run["interpreters"]["classic"]["version"].startswith("3.15.3 ")):
        raise ValueError(f"{suite} needs the release and fork on stock CPython 3.15.3")
    data = summarize(run)
    height = 142 + len(rows) * 64
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="{height}" '
        f'viewBox="0 0 1024 {height}" role="img" aria-labelledby="title desc">',
        f'<title id="title">{escape(title)}</title>',
        '<desc id="desc">Median run times for Beautiful Soup 4.15.0 and BS4 on Steroids '
        'on CPython 3.15.3. Each bar shows the percentage of time saved by the fork.</desc>',
        f'<rect width="1024" height="{height}" rx="16" fill="#f7f9fc"/>',
        '<g font-family="Arial, Helvetica, sans-serif">',
    ]

    def text(x, y, label, size=17, color=INK, weight=400, anchor="start"):
        lines.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" fill="{color}" '
                     f'font-size="{size}" font-weight="{weight}">{escape(label)}</text>')

    def duration(us):
        return f"{us / 1000:.3f} ms" if suite == "combined" else f"{us:.2f} µs"

    text(28, 41, title, 27, weight=700)
    text(994, 40, "CPython 3.15.3", 18, MUTED, 700, "end")
    context = "Network time excluded" if suite == "combined" else "100 products in a parsed tree"
    text(28, 70, f"Median time per operation  ·  {len(run['orders'])} paired runs  ·  {context}", 17, MUTED)
    text(28, 109, "Operation", 17, MUTED, 700)
    text(518, 109, "Beautiful Soup 4.15.0", 17, INK, 700, "end")
    text(710, 109, "BS4 on Steroids", 17, GREEN, 700, "end")
    text(755, 109, "Time saved", 17, MUTED, 700)
    for index, (key, label, note) in enumerate(rows):
        y = 123 + 64 * index
        row = data[key]
        pct = -row["delta_pct"]["classic_bs4"]["median"]
        lines.append(f'<path d="M28 {y}H996" stroke="#d9e3ee"/>')
        text(28, y+27, label, 18, weight=700)
        text(28, y+48, note, 15, MUTED)
        text(518, y+39, duration(row["median_us"]["A"]), 20, INK, 400, "end")
        text(710, y+39, duration(row["median_us"]["B"]), 20, GREEN, 700, "end")
        lines.append(f'<rect x="755" y="{y+26}" width="147" height="12" rx="5" fill="#e0e8ef"/>')
        color = GREEN if pct >= 0 else "#a13b27"
        lines.append(f'<rect x="755" y="{y+26}" width="{1.47*abs(pct):.2f}" '
                     f'height="12" rx="5" fill="{color}"/>')
        text(994, y+39, f"{pct:.2f}%", 18, color, 700, "end")
    lines.append("</g></svg>")
    (HERE / f"{suite}.svg").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    chart("combined", "Parsing and extraction", [
        ("extract", "100 products", "Extract from a parsed tree"),
        ("parse_extract", "100 products", "Parse with html.parser and extract"),
        ("lxml_extract", "100 products", "Parse with lxml and extract"),
        ("books_extract", "Books to Scrape", "Extract 20 books from a parsed tree"),
        ("books_html", "Books to Scrape", "Parse with html.parser and extract"),
        ("books_lxml", "Books to Scrape", "Parse with lxml and extract"),
    ])
    chart("find_all", "Collecting matches with find_all()", [
        ("all_tags", "find_all(True)", "All 606 tags in document order"),
        ("name", 'find_all("a")', "All 100 links"),
        ("class", 'class_="sale"', "25 of 100 product cards"),
        ("joined", 'class_="product sale"', "Full class list, in order"),
        ("id", 'id="p99"', "One match, no tag name"),
        ("href", 'href=True', "All links with an href attribute"),
        ("class_limit", 'class_="sale", limit=5', "First five sale items"),
        ("multi", 'class_="title", href=True', "Two attributes on the same link"),
        ("regex", 'href=pattern', "Compiled regular expression"),
        ("name_limit", 'find_all("a", limit=10)', "First ten links"),
    ])
    chart("find", "First match with find()", [
        ("first", 'find("title")', "Near the start of the document"),
        ("last", 'find("footer")', "Near the end of the document"),
        ("miss", 'find("aside")', "No match"),
        ("id", 'find(id="p99")', "The last product"),
        ("class", 'find("span", class_="price")', "Price within one product"),
        ("direct", 'find("h2", recursive=False)', "Direct child of one product"),
        ("string", 'find(string="Кінець")', "Exact text in the footer"),
    ])
