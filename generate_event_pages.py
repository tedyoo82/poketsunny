#!/usr/bin/env python3
"""Generate individual event landing pages from events.json.

Each page targets one Pokémon GO event (SEO landing page):
  - Korean event name (from og:title), type badge, date schedule
  - Summary + link to the original pokemongo.com article
  - Full SEO meta (title/description/canonical/OG)

Also generates events/index.html listing all events, and removes
stale pages whose events no longer exist in events.json.

Output: events/{slug}.html  (slug = last path segment of the news URL)
"""

import json
import os
import re
import html as html_util

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "events.json")
OUT_DIR = os.path.join(BASE_DIR, "events")

BASE_URL = "https://pokesunny.com"

# 이벤트 타입 — 한국어 라벨 + 이모지 (script.js의 typeEmoji와 동일 계열)
EVENT_TYPES = {
    "community": ("커뮤니티 데이", "🟢"),
    "raid": ("레이드 데이", "🔴"),
    "supermega": ("슈퍼 메가 레이드 데이", "🟡"),
    "hatch": ("부화데이", "🐣"),
    "maxbattle": ("맥스배틀 데이", "🟣"),
    "wildweek": ("와일드 위크", "🟠"),
    "research": ("리서치", "🔵"),
    "store": ("스토어 & 세일", "🟡"),
    "season": ("시즌", "💜"),
    "collab": ("콜라보 이벤트", "🩵"),
    "special": ("스페셜 이벤트", "❄️"),
    "wildarea": ("와일드 에리어", "🌿"),
    "go": ("GO패스", "🎫"),
}

MONTHS_KO = ["", "1월", "2월", "3월", "4월", "5월", "6월",
             "7월", "8월", "9월", "10월", "11월", "12월"]


def slug_from_url(url: str) -> str:
    """https://pokemongo.com/ko/news/community-day-december-2026 → community-day-december-2026"""
    slug = url.rstrip("/").split("/")[-1]
    slug = re.sub(r"[^a-z0-9\-]", "", slug.lower())
    return slug or "event"


def format_date(iso: str) -> str:
    """2026-12-12 → 2026년 12월 12일"""
    m = re.match(r"(\d{4})-(\d{1,2})-(\d{1,2})", iso or "")
    if not m:
        return iso
    y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    return f"{y}년 {MONTHS_KO[mo]} {d}일"


def date_range_text(dates: list) -> str:
    if not dates:
        return "일정 미정"
    if len(dates) == 1:
        return format_date(dates[0])
    return f"{format_date(dates[0])} ~ {format_date(dates[-1])}"


