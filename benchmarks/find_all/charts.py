"""Build the current catalogue and find_all figures from the recorded samples."""

from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from find.charts import catalogues, chart

if __name__ == "__main__":
    catalogues(HERE, step=20)
    chart("find_all", "Time saved per find_all() call",
          "Compared with the previous fork  ·  Python 3.15.3  ·  100 products  ·  32 paired measurements", [
              ("class", 'class_="sale"', "25 of 100 product cards"),
              ("joined", 'class_="product sale"', "Full class list, in order"),
              ("id", 'id="p99"', "One match, no tag name"),
              ("href", 'href=True', "All links with an href attribute"),
              ("class_limit", 'class_="sale", limit=5', "First five sale items"),
              ("multi", 'class_="title", href=True', "Two attributes on the same link"),
              ("regex", 'href=pattern', "Compiled regular expression"),
              ("name_limit", 'find_all("a", limit=10)', "First ten links"),
          ], 20, HERE)
