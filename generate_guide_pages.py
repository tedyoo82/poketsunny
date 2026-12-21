#!/usr/bin/env python3
"""Generate data-driven guide pages for SEO.

Pages generated into guide/:
  - index.html            가이드 허브 (타입 상성 + 랭킹 링크)
  - type-{en}.html x18    타입별 상성표 (공격/방어 관점) + 해당 타입 포켓몬 목록
  - ranking-{x}.html x4   스펙 TOP 100 (종합/공격력/방어력/체력)

Type chart uses Pokémon GO multipliers:
  - 본가 2x   → GO 1.6배  (효과가 굉장하다)
  - 본가 0.5x → GO 0.625배 (효과가 별로다)
  - 본가 0x   → GO 0.39배  (GO에는 무효가 없음, 이중 반감)

Data sources: pokemon.json (스펙·타입·포켓몬 목록)
"""

import json
import os
import re
import html as html_util

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "pokemon.json")
OUT_DIR = os.path.join(BASE_DIR, "guide")

BASE_URL = "https://pokesunny.com"

# ----------------------------------------------------------------
# 타입 데이터
# ----------------------------------------------------------------
TYPE_COLORS = {
    "격투": "#FF8000", "비행": "#A890FF", "독": "#A838F8",
    "땅": "#E8CB68", "바위": "#B8A038", "벌레": "#A8B820",
    "고스트": "#705898", "얼음": "#98D8D8", "드래곤": "#7038F8",
    "강철": "#B8B8D0", "불꽃": "#F08030", "물": "#6890F0",
    "풀": "#78C850", "전기": "#F8D030", "에스퍼": "#F85888",
    "노말": "#A8A878", "페어리": "#EE99AC", "악": "#5A5A72",
}

TYPE_EMOJI = {
    "격투": "🥊", "비행": "🕊️", "독": "☠️", "땅": "🏔️",
    "바위": "🪨", "벌레": "🐛", "고스트": "👻", "얼음": "❄️",
    "드래곤": "🐉", "강철": "⚙️", "불꽃": "🔥", "물": "💧",
    "풀": "🌿", "전기": "⚡", "에스퍼": "🔮", "노말": "⚪", "페어리": "🧚",
    "악": "🌑",
}

TYPE_EN = {
    "노말": "normal", "불꽃": "fire", "물": "water", "전기": "electric",
    "풀": "grass", "얼음": "ice", "격투": "fighting", "독": "poison",
    "땅": "ground", "비행": "flying", "에스퍼": "psychic", "벌레": "bug",
    "바위": "rock", "고스트": "ghost", "드래곤": "dragon", "악": "dark",
    "강철": "steel", "페어리": "fairy",
}

# 본가 기준 상성 차트 (검증됨)
#   strong: 본가 2x  → GO 1.6배
#   weak:   본가 0.5x → GO 0.625배
#   immune: 본가 0x  → GO 0.39배 (GO에는 무효 타입 관계가 없음)
TYPE_CHART = {
    "노말": {"strong": [], "weak": ["바위", "강철"], "immune": ["고스트"]},
    "불꽃": {"strong": ["풀", "벌레", "얼음", "강철"], "weak": ["불꽃", "물", "바위"]},
    "물": {"strong": ["불꽃", "땅", "바위"], "weak": ["물", "풀", "드래곤"]},
    "전기": {"strong": ["물", "비행"], "weak": ["전기", "풀", "드래곤"]},
    "풀": {"strong": ["물", "땅", "바위"],
           "weak": ["불꽃", "풀", "독", "비행", "벌레", "드래곤", "강철"]},
    "얼음": {"strong": ["풀", "땅", "비행", "드래곤"], "weak": ["불꽃", "물", "얼음", "강철"]},
    "격투": {"strong": ["노말", "얼음", "바위"],
             "weak": ["독", "비행", "에스퍼", "벌레", "페어리"], "immune": ["고스트"]},
    "독": {"strong": ["풀", "페어리"], "weak": ["독", "땅", "바위", "고스트"]},
    "땅": {"strong": ["불꽃", "전기", "강철", "독", "바위"],
           "weak": ["풀", "벌레"], "immune": ["비행"]},
    "비행": {"strong": ["풀", "격투", "벌레"], "weak": ["바위", "강철", "전기"]},
    "에스퍼": {"strong": ["격투", "독"], "weak": ["에스퍼", "강철", "악"]},
    "벌레": {"strong": ["풀", "에스퍼", "악"],
             "weak": ["불꽃", "격투", "독", "비행", "고스트", "강철"]},
    "바위": {"strong": ["불꽃", "얼음", "비행", "벌레"], "weak": ["격투", "땅", "강철"]},
    "고스트": {"strong": ["에스퍼", "고스트"], "weak": ["악"]},
    "드래곤": {"strong": ["드래곤"], "weak": ["강철"]},
    "악": {"strong": ["고스트", "에스퍼"], "weak": ["격투", "악", "페어리"]},
    "강철": {"strong": ["바위", "얼음", "페어리"], "weak": ["불꽃", "물", "전기"]},
    "페어리": {"strong": ["격투", "드래곤", "악"], "weak": ["불꽃", "독", "강철"]},
}

