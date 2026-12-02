# test_mytabs_links.py
import html
import re
import requests
from bs4 import BeautifulSoup

BASE_URL = "https://mytabs.ru"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
}


def inspect_mytabs(letter_slug="0-9"):
    letter_url = f"{BASE_URL}/akkordy/{letter_slug}"
    print(f"\n[1] Проверяем букву: {letter_url}")
    r1 = requests.get(letter_url, headers=HEADERS, timeout=20)
    print(f"    HTTP {r1.status_code}, длина HTML: {len(r1.text)}")
    soup1 = BeautifulSoup(r1.text, "html.parser")

    artist_links = []
    for a in soup1.find_all("a", href=True):
        href = a["href"].strip()
        path = re.sub(r"^https?://[^/]+", "", href).split("?")[0].rstrip("/")
        parts = [p for p in path.split("/") if p]
        if len(parts) == 3 and parts[0] == "akkordy" and parts[1] == letter_slug:
            full_u = href if href.startswith("http") else BASE_URL + path
            artist_links.append((a.get_text(" ", strip=True), full_u))

    print(f"    Найдено ссылок на исполнителей: {len(artist_links)}")
    for name, u in artist_links[:5]:
        print(f"      - {name!r} -> {u}")

    if not artist_links:
        print("    [!] Исполнители не найдены. Примеры ссылок /akkordy/ со страницы:")
        for a in soup1.find_all("a", href=re.compile(r"/akkordy/"))[:15]:
            print("     ", a["href"], "->", repr(a.get_text(" ", strip=True)))
        return

    artist_name, artist_url = artist_links[0]
    print(f"\n[2] Проверяем исполнителя: {artist_name!r} -> {artist_url}")
    r2 = requests.get(artist_url, headers=HEADERS, timeout=20)
    print(f"    HTTP {r2.status_code}, длина HTML: {len(r2.text)}")
    soup2 = BeautifulSoup(r2.text, "html.parser")

    song_links = []
    artist_path = re.sub(r"^https?://[^/]+", "", artist_url).split("?")[0].rstrip("/")
    for a in soup2.find_all("a", href=True):
        href = a["href"].strip()
        path = re.sub(r"^https?://[^/]+", "", href).split("?")[0].rstrip("/")
        if path.startswith(artist_path + "/"):
            full_u = href if href.startswith("http") else BASE_URL + path
            song_links.append((a.get_text(" ", strip=True), full_u))

    print(f"    Найдено ссылок на песни: {len(song_links)}")
    for sname, su in song_links[:5]:
        print(f"      - {sname!r} -> {su}")

    if not song_links:
        print("    [!] Песни не найдены. Примеры ссылок со страницы исполнителя:")
        for a in soup2.find_all("a", href=re.compile(r"/akkordy/"))[:15]:
            print("     ", a["href"], "->", repr(a.get_text(" ", strip=True)))
        return

    song_name, song_url = song_links[0]
    print(f"\n[3] Проверяем страницу песни: {song_name!r} -> {song_url}")
    r3 = requests.get(song_url, headers=HEADERS, timeout=20)
    print(f"    HTTP {r3.status_code}, длина HTML: {len(r3.text)}")
    soup3 = BeautifulSoup(r3.text, "html.parser")

    print("\n[4] Контейнеры на странице песни (pre / code / textarea / div с текстом):")
    for tag in soup3.find_all(["pre", "code", "textarea", "div", "article"]):
        if tag.name == "div" and tag.find(["header", "nav", "footer"]):
            continue
        raw = str(tag)
        raw = re.sub(r"<br\s*/?>", "\n", raw, flags=re.IGNORECASE)
        txt = html.unescape(re.sub(r"<[^<]+?>", "", raw)).strip()
        if 80 <= len(txt) <= 12000 and txt.count("\n") >= 4:
            tid = tag.get("id") or ""
            tcls = ".".join(tag.get("class", []))
            preview = " | ".join(line.strip() for line in txt.splitlines()[:4] if line.strip())
            print(f"    <{tag.name} id={tid!r} class={tcls!r}> len={len(txt)} lines={txt.count(chr(10))+1}")
            print(f"       preview: {preview[:120]}")


if __name__ == "__main__":
    inspect_mytabs("0-9")
