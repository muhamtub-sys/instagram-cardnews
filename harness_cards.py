"""
card-news-harness(github.com/greeun/card-news-harness, MIT) 방식으로 '이슈 한 장' 카드를 만든다.
- 아키타입: cover / stat(숫자 있는 이슈) / story(숫자 없는 이슈) / list(저장용 요약) / cta
- 스타일: harness/assets/base.css + Pretendard(OFL) 그대로, 브랜드 색만 남색+노랑으로
- 렌더: harness/scripts/render.mjs (Node + Playwright Chromium) -> PNG -> 인스타 API용 JPEG
- 글자수 상한은 harness references/korean-typography.md 기준 (표지 22자, 제목 28자, 숫자 4글자+단위 …)
텍스트의 *강조* 는 .kw(키워드 색), ==형광펜== 은 .hl 로 바뀜.
"""
import html
import json
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
HARNESS = HERE / "harness"

BRAND = {  # brand.json 에 해당
    "BG": "#0F172A", "INK": "#F8FAFC", "ACCENT": "#FACC15", "ACCENT2": "#EAB308", "POINT": "#F87171",
    "INK_SOFT": "#A3B1C6", "LINE": "#334155", "HL": "rgba(250,204,21,.35)",
}


def md(text):
    t = html.escape(text)
    t = re.sub(r"\*(.+?)\*", r'<span class="kw">\1</span>', t)
    t = re.sub(r"==(.+?)==", r'<span class="hl">\1</span>', t)
    return t.replace("\n", "<br>")


def page(body, extra_css="", card_cls="card bg-glow"):
    b = BRAND
    return f"""<!doctype html><html lang="ko"><head><meta charset="utf-8">
<link rel="stylesheet" href="../base.css">
<style>
  .card {{ --bg:{b['BG']}; --ink:{b['INK']}; --ink-soft:{b['INK_SOFT']}; --accent:{b['ACCENT']};
          --accent-2:{b['ACCENT2']}; --point:{b['POINT']}; --line:{b['LINE']}; --hl:{b['HL']}; }}
  .index-badge, .swipe-cue .arrow {{ color: var(--bg); }}
  .brand-row {{ display:flex; align-items:center; gap:14px; }}
  .brand-row .logo {{ width:40px; height:40px; border-radius:50%; background:var(--accent); color:var(--bg);
                      display:flex; align-items:center; justify-content:center; font-weight:900; font-size:22px; }}
  .src {{ position:absolute; bottom:var(--safe); right:var(--safe); max-width:560px; text-align:right;
          font-weight:500; font-size:26px; color:var(--ink-soft); }}
  {extra_css}
</style></head><body><div class="{card_cls}">{body}</div></body></html>"""


def brand_row(handle):
    return f'<div class="brand-row"><span class="logo">이</span>{html.escape(handle)}</div>'


def indicator(i, total):
    return f'<div class="page-indicator"><b>{i}</b>/{total}</div>'


def cover(d, handle):
    items = "".join(f'<li><b>{n:02d}</b>{md(it["short"])}</li>' for n, it in enumerate(d["issues"], 1))
    css = """
  .cover-safe { justify-content:center; }
  .accent-bar { width:132px; height:14px; background:var(--accent); border-radius:8px; }
  .cover-sub { margin-top:32px; }
  .toc { margin-top:56px; padding-top:40px; border-top:3px solid var(--line); list-style:none;
         display:flex; flex-direction:column; gap:18px; }
  .toc li { font-weight:600; font-size:38px; color:var(--ink); display:flex; gap:28px; word-break:keep-all; }
  .toc b { color:var(--accent); font-weight:800; }"""
    body = f"""<div class="safe cover-safe">
  <div class="accent-bar"></div>
  <div class="kicker" style="margin-top:36px">{md(d['kicker'])}</div>
  <h1 class="headline big">{md(d['hook'])}</h1>
  <p class="body cover-sub">{md(d['cover_sub'])}</p>
  <ul class="toc">{items}</ul>
</div>{brand_row(handle)}
<div class="swipe-cue">넘겨보기 <span class="arrow">→</span></div>"""
    return page(body, css)