ALL_TYPES = list(TYPE_CHART.keys())

# ----------------------------------------------------------------
# 공통 유틸
# ----------------------------------------------------------------
COMMON_CSS = """
    :root {
      --bg: #0b0b0f; --card: #14141c; --card-border: #2a2a3a;
      --text: #e8e8f0; --text-dim: #9898a8; --accent: #f8d030;
      --font-main: "Noto Sans KR", Poppins, sans-serif;
    }
    * { margin: 0; padding: 0; box-sizing: border-box; }
    body { font-family: var(--font-main); background: var(--bg); color: var(--text); line-height: 1.6; min-height: 100vh; display: flex; flex-direction: column; }
    a { color: var(--accent); text-decoration: none; }
    a:hover { text-decoration: underline; }
    .header { background: rgba(20,20,28,0.85); backdrop-filter: blur(12px); border-bottom: 1px solid var(--card-border); padding: 0.75rem 1.5rem; position: sticky; top: 0; z-index: 100; }
    .header__inner { max-width: 1100px; margin: 0 auto; display: flex; align-items: center; justify-content: space-between; }
    .brand { font-family: Poppins, var(--font-main); font-weight: 800; font-size: 1.35rem; color: var(--text); display: flex; align-items: center; gap: 0.5rem; }
    .brand__ball { width: 28px; height: 28px; background: radial-gradient(circle at 35% 35%, #ff6b6b, #c0392b); border-radius: 50%; display: inline-block; box-shadow: 0 0 8px rgba(255,107,107,0.5); }
    .nav { display: flex; gap: 1.25rem; font-size: 0.9rem; flex-wrap: wrap; }
    .nav a { color: var(--text-dim); }
    .nav a:hover { color: var(--text); text-decoration: none; }
    main { flex: 1; max-width: 1000px; margin: 0 auto; width: 100%; padding: 2rem 1.5rem; }
    .section-title { font-size: 1.15rem; font-weight: 700; margin: 2rem 0 1rem; padding-bottom: 0.5rem; border-bottom: 2px solid var(--card-border); display: flex; align-items: center; gap: 0.5rem; }
    .type-badge { padding: 0.3rem 0.85rem; border-radius: 20px; font-size: 0.85rem; font-weight: 600; display: inline-block; }
    .page-nav { display: flex; justify-content: space-between; margin-top: 2.5rem; padding-top: 1.5rem; border-top: 1px solid var(--card-border); }
    .nav-link { padding: 0.6rem 1.2rem; border: 1px solid var(--card-border); border-radius: 10px; font-size: 0.9rem; color: var(--text-dim); }
    .nav-link:hover { border-color: var(--accent); color: var(--accent); text-decoration: none; }
    footer { text-align: center; padding: 1.5rem; font-size: 0.82rem; color: var(--text-dim); border-top: 1px solid var(--card-border); margin-top: 2rem; }
    footer a { color: var(--text-dim); }
    @media (max-width: 600px) { main { padding: 1rem; } .nav { gap: 0.8rem; font-size: 0.82rem; } }
"""


def page_head(title: str, desc: str, canonical: str, og_image: str = "") -> str:
    desc_attr = html_util.escape(desc, quote=True)
    og_img = f'\n  <meta property="og:image" content="{og_image}" />' if og_image else ""
    return f"""<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html_util.escape(title)}</title>
  <meta name="description" content="{desc_attr}" />
  <meta name="robots" content="index, follow" />
  <link rel="canonical" href="{canonical}" />
  <meta property="og:type" content="article" />
  <meta property="og:site_name" content="포케써니" />
  <meta property="og:title" content="포케써니 | {html_util.escape(title)}" />
  <meta property="og:description" content="{desc_attr}" />
  <meta property="og:url" content="{canonical}" />{og_img}
  <meta property="og:locale" content="ko_KR" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700;900&family=Poppins:wght@500;600;700;800&display=swap" rel="stylesheet" />"""


HEADER_HTML = """  <header class="header">
    <div class="header__inner">
      <a class="brand" href="{base}/index.html">
        <span class="brand__ball"></span>
        <span>포케써니</span>
      </a>
      <nav class="nav">
        <a href="{base}/index.html">홈</a>
        <a href="{base}/pokemon.html">포켓몬 사전</a>
        <a href="{base}/guide/index.html">가이드</a>
        <a href="{base}/events/index.html">이벤트</a>
      </nav>
    </div>
  </header>"""

FOOTER_HTML = """  <footer>
    <p>© 2026 포케써니 · 데이터 제공: <a href="https://pokemon-go-api.github.io" target="_blank" rel="noopener">Pokémon GO API</a> · 타입 상성: Pokémon GO 공식 배율</p>
  </footer>"""


def slugify(name: str) -> str:
    s = name.lower()
    s = s.replace("'", "").replace(".", "").replace("_", "")
    return re.sub(r"[^a-z0-9\-]", "", s)


def type_badge(t: str) -> str:
    color = TYPE_COLORS.get(t, "#888888")
    emoji = TYPE_EMOJI.get(t, "❓")
    return (
        f'<span class="type-badge" style="background-color:{color}22;color:{color};'
        f'border:1px solid {color}55;">{emoji} {t}</span>'
    )


def pokedex_link(pk: dict) -> str:
    return f"../pokedex/pokemon-{pk['dexNr']}-{slugify(pk.get('nameEn', 'unknown'))}.html"


def total_stats(pk: dict) -> int:
    s = pk.get("stats") or {}
    return s.get("stamina", 0) + s.get("attack", 0) + s.get("defense", 0)


