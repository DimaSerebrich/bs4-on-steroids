"""Rebuild the README figures from both runs with the standard library."""

from html import escape
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from compare import pooled

INK, MUTED = "#14253c", "#495e77"
STOCK, MODIFIED = "#3457c6", "#007c70"


def chart(suite, title, subtitle, rows, step, folder=HERE):
    data = pooled([folder / f"{suite}-{run}.json" for run in ("samples", "repeat")])
    height = 146 + 62 * len(rows)
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="960" height="{height}" '
        f'viewBox="0 0 960 {height}" role="img" aria-labelledby="title desc">',
        f'<title id="title">{escape(title)}</title>',
        f'<desc id="desc">{escape(subtitle)}. Values show median percentage reductions '
        'in elapsed time for stock and modified Python, respectively.</desc>',
        f'<rect width="960" height="{height}" rx="16" fill="#f7f9fd"/>',
        '<g font-family="Arial, Helvetica, sans-serif">',
    ]

    def text(x, y, label, size=16, color=INK, weight=400, anchor="start"):
        lines.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" fill="{color}" '
                     f'font-size="{size}" font-weight="{weight}">{escape(label)}</text>')

    text(28, 40, title, 26, weight=700)
    text(28, 68, subtitle, 16, MUTED)
    text(28, 110, "Operation", 16, MUTED, 700)
    text(804, 110, "Stock", 16, STOCK, 700, "end")
    text(930, 110, "Modified", 16, MODIFIED, 700, "end")
    for i in range(5):
        x = 326 + 94 * i
        text(x, 110, f"{step*i}%", 14, MUTED, anchor="middle")
        lines.append(f'<path d="M{x} 124V{height-22}" stroke="#d8e1ed"/>')
    for index, (key, label, note) in enumerate(rows):
        top = 124 + 62 * index
        lines.append(f'<path d="M28 {top}H932" stroke="#e1e8f0"/>')
        text(28, top+26, label, 18, weight=700)
        text(28, top+47, note, 15, MUTED)
        for variant, offset, column, color in (
            ("classic_bs4", 17, 804, STOCK), ("modified_bs4", 33, 930, MODIFIED)
        ):
            pct = -data[key]["delta_pct"][variant]["median"]
            if not 0 <= pct <= 4 * step:
                raise ValueError(f"Adjust axis for {key}")
            lines.append(f'<rect x="326" y="{top+offset}" width="{94*pct/step:.2f}" '
                         f'height="12" rx="3" fill="{color}"/>')
            text(column, top+38, f"{pct:.2f}%", 18, color, 700, "end")
    lines.append("</g></svg>")
    (folder / f"{suite}.svg").write_text("\n".join(lines) + "\n", encoding="utf-8")


def catalogues(folder=HERE, step=15):
    chart("combined", "Time saved on two catalogues",
          "BS4 on Steroids vs Beautiful Soup 4.15.0  ·  Python 3.15.3  ·  Network time excluded", [
              ("extract", "100 products", "Extract from a parsed tree"),
              ("parse_extract", "100 products", "Parse with html.parser and extract"),
              ("lxml_extract", "100 products", "Parse with lxml and extract"),
              ("books_extract", "Books to Scrape", "Extract 20 books from a parsed tree"),
              ("books_html", "Books to Scrape", "Parse with html.parser and extract"),
              ("books_lxml", "Books to Scrape", "Parse with lxml and extract"),
          ], step, folder)


if __name__ == "__main__":
    catalogues()
    chart("find", "Time saved per find() call",
          "Same parser before and after  ·  Python 3.15.3  ·  100 products  ·  32 paired measurements", [
              ("first", 'find("title")', "Near the start of the document"),
              ("last", 'find("footer")', "Near the end of the document"),
              ("miss", 'find("aside")', "No match"),
              ("id", 'find(id="p99")', "The last product"),
              ("class", 'find("span", class_="price")', "Price within one product"),
              ("direct", 'find("h2", recursive=False)', "Direct child of one product"),
              ("string", 'find(string="Кінець")', "Exact text in the footer"),
          ], 25)