def build_page(ev: dict) -> str:
    raw_name = ev.get("name", "이벤트")
    name = html_util.escape(raw_name)
    ev_type = ev.get("type", "special")
    type_label, type_emoji = EVENT_TYPES.get(ev_type, EVENT_TYPES["special"])
    dates = ev.get("dates") or []
    summary = html_util.escape(ev.get("summary") or "")
    image = ev.get("image") or ""
    source_url = ev.get("url", "")
    slug = slug_from_url(source_url)
    canonical = f"{BASE_URL}/events/{slug}.html"

    dates_html = ""
    if dates:
        items = "".join(f"<li>{format_date(d)}</li>" for d in dates)
        dates_html = f'<ul class="date-list">{items}</ul>'
    else:
        dates_html = '<p class="dates-empty">세부 일정이 아직 공개되지 않았어요.</p>'

    image_html = (
        f'<img class="event-img" src="{image}" alt="{name}" loading="lazy" />'
        if image else ""
    )

    # meta description: 원본 이름으로 만들고 한 번만 이스케이프
    desc = f"포켓몬GO {raw_name} 일정: {date_range_text(dates)}. 타입: {type_label}."
    desc_attr = html_util.escape(desc, quote=True)

    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{name} — 포켓몬 GO 이벤트 일정 | 포케써니</title>
  <meta name="description" content="{desc_attr}" />
  <meta name="robots" content="index, follow" />
  <link rel="canonical" href="{canonical}" />

  <meta property="og:type" content="article" />
  <meta property="og:site_name" content="포케써니" />
  <meta property="og:title" content="포케써니 | {name}" />
  <meta property="og:description" content="{desc_attr}" />
  <meta property="og:url" content="{canonical}" />
  {f'<meta property="og:image" content="{image}" />' if image else ""}
  <meta property="og:locale" content="ko_KR" />

  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700;900&family=Poppins:wght@500;600;700;800&display=swap" rel="stylesheet" />
  <style>
    :root {{
      --bg: #0b0b0f;
      --card: #14141c;
      --card-border: #2a2a3a;
      --text: #e8e8f0;
      --text-dim: #9898a8;
      --accent: #f8d030;
      --font-main: "Noto Sans KR", Poppins, sans-serif;
    }}
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    body {{
      font-family: var(--font-main);
      background: var(--bg);
      color: var(--text);
      line-height: 1.6;
      min-height: 100vh;
      display: flex;
      flex-direction: column;
    }}
    a {{ color: var(--accent); text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}

    .header {{
      background: rgba(20, 20, 28, 0.85);
      backdrop-filter: blur(12px);
      border-bottom: 1px solid var(--card-border);
      padding: 0.75rem 1.5rem;
      position: sticky;
      top: 0;
      z-index: 100;
    }}
    .header__inner {{
      max-width: 1100px;
      margin: 0 auto;
      display: flex;
      align-items: center;
      justify-content: space-between;
    }}
    .brand {{
      font-family: Poppins, var(--font-main);
      font-weight: 800;
      font-size: 1.35rem;
      color: var(--text);
      display: flex;
      align-items: center;
      gap: 0.5rem;
    }}
    .brand__ball {{
      width: 28px; height: 28px;
      background: radial-gradient(circle at 35% 35%, #ff6b6b, #c0392b);
      border-radius: 50%;
      display: inline-block;
      box-shadow: 0 0 8px rgba(255, 107, 107, 0.5);
    }}
    .nav {{ display: flex; gap: 1.25rem; font-size: 0.9rem; }}
    .nav a {{ color: var(--text-dim); }}
    .nav a:hover {{ color: var(--text); text-decoration: none; }}
    .btn-sm {{
      padding: 0.4rem 0.9rem;
      border: 1px solid var(--card-border);
      border-radius: 8px;
      font-size: 0.85rem;
      color: var(--text-dim);
      background: transparent;
      display: flex;
      align-items: center;
      gap: 0.4rem;
    }}
    .btn-sm:hover {{ border-color: var(--accent); color: var(--accent); }}

    main {{ flex: 1; max-width: 900px; margin: 0 auto; width: 100%; padding: 2rem 1.5rem; }}

    .event-card {{
      background: var(--card);
      border: 1px solid var(--card-border);
      border-radius: 20px;
      padding: 2rem;
      position: relative;
      overflow: hidden;
    }}
    .event-card::before {{
      content: "";
      position: absolute;
      top: -60%;
      left: 50%;
      transform: translateX(-50%);
      width: 300px;
      height: 300px;
      background: radial-gradient(circle, rgba(248, 208, 48, 0.08) 0%, transparent 70%);
      pointer-events: none;
    }}
    .event-type-badge {{
      display: inline-block;
      padding: 0.35rem 1rem;
      border-radius: 20px;
      font-size: 0.9rem;
      font-weight: 600;
      background: #1e1e2e;
      border: 1px solid var(--card-border);
      margin-bottom: 1rem;
    }}
    .event-title {{
      font-size: 1.7rem;
      font-weight: 800;
      margin-bottom: 0.5rem;
      word-break: keep-all;
    }}
    .event-dates {{
      color: var(--accent);
      font-weight: 700;
      font-size: 1.05rem;
      margin-bottom: 1.25rem;
    }}
    .event-img {{
      width: 100%;
      max-height: 360px;
      object-fit: cover;
      border-radius: 14px;
      margin-bottom: 1.25rem;
    }}
    .event-summary {{
      color: var(--text-dim);
      font-size: 0.98rem;
      margin-bottom: 1rem;
    }}

    .section-title {{
      font-size: 1.15rem;
      font-weight: 700;
      margin: 2rem 0 1rem;
      padding-bottom: 0.5rem;
      border-bottom: 2px solid var(--card-border);
      display: flex;
      align-items: center;
      gap: 0.5rem;
    }}
    .date-list {{
      list-style: none;
      display: flex;
      flex-wrap: wrap;
      gap: 0.5rem;
    }}
    .date-list li {{
      background: #1e1e2e;
      padding: 0.4rem 0.9rem;
      border-radius: 10px;
      font-size: 0.9rem;
      border: 1px solid var(--card-border);
    }}
    .dates-empty {{ color: var(--text-dim); font-size: 0.92rem; }}

    .source-box {{
      margin-top: 2rem;
      text-align: center;
    }}
    .btn-primary {{
      display: inline-flex;
      align-items: center;
      gap: 0.5rem;
      padding: 0.75rem 1.5rem;
      background: var(--accent);
      color: #0b0b0f;
      font-weight: 700;
      border-radius: 12px;
    }}
    .btn-primary:hover {{ text-decoration: none; filter: brightness(1.1); }}

    .page-nav {{
      display: flex;
      justify-content: space-between;
      margin-top: 2.5rem;
      padding-top: 1.5rem;
      border-top: 1px solid var(--card-border);
    }}
    .nav-link {{
      padding: 0.6rem 1.2rem;
      border: 1px solid var(--card-border);
      border-radius: 10px;
      font-size: 0.9rem;
      color: var(--text-dim);
    }}
    .nav-link:hover {{ border-color: var(--accent); color: var(--accent); text-decoration: none; }}

    footer {{
      text-align: center;
      padding: 1.5rem;
      font-size: 0.82rem;
      color: var(--text-dim);
      border-top: 1px solid var(--card-border);
      margin-top: 2rem;
    }}
    footer a {{ color: var(--text-dim); }}

    @media (max-width: 600px) {{
      .event-title {{ font-size: 1.3rem; }}
      main {{ padding: 1rem; }}
    }}
  </style>
</head>
<body>
  <header class="header">
    <div class="header__inner">
      <a class="brand" href="{BASE_URL}/index.html">
        <span class="brand__ball"></span>
        <span>포케써니</span>
      </a>
      <nav class="nav">
        <a href="{BASE_URL}/index.html">홈</a>
        <a href="{BASE_URL}/pokemon.html">포켓몬 사전</a>
        <a href="{BASE_URL}/events/index.html">이벤트</a>
      </nav>
      <a class="btn-sm" href="https://www.youtube.com/@Poke_Sunny" target="_blank" rel="noopener">
        <svg viewBox="0 0 24 24" width="16" height="16" fill="currentColor"><path d="M23.5 6.2a3 3 0 0 0-2.1-2.1C19.5 3.5 12 3.5 12 3.5s-7.5 0-9.4.6A3 3 0 0 0 .5 6.2 31 31 0 0 0 0 12a31 31 0 0 0 .5 5.8 3 3 0 0 0 2.1 2.1c1.9.6 9.4.6 9.4.6s7.5 0 9.4-.6a3 3 0 0 0 2.1-2.1A31 31 0 0 0 24 12a31 31 0 0 0-.5-5.8ZM9.5 15.5v-7l6.5 3.5-6.5 3.5Z"/></svg>
        유튜브
      </a>
    </div>
  </header>

  <main>
    <article class="event-card">
      <span class="event-type-badge">{type_emoji} {type_label}</span>
      <h1 class="event-title">{name}</h1>
      <div class="event-dates">📅 {date_range_text(dates)}</div>
      {image_html}
      {f'<p class="event-summary">{summary}</p>' if summary else ""}
    </article>

    <div class="section-title">📋 이벤트 일정</div>
    {dates_html}

    <div class="source-box">
      <a class="btn-primary" href="{source_url}" target="_blank" rel="noopener">
        원문 기사 바로가기 →
      </a>
    </div>

    <div class="page-nav">
      <a href="{BASE_URL}/events/index.html" class="nav-link">&larr; 전체 이벤트</a>
      <a href="{BASE_URL}/pokemon.html" class="nav-link">포켓몬 사전 &rarr;</a>
    </div>
  </main>

  <footer>
    <p>© 2026 포케써니 · 이벤트 출처: <a href="https://pokemongo.com/ko/news" target="_blank" rel="noopener">Pokémon GO 공식 뉴스</a></p>
  </footer>
</body>
</html>"""


def build_index(events: list) -> str:
    """events/index.html — 전체 이벤트 목록 페이지"""
    rows = ""
    for ev in events:
        slug = slug_from_url(ev.get("url", ""))
        ev_type = ev.get("type", "special")
        type_label, type_emoji = EVENT_TYPES.get(ev_type, EVENT_TYPES["special"])
        dates = ev.get("dates") or []
        name = html_util.escape(ev.get("name", "이벤트"))
        rows += (
            f'<a class="event-row" href="{slug}.html">'
            f'<span class="event-row__date">{date_range_text(dates)}</span>'
            f'<span class="event-row__emoji">{type_emoji}</span>'
            f'<span class="event-row__name">{name}</span>'
            f"</a>\n"
        )
    if not rows:
        rows = '<p class="dates-empty">등록된 이벤트가 없어요.</p>'

    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>포켓몬 GO 이벤트 일정 모음 — 포케써니</title>
  <meta name="description" content="포켓몬GO 커뮤니티 데이, 레이드 데이, 시즌 등 진행 중·예정 이벤트를 한곳에서 확인하세요. 15분마다 자동 갱신됩니다." />
  <meta name="robots" content="index, follow" />
  <link rel="canonical" href="{BASE_URL}/events/index.html" />
  <meta property="og:type" content="website" />
  <meta property="og:site_name" content="포케써니" />
  <meta property="og:title" content="포케써니 | 포켓몬 GO 이벤트 일정 모음" />
  <meta property="og:url" content="{BASE_URL}/events/index.html" />
  <meta property="og:locale" content="ko_KR" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700;900&family=Poppins:wght@500;600;700;800&display=swap" rel="stylesheet" />
  <style>
    :root {{
      --bg: #0b0b0f; --card: #14141c; --card-border: #2a2a3a;
      --text: #e8e8f0; --text-dim: #9898a8; --accent: #f8d030;
      --font-main: "Noto Sans KR", Poppins, sans-serif;
    }}
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    body {{ font-family: var(--font-main); background: var(--bg); color: var(--text); line-height: 1.6; min-height: 100vh; display: flex; flex-direction: column; }}
    a {{ color: var(--accent); text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
    .header {{ background: rgba(20,20,28,0.85); backdrop-filter: blur(12px); border-bottom: 1px solid var(--card-border); padding: 0.75rem 1.5rem; }}
    .header__inner {{ max-width: 1100px; margin: 0 auto; display: flex; align-items: center; justify-content: space-between; }}
    .brand {{ font-family: Poppins, var(--font-main); font-weight: 800; font-size: 1.35rem; color: var(--text); display: flex; align-items: center; gap: 0.5rem; }}
    .brand__ball {{ width: 28px; height: 28px; background: radial-gradient(circle at 35% 35%, #ff6b6b, #c0392b); border-radius: 50%; display: inline-block; }}
    .nav {{ display: flex; gap: 1.25rem; font-size: 0.9rem; }}
    .nav a {{ color: var(--text-dim); }}
    .nav a:hover {{ color: var(--text); text-decoration: none; }}
    main {{ flex: 1; max-width: 900px; margin: 0 auto; width: 100%; padding: 2rem 1.5rem; }}
    h1 {{ font-size: 1.5rem; margin-bottom: 1.5rem; }}
    .event-row {{
      display: flex; align-items: center; gap: 0.75rem;
      background: var(--card); border: 1px solid var(--card-border);
      border-radius: 12px; padding: 0.9rem 1.1rem; margin-bottom: 0.75rem;
    }}
    .event-row:hover {{ border-color: var(--accent); text-decoration: none; }}
    .event-row__date {{ font-size: 0.82rem; color: var(--text-dim); min-width: 150px; }}
    .event-row__name {{ font-weight: 600; color: var(--text); word-break: keep-all; }}
    .dates-empty {{ color: var(--text-dim); }}
    footer {{ text-align: center; padding: 1.5rem; font-size: 0.82rem; color: var(--text-dim); border-top: 1px solid var(--card-border); }}
    footer a {{ color: var(--text-dim); }}
    @media (max-width: 600px) {{ .event-row__date {{ min-width: 110px; }} main {{ padding: 1rem; }} }}
  </style>
</head>
<body>
  <header class="header">
    <div class="header__inner">
      <a class="brand" href="{BASE_URL}/index.html">
        <span class="brand__ball"></span>
        <span>포케써니</span>
      </a>
      <nav class="nav">
        <a href="{BASE_URL}/index.html">홈</a>
        <a href="{BASE_URL}/pokemon.html">포켓몬 사전</a>
        <a href="{BASE_URL}/events/index.html">이벤트</a>
      </nav>
    </div>
  </header>
  <main>
    <h1>🎪 포켓몬 GO 이벤트 일정 모음</h1>
    {rows}
  </main>
  <footer>
    <p>© 2026 포케써니 · 이벤트 출처: <a href="https://pokemongo.com/ko/news" target="_blank" rel="noopener">Pokémon GO 공식 뉴스</a></p>
  </footer>
</body>
</html>"""


def main() -> None:
    with open(DATA_FILE, encoding="utf-8") as f:
        events = json.load(f)

    os.makedirs(OUT_DIR, exist_ok=True)

    # 현재 이벤트 slug 목록
    current_files = set()
    for ev in events:
        slug = slug_from_url(ev.get("url", ""))
        filename = f"{slug}.html"
        current_files.add(filename)
        path = os.path.join(OUT_DIR, filename)
        with open(path, "w", encoding="utf-8") as f:
            f.write(build_page(ev))
        print(f"  generated: events/{filename}")

    # 목록 페이지
    index_path = os.path.join(OUT_DIR, "index.html")
    with open(index_path, "w", encoding="utf-8") as f:
        f.write(build_index(events))

    # events.json에 없는 오래된 페이지 제거
    removed = 0
    for fname in os.listdir(OUT_DIR):
        if not fname.endswith(".html") or fname == "index.html":
            continue
        if fname not in current_files:
            os.remove(os.path.join(OUT_DIR, fname))
            removed += 1
            print(f"  removed stale: events/{fname}")

    print(f"\n✅ Generated {len(events)} event pages in events/")
    if removed:
        print(f"   Removed {removed} stale pages")


if __name__ == "__main__":
    main()