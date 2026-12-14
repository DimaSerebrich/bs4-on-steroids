"""Read the first page of the Books to Scrape demo catalogue."""

from urllib.parse import urljoin
from urllib.request import urlopen

from bs4 import BeautifulSoup

URL = "https://books.toscrape.com/"


def books(soup):
    rows = []
    for card in soup.find_all("article", class_="product_pod"):
        link = card.find("h3").find("a")
        price = card.find("p", class_="price_color").get_text(strip=True)
        rows.append((link["title"], price, urljoin(URL, link["href"])))
    return rows


if __name__ == "__main__":
    with urlopen(URL, timeout=15) as response:
        soup = BeautifulSoup(response.read(), "html.parser")
    for title, price, url in books(soup):
        print(f"{title} | {price} | {url}")