# ----------------------------------------------------------------
# 타입 페이지
# ----------------------------------------------------------------
def build_type_page(t: str, pokemon_by_type: dict) -> str:
    chart = TYPE_CHART[t]
    en = TYPE_EN[t]
    canonical = f"{BASE_URL}/guide/type-{en}.html"
    strong = chart["strong"]
    weak = chart["weak"]
    immune = chart.get("immune", [])

    # 방어 관점: 이 타입에 1.6배/0.625배로 공격하는 타입들
    weak_against = [a for a in ALL_TYPES if t in TYPE_CHART[a]["strong"]]
    resist_against = [a for a in ALL_TYPES if t in TYPE_CHART[a]["weak"]]

    # 이 타입 포켓몬 (종합 스펙 내림차순)
    mon_list = sorted(pokemon_by_type.get(t, []), key=total_stats, reverse=True)
    mon_count = len(mon_list)
    top_mons = mon_list[:40]

    mon_rows = ""
    for pk in top_mons:
        types_html = " ".join(type_badge(x) for x in pk.get("types") or [])
        img = pk.get("image") or ""
        img_html = f'<img src="{img}" alt="{pk["name"]}" loading="lazy" class="mon-img" />' if img else ""
        mon_rows += (
            f'<a class="mon-row" href="{pokedex_link(pk)}">'
            f'{img_html}'
            f'<span class="mon-name">{html_util.escape(pk["name"])}</span>'
            f'<span class="mon-types">{types_html}</span>'
            f'<span class="mon-stats">합계 {total_stats(pk)}</span>'
            f"</a>\n"
        )

    immune_note = ""
    if immune:
        immune_note = (
            f'<p class="chart-note">※ Pokémon GO에는 "무효" 타입이 없어요. '
            f"본가에서는 무효인 관계도 GO에서는 <b>0.39배</b> 데미지가 적용됩니다.</p>"
        )

    weak_badges = " ".join(type_badge(x) for x in weak_against)
    resist_badges = " ".join(type_badge(x) for x in resist_against)
    strong_badges = " ".join(type_badge(x) for x in strong) if strong else '<span class="none">없음 — 노말 타입은 어떤 타입에도 2배가 아니에요</span>'
    weak_atk_badges = " ".join(type_badge(x) for x in weak) if weak else "없음"

    title = f"{t} 타입 상성표 — 약점·강점 한눈에 | 포케써니"
    desc = (
        f"포켓몬GO {t} 타입 상성 정리. "
        + (f"{t} 공격은 {'·'.join(strong)}에 1.6배, " if strong else "")
        + f"{'·'.join(weak)}에 0.625배. {t} 타입 포켓몬 {mon_count}마리 목록 포함."
    )

    other_types = " ".join(
        f'<a class="type-chip" href="type-{TYPE_EN[x]}.html">{TYPE_EMOJI[x]} {x}</a>'
        for x in ALL_TYPES if x != t
    )

    return f"""<!DOCTYPE html>
<html lang="ko">
{page_head(title, desc, canonical)}
  <style>{COMMON_CSS}
    h1 {{ font-size: 1.6rem; margin-bottom: 0.5rem; }}
    .lead {{ color: var(--text-dim); margin-bottom: 1.5rem; font-size: 0.95rem; }}
    .chart-card {{ background: var(--card); border: 1px solid var(--card-border); border-radius: 16px; padding: 1.25rem 1.5rem; margin-bottom: 1rem; }}
    .chart-card h2 {{ font-size: 1.05rem; margin-bottom: 0.75rem; display: flex; align-items: center; gap: 0.5rem; }}
    .badge-row {{ display: flex; flex-wrap: wrap; gap: 0.5rem; }}
    .chart-note {{ color: var(--text-dim); font-size: 0.85rem; margin-top: 0.75rem; }}
    .none {{ color: var(--text-dim); font-size: 0.88rem; }}
    .mon-row {{ display: flex; align-items: center; gap: 0.75rem; padding: 0.5rem 0.75rem; border-bottom: 1px solid var(--card-border); }}
    .mon-row:hover {{ background: #1a1a26; text-decoration: none; border-radius: 8px; }}
    .mon-img {{ width: 44px; height: 44px; object-fit: contain; }}
    .mon-name {{ font-weight: 600; color: var(--text); min-width: 90px; }}
    .mon-types {{ display: flex; gap: 0.35rem; flex: 1; }}
    .mon-stats {{ color: var(--text-dim); font-size: 0.85rem; }}
    .type-chips {{ display: flex; flex-wrap: wrap; gap: 0.5rem; margin-top: 0.5rem; }}
    .type-chip {{ padding: 0.35rem 0.8rem; background: #1e1e2e; border: 1px solid var(--card-border); border-radius: 20px; font-size: 0.85rem; color: var(--text-dim); }}
    .type-chip:hover {{ border-color: var(--accent); color: var(--accent); text-decoration: none; }}
    @media (max-width: 600px) {{ h1 {{ font-size: 1.25rem; }} .mon-name {{ min-width: 70px; font-size: 0.9rem; }} .mon-stats {{ display: none; }} }}
  </style>
</head>
<body>
{HEADER_HTML.format(base=BASE_URL)}

  <main>
    <h1>{TYPE_EMOJI[t]} {t} 타입 상성표</h1>
    <p class="lead">포켓몬GO {t} 타입의 공격·방어 상성을 한눈에 확인하세요. Pokémon GO 배율(1.6배 / 0.625배 / 0.39배) 기준입니다.</p>

    <div class="chart-card">
      <h2>⚔️ {t} 타입으로 공격할 때</h2>
      <p style="font-size:0.88rem;color:var(--text-dim);margin-bottom:0.5rem;">효과가 굉장하다 (1.6배)</p>
      <div class="badge-row">{strong_badges}</div>
      <p style="font-size:0.88rem;color:var(--text-dim);margin:0.75rem 0 0.5rem;">효과가 별로다 (0.625배)</p>
      <div class="badge-row">{weak_atk_badges}</div>
      {immune_note}
    </div>

    <div class="chart-card">
      <h2>🛡️ {t} 타입이 방어할 때</h2>
      <p style="font-size:0.88rem;color:var(--text-dim);margin-bottom:0.5rem;">이 타입에 1.6배로 강한 공격</p>
      <div class="badge-row">{weak_badges if weak_badges else '<span class="none">없음</span>'}</div>
      <p style="font-size:0.88rem;color:var(--text-dim);margin:0.75rem 0 0.5rem;">이 타입이 0.625배로 막아내는 공격</p>
      <div class="badge-row">{resist_badges if resist_badges else '<span class="none">없음</span>'}</div>
    </div>

    <div class="section-title">📖 {t} 타입 포켓몬 {mon_count}마리 <span style="font-size:0.8rem;color:var(--text-dim);font-weight:400;">(종합 스펙 순, 상위 40마리)</span></div>
    {mon_rows}

    <div class="section-title">🔗 다른 타입 상성 보기</div>
    <div class="type-chips">{other_types}</div>

    <div class="page-nav">
      <a href="index.html" class="nav-link">&larr; 가이드 홈</a>
      <a href="../pokemon.html" class="nav-link">포켓몬 사전 &rarr;</a>
    </div>
  </main>

{FOOTER_HTML}
</body>
</html>"""


# ----------------------------------------------------------------
# 랭킹 페이지
# ----------------------------------------------------------------
RANKINGS = {
    "total": ("종합 스펙", lambda pk: total_stats(pk), "체력+공격력+방어력 합계"),
    "attack": ("공격력", lambda pk: (pk.get("stats") or {}).get("attack", 0), "공격력 스펙"),
    "defense": ("방어력", lambda pk: (pk.get("stats") or {}).get("defense", 0), "방어력 스펙"),
    "hp": ("체력", lambda pk: (pk.get("stats") or {}).get("stamina", 0), "체력(HP) 스펙"),
}


def build_ranking_page(key: str, pokemon_list: list) -> str:
    label, keyfn, desc_note = RANKINGS[key]
    canonical = f"{BASE_URL}/guide/ranking-{key}.html"
    top = sorted(pokemon_list, key=keyfn, reverse=True)[:100]

    rows = ""
    for i, pk in enumerate(top, 1):
        types_html = " ".join(type_badge(x) for x in pk.get("types") or [])
        img = pk.get("image") or ""
        img_html = f'<img src="{img}" alt="{pk["name"]}" loading="lazy" class="rank-img" />' if img else ""
        rows += (
            f'<a class="rank-row" href="{pokedex_link(pk)}">'
            f'<span class="rank-num">{i}</span>'
            f"{img_html}"
            f'<span class="rank-name">{html_util.escape(pk["name"])}</span>'
            f'<span class="rank-types">{types_html}</span>'
            f'<span class="rank-val">{keyfn(pk)}</span>'
            f"</a>\n"
        )

    title = f"포켓몬 GO {label} TOP 100 — 가장 강한 포켓몬은? | 포케써니"
    desc = (
        f"포켓몬GO {desc_note} 기준 상위 100마리 랭킹. "
        f"1위는 {top[0]['name']}({keyfn(top[0])})입니다. "
        f"타입·스펙 확인 후 포켓몬 사전에서 자세히 보세요."
    )

    return f"""<!DOCTYPE html>
<html lang="ko">
{page_head(title, desc, canonical)}
  <style>{COMMON_CSS}
    h1 {{ font-size: 1.6rem; margin-bottom: 0.5rem; }}
    .lead {{ color: var(--text-dim); margin-bottom: 1.5rem; font-size: 0.95rem; }}
    .rank-row {{ display: flex; align-items: center; gap: 0.75rem; padding: 0.45rem 0.75rem; border-bottom: 1px solid var(--card-border); }}
    .rank-row:hover {{ background: #1a1a26; text-decoration: none; border-radius: 8px; }}
    .rank-num {{ width: 36px; text-align: right; font-weight: 800; color: var(--accent); font-size: 0.95rem; }}
    .rank-img {{ width: 48px; height: 48px; object-fit: contain; }}
    .rank-name {{ font-weight: 600; color: var(--text); min-width: 95px; }}
    .rank-types {{ display: flex; gap: 0.35rem; flex: 1; }}
    .rank-val {{ font-weight: 700; min-width: 50px; text-align: right; }}
    .rank-links {{ display: flex; gap: 0.5rem; flex-wrap: wrap; margin-bottom: 1.5rem; }}
    .rank-links a {{ padding: 0.4rem 0.9rem; background: #1e1e2e; border: 1px solid var(--card-border); border-radius: 20px; font-size: 0.85rem; color: var(--text-dim); }}
    .rank-links a:hover, .rank-links a.active {{ border-color: var(--accent); color: var(--accent); text-decoration: none; }}
    @media (max-width: 600px) {{ h1 {{ font-size: 1.25rem; }} .rank-types .type-badge {{ font-size: 0.72rem; padding: 0.2rem 0.55rem; }} .rank-name {{ min-width: 70px; font-size: 0.9rem; }} }}
  </style>
</head>
<body>
{HEADER_HTML.format(base=BASE_URL)}

  <main>
    <h1>🏆 포켓몬 GO {label} TOP 100</h1>
    <p class="lead">{desc_note} 기준 상위 100마리예요. 포켓몬을 클릭하면 사전 페이지로 이동합니다.</p>

    <div class="rank-links">
      <a href="ranking-total.html"{' class="active"' if key == "total" else ""}>종합</a>
      <a href="ranking-attack.html"{' class="active"' if key == "attack" else ""}>공격력</a>
      <a href="ranking-defense.html"{' class="active"' if key == "defense" else ""}>방어력</a>
      <a href="ranking-hp.html"{' class="active"' if key == "hp" else ""}>체력</a>
    </div>

    {rows}

    <div class="page-nav">
      <a href="index.html" class="nav-link">&larr; 가이드 홈</a>
      <a href="../pokemon.html" class="nav-link">포켓몬 사전 &rarr;</a>
    </div>
  </main>

{FOOTER_HTML}
</body>
</html>"""