def stat(it, i, total, handle):
    """stat 아키타입 + 뉴스용 '체크' 줄."""
    css = """
  .stat-safe { justify-content:center; }
  .stat-fig { display:flex; align-items:baseline; gap:12px; margin:8px 0 0; }
  .stat-fig .figure { font-size:230px; }
  .stat-fig .unit { font-size:92px; font-weight:800; color:var(--ink); }
  .stat-meaning { margin-top:28px; font-weight:800; font-size:62px; line-height:1.28;
                  letter-spacing:-0.02em; word-break:keep-all; }
  .stat-body { margin-top:28px; }
  .check { margin-top:44px; padding:28px 36px; border-radius:24px; border:3px solid var(--accent);
           font-weight:700; font-size:38px; line-height:1.45; word-break:keep-all; }
  .check::before { content:"체크"; color:var(--accent); font-weight:900; margin-right:20px; }"""
    body = f"""{indicator(i, total)}<div class="safe stat-safe">
  <div class="kicker">{md(it['category'])}</div>
  <div class="stat-fig"><span class="figure">{md(it['figure'])}</span><span class="figure unit">{md(it['unit'])}</span></div>
  <p class="stat-meaning">{md(it['meaning'])}</p>
  <p class="body stat-body">{md(it['body'])}</p>
  <p class="check">{md(it['check'])}</p>
</div>{brand_row(handle)}<div class="src">출처 {html.escape(it['sources'])}</div>"""
    return page(body, css)


def story(it, i, total, handle):
    css = """
  .story-safe { justify-content:center; }
  .story-lead { font-weight:600; font-size:42px; color:var(--ink-soft); line-height:1.5; word-break:keep-all; }
  .story-head { margin-top:40px; font-weight:800; font-size:84px; line-height:1.26; letter-spacing:-0.02em; word-break:keep-all; }
  .story-turn { margin-top:52px; font-weight:700; font-size:46px; color:var(--accent); line-height:1.45; word-break:keep-all; }
  .check { margin-top:56px; padding:28px 36px; border-radius:24px; border:3px solid var(--accent);
           font-weight:700; font-size:38px; line-height:1.45; word-break:keep-all; }
  .check::before { content:"체크"; color:var(--accent); font-weight:900; margin-right:20px; }"""
    body = f"""{indicator(i, total)}<div class="safe story-safe">
  <div class="kicker">{md(it['category'])}</div>
  <p class="story-lead">{md(it['leadin'])}</p>
  <h2 class="story-head">{md(it['headline'])}</h2>
  <p class="story-turn">{md(it['turn'])}</p>
  <p class="check">{md(it['check'])}</p>
</div>{brand_row(handle)}<div class="src">출처 {html.escape(it['sources'])}</div>"""
    return page(body, css)


def summary(d, i, total, handle):
    rows = "".join(
        f'<li><span class="box"></span><div><b>{md(it["short"])}</b><p>{md(it["check"])}</p></div></li>'
        for it in d["issues"])
    css = """
  .sum-safe { justify-content:center; }
  .sum { margin-top:48px; list-style:none; display:flex; flex-direction:column; gap:30px; }
  .sum li { display:flex; gap:28px; align-items:flex-start; }
  .sum .box { flex:0 0 auto; width:44px; height:44px; margin-top:6px; border:4px solid var(--accent); border-radius:10px; }
  .sum b { font-weight:800; font-size:44px; line-height:1.3; word-break:keep-all; }
  .sum p { margin-top:6px; font-weight:500; font-size:32px; line-height:1.45; color:var(--ink-soft); word-break:keep-all; }"""
    body = f"""{indicator(i, total)}<div class="safe sum-safe">
  <div class="kicker">저장용 요약</div>
  <h2 class="headline">{md(d['summary_title'])}</h2>
  <ul class="sum">{rows}</ul>
</div>{brand_row(handle)}"""
    return page(body, css)


def cta(d, i, total, handle):
    pills = "".join(f'<div class="cta-pill"><span class="ico">{ico}</span>{md(t)}</div>'
                    for ico, t in zip(("🔖", "📤", "＋"), d["cta"]))
    css = """
  .cta-safe { justify-content:center; }
  .cta-head { font-weight:800; font-size:84px; line-height:1.2; letter-spacing:-0.02em; word-break:keep-all; }
  .cta-actions { margin-top:56px; display:flex; flex-direction:column; gap:26px; }
  .cta-pill { display:flex; align-items:center; gap:24px; padding:30px 40px; border-radius:24px;
              background:color-mix(in srgb, var(--accent) 8%, var(--bg));
              border:2px solid color-mix(in srgb, var(--accent) 28%, transparent);
              font-weight:700; font-size:42px; color:var(--ink); word-break:keep-all; }
  .cta-pill .ico { width:64px; height:64px; border-radius:16px; background:var(--accent); color:var(--bg);
                   flex:0 0 auto; display:flex; align-items:center; justify-content:center; font-size:34px; }
  .cta-source { margin-top:52px; font-weight:500; font-size:30px; color:var(--ink-soft); }"""
    body = f"""{indicator(i, total)}<div class="safe cta-safe">
  <h2 class="cta-head">{md(d['cta_head'])}</h2>
  <div class="cta-actions">{pills}</div>
  <p class="cta-source">각 언론사 보도를 바탕으로 요약했습니다.</p>
</div>{brand_row(handle)}"""
    return page(body, css)


def build(d, workdir, handle="@issue_onecard"):
    workdir = Path(workdir)
    cards_dir, png_dir = workdir / "cards", workdir / "out"
    cards_dir.mkdir(parents=True, exist_ok=True)
    total = len(d["issues"]) + 3
    pages = [cover(d, handle)]
    for n, it in enumerate(d["issues"], 2):
        pages.append(stat(it, n, total, handle) if it.get("figure") else story(it, n, total, handle))
    pages += [summary(d, total - 1, total, handle), cta(d, total, total, handle)]
    for n, p in enumerate(pages, 1):
        (cards_dir / f"card-{n:02d}.html").write_text(p, encoding="utf-8")
    subprocess.run(["node", str(HARNESS / "scripts" / "render.mjs"), "--in", str(cards_dir),
                    "--out", str(png_dir), "--assets", str(HARNESS / "assets")], check=True)
    jpgs = []
    for n in range(1, total + 1):     # 인스타 API 는 JPEG 만 받음
        j = workdir / f"{n:02d}.jpg"
        Image.open(png_dir / f"card-{n:02d}.png").convert("RGB").save(j, "JPEG", quality=92)
        jpgs.append(j)
    return jpgs


# 12/30 실제 게시물의 사실만으로 채운 미리보기 데이터 (Gemini 가 이 모양 JSON 을 만들게 될 부분)
PREVIEW = {
    "kicker": "12.30 저녁 이슈 5",
    "hook": "직장인 세금,\n*19년 만에* 손본다",
    "cover_sub": "오늘 꼭 알아야 할 이슈 5가지",
    "summary_title": "오늘 챙길 *5가지*",
    "cta_head": "필요한 사람에게\n*보내주세요*",
    "cta": ["저장해 두고 하나씩 확인", "가족·동료에게 공유하기", "팔로우하고 매일 저녁 받아보기"],
    "issues": [
        {"category": "01 · 경제/세금", "short": "소득세 과표 조정 추진",
         "figure": "20만", "unit": "원", "meaning": "연봉 5천만 원 직장인\n*세 부담 줄어든다*",
         "body": "19년 만에 과세표준 구간 조정을 추진해요. 식대 비과세 한도 5만 원 인상도 검토돼요.",
         "check": "세법 개정안 발표를 확인하세요", "sources": "한국경제, MBC"},
        {"category": "02 · 사회/복지", "short": "노인 통합돌봄 지원 확대",
         "figure": "113만", "unit": "명", "meaning": "노인 *통합돌봄* 지원 확대",
         "body": "2030년까지 살던 집에서 의료·요양·돌봄을 받도록 해요. 재택임종 시범사업도 포함돼요.",
         "check": "부모님이 신청 대상인지 지자체에 확인하세요", "sources": "이투데이, 정책브리핑"},
        {"category": "03 · IT/보안", "short": "콜센터 해킹, 개인정보 유출",
         "figure": "2.4만", "unit": "건", "meaning": "콜센터 해킹으로\n*개인정보 유출*",
         "body": "오뚜기·매일유업·동원F&B·팔도 등 식품·유통업계가 위탁한 콜센터가 뚫렸어요.",
         "check": "해당 업체 고객은 스미싱 문자를 조심하세요", "sources": "연합뉴스TV, 전자신문"},
        {"category": "04 · 경제/기업", "short": "담합 자진 신고 감면 축소",
         "figure": "75", "unit": "%", "meaning": "조사 뒤 자진 신고하면\n과징금 *75%만* 감경",
         "body": "조사 시작 전에 신고해야 지금처럼 전액 면제돼요. 빠른 자진 신고를 유도하려는 취지예요.",
         "check": "공정위 개정안 내용을 확인하세요", "sources": "SBS"},
        {"category": "05 · 문화/스포츠", "short": "김연경, 연예대상 수상",
         "leadin": "예능 활약으로 2026 MBC 연예대상", "headline": "김연경,\n여성 운동선수 *최초* 대상",
         "turn": "선수와 방송인, 두 영역에서 모두 인정받았어요",
         "check": "다시보기로 수상 장면을 확인해 보세요", "sources": "연합뉴스"},
    ],
}

if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else HERE / "preview" / "harness")
    for p in build(PREVIEW, out):
        print(p)
