#!/usr/bin/env python3
"""Generate sitemap.xml with all individual Pokémon pages and event pages."""

import os
import glob
from datetime import date

BASE_URL = "https://pokesunny.com"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
POKEDEX_DIR = os.path.join(BASE_DIR, "pokedex")
EVENTS_DIR = os.path.join(BASE_DIR, "events")
GUIDE_DIR = os.path.join(BASE_DIR, "guide")


def url_entry(loc: str, lastmod: str, changefreq: str, priority: str) -> str:
    return (
        "  <url>\n"
        f"    <loc>{loc}</loc>\n"
        f"    <lastmod>{lastmod}</lastmod>\n"
        f"    <changefreq>{changefreq}</changefreq>\n"
        f"    <priority>{priority}</priority>\n"
        "  </url>"
    )


def generate_sitemap():
    today = date.today().isoformat()

    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
        url_entry(f"{BASE_URL}/", today, "weekly", "1.0"),
        url_entry(f"{BASE_URL}/pokemon.html", today, "weekly", "0.8"),
        url_entry(f"{BASE_URL}/events/index.html", today, "daily", "0.8"),
    ]

    # 이벤트 랜딩 페이지
    event_pages = sorted(glob.glob(os.path.join(EVENTS_DIR, "*.html")))
    for page in event_pages:
        filename = os.path.basename(page)
        if filename == "index.html":
            continue
        lines.append(url_entry(f"{BASE_URL}/events/{filename}", today, "weekly", "0.7"))

    # 가이드 페이지 (허브 + 타입 상성표 + 랭킹)
    guide_pages = sorted(glob.glob(os.path.join(GUIDE_DIR, "*.html")))
    for page in guide_pages:
        filename = os.path.basename(page)
        if filename == "index.html":
            lines.append(url_entry(f"{BASE_URL}/guide/index.html", today, "weekly", "0.8"))
        else:
            lines.append(url_entry(f"{BASE_URL}/guide/{filename}", today, "monthly", "0.7"))

    # 포켓몬 개별 페이지
    poke_pages = sorted(glob.glob(os.path.join(POKEDEX_DIR, "pokemon-*.html")))
    for page in poke_pages:
        filename = os.path.basename(page)
        lines.append(url_entry(f"{BASE_URL}/pokedex/{filename}", today, "monthly", "0.6"))

    lines.append("</urlset>")

    sitemap_path = os.path.join(BASE_DIR, "sitemap.xml")
    with open(sitemap_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print(
        f"Generated sitemap.xml: {len(event_pages) - 1} event pages + "
        f"{len(guide_pages)} guide pages + {len(poke_pages)} Pokémon pages"
    )


if __name__ == "__main__":
    generate_sitemap()