# ----------------------------------------------------------------
# 가이드 허브
# ----------------------------------------------------------------
def build_hub(pokemon_by_type: dict) -> str:
    canonical = f"{BASE_URL}/guide/index.html"
    title = "포켓몬 GO 가이드 — 타입 상성표·스펙 랭킹 | 포케써니"
    desc = (
        "포켓몬GO 타입 상성표(18타입, GO 배율 1.6/0.625/0.39 기준)와 "
        "스펙 TOP 100 랭킹을 제공합니다. 레이드·PvP 포켓몬 선택에 도움이 되는 데이터 가이드."
    )

    type_cards = ""
    for t in ALL_TYPES:
        emoji = TYPE_EMOJI[t]
        color = TYPE_COLORS[t]
        count = len(pokemon_by_type.get(t, []))
        type_cards += (
            f'<a class="type-card" href="type-{TYPE_EN[t]}.html" '
            f'style="border-color:{color}44;">'
            f'<span class="type-card__emoji">{emoji}</span>'
            f'<span class="type-card__name" style="color:{color};">{t}</span>'
            f'<span class="type-card__count">{count}마리</span>'
            f"</a>\n"
        )

    return f"""<!DOCTYPE html>
<html lang="ko">
{page_head(title, desc, canonical)}
  <style>{COMMON_CSS}
    h1 {{ font-size: 1.7rem; margin-bottom: 0.5rem; }}
    .lead {{ color: var(--text-dim); margin-bottom: 2rem; font-size: 0.95rem; }}
    .type-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 0.75rem; }}
    .type-card {{ background: var(--card); border: 1px solid var(--card-border); border-radius: 14px; padding: 1rem; display: flex; flex-direction: column; align-items: center; gap: 0.3rem; }}
    .type-card:hover {{ border-color: var(--accent); text-decoration: none; transform: translateY(-2px); }}
    .type-card__emoji {{ font-size: 1.6rem; }}
    .type-card__name {{ font-weight: 800; font-size: 1.05rem; }}
    .type-card__count {{ color: var(--text-dim); font-size: 0.8rem; }}
    .rank-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 0.75rem; }}
    .rank-card {{ background: var(--card); border: 1px solid var(--card-border); border-radius: 14px; padding: 1.1rem; }}
    .rank-card:hover {{ border-color: var(--accent); text-decoration: none; }}
    .rank-card__title {{ font-weight: 700; font-size: 1rem; margin-bottom: 0.3rem; }}
    .rank-card__desc {{ color: var(--text-dim); font-size: 0.83rem; }}
  </style>
</head>
<body>
{HEADER_HTML.format(base=BASE_URL)}

  <main>
    <h1>📚 포켓몬 GO 가이드</h1>
    <p class="lead">레이드·PvP에 도움이 되는 데이터 가이드 모음. Pokémon GO 공식 타입 배율(1.6배 / 0.625배 / 0.39배) 기준으로 작성했습니다.</p>

    <div class="section-title">⚔️ 타입 상성표 (18타입)</div>
    <div class="type-grid">
      {type_cards}
    </div>

    <div class="section-title">🏆 스펙 랭킹 TOP 100</div>
    <div class="rank-grid">
      <a class="rank-card" href="ranking-total.html">
        <div class="rank-card__title">💪 종합 스펙</div>
        <div class="rank-card__desc">체력+공격력+방어력 합계 기준</div>
      </a>
      <a class="rank-card" href="ranking-attack.html">
        <div class="rank-card__title">⚔️ 공격력</div>
        <div class="rank-card__desc">어택 스펙 기준</div>
      </a>
      <a class="rank-card" href="ranking-defense.html">
        <div class="rank-card__title">🛡️ 방어력</div>
        <div class="rank-card__desc">디펜스 스펙 기준</div>
      </a>
      <a class="rank-card" href="ranking-hp.html">
        <div class="rank-card__title">❤️ 체력</div>
        <div class="rank-card__desc">HP(스테미나) 스펙 기준</div>
      </a>
    </div>

    <div class="page-nav">
      <a href="../index.html" class="nav-link">&larr; 홈</a>
      <a href="../pokemon.html" class="nav-link">포켓몬 사전 &rarr;</a>
    </div>
  </main>

{FOOTER_HTML}
</body>
</html>"""


# ----------------------------------------------------------------
# 메인
# ----------------------------------------------------------------
def main() -> None:
    with open(DATA_FILE, encoding="utf-8") as f:
        data = json.load(f)

    pokemon_list = data["all"]

    # 타입별 포켓몬 분류
    pokemon_by_type: dict[str, list] = {t: [] for t in ALL_TYPES}
    for pk in pokemon_list:
        for t in pk.get("types") or []:
            if t in pokemon_by_type:
                pokemon_by_type[t].append(pk)

    os.makedirs(OUT_DIR, exist_ok=True)

    generated = 0

    # 가이드 허브
    with open(os.path.join(OUT_DIR, "index.html"), "w", encoding="utf-8") as f:
        f.write(build_hub(pokemon_by_type))
    generated += 1

    # 타입 페이지 18개
    for t in ALL_TYPES:
        with open(os.path.join(OUT_DIR, f"type-{TYPE_EN[t]}.html"), "w", encoding="utf-8") as f:
            f.write(build_type_page(t, pokemon_by_type))
        generated += 1

    # 랭킹 페이지 4개
    for key in RANKINGS:
        with open(os.path.join(OUT_DIR, f"ranking-{key}.html"), "w", encoding="utf-8") as f:
            f.write(build_ranking_page(key, pokemon_list))
        generated += 1

    print(f"✅ Generated {generated} guide pages in guide/")
    print("   index.html + 18 type pages + 4 ranking pages")


if __name__ == "__main__":
    main()