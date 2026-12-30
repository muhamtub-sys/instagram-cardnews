"""
카드뉴스 디자인 v2 (미리보기용)
- 참고: social-media-skills/instagram-carousel-skill 의 디자인 규칙(MIT)
  · 본문 최소 40px, 제목 2~3줄, 모든 장 같은 높이에서 글 시작
  · 페이지 번호·화살표는 표지에만, 강조색은 한 장에 1~3단어만
- 참고: sergebulaev/instagram-skills ig-carousel-planner 의 구성 규칙(MIT)
  · 1장 = 넘겨보게 만드는 한 줄(훅), 2장도 따로 봐도 통하게, 마지막 = 저장할 요약 + 한 가지 부탁
- 브랜드 색(남색 + 노랑)은 그대로 유지
텍스트 안의 *단어* 는 노란 강조색으로 그림.
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONT_PATH = HERE / "fonts" / "NotoSansKR.ttf"
W, H = 1080, 1350
BG, BG2 = (15, 23, 42), (24, 34, 56)
FG, SUB, ACCENT, PANEL, LINE = (248, 250, 252), (160, 174, 192), (250, 204, 21), (34, 46, 70), (51, 65, 85)
MX = 88                    # 좌우 여백
TOP = 300                  # 본문 시작 높이(모든 장 동일)
BOTTOM = H - 150           # 출처 위 한계

_cache = {}


def font(size, weight="Regular"):
    key = (size, weight)
    if key not in _cache:
        f = ImageFont.truetype(str(FONT_PATH), size)
        f.set_variation_by_name(weight)
        _cache[key] = f
    return _cache[key]


def parse(text):
    """'*강조*' 표시를 떼고, 강조 글자 위치 집합을 돌려줌."""
    plain, hot, on = [], set(), False
    for ch in text:
        if ch == "*":
            on = not on
            continue
        if on:
            hot.add(len(plain))
        plain.append(ch)
    return "".join(plain), hot


def wrap_idx(d, text, f, max_w):
    """띄어쓰기 단위 줄바꿈. (시작, 끝) 글자 위치 목록."""
    lines, i, n = [], 0, len(text)
    while i < n:
        while i < n and text[i] == " ":
            i += 1
        if i >= n:
            break
        j, last_space = i, -1
        while j < n and d.textlength(text[i:j + 1], font=f) <= max_w:
            if text[j] == " ":
                last_space = j
            j += 1
        if j < n and last_space > i:
            j = last_space
        lines.append((i, j))
        i = j
    return lines


def rich(d, xy, text, f, max_w, color=FG, lh=1.3, max_lines=None):
    """강조색이 섞인 문단을 그리고, 다음 y 를 돌려줌."""
    plain, hot = parse(text)
    x0, y = xy
    lines = wrap_idx(d, plain, f, max_w)
    if max_lines:
        lines = lines[:max_lines]
    for a, b in lines:
        x = x0
        k = a
        while k < b:
            e = k
            while e < b and ((e in hot) == (k in hot)):
                e += 1
            seg = plain[k:e]
            d.text((x, y), seg, font=f, fill=ACCENT if k in hot else color)
            x += d.textlength(seg, font=f)
            k = e
        y += int(f.size * lh)
    return y


def fit(d, text, weight, sizes, max_w, max_lines):
    plain, _ = parse(text)
    for s in sizes:
        if len(wrap_idx(d, plain, font(s, weight), max_w)) <= max_lines:
            return font(s, weight)
    return font(sizes[-1], weight)


def base(brand):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(BG[i] * (1 - t) + BG2[i] * t) for i in range(3)))
    # 작은 브랜드 머리표(모든 장에 반복되는 유일한 요소)
    d.ellipse([MX, 100, MX + 44, 144], fill=ACCENT)
    d.text((MX + 22, 122), "이", font=font(24, "Black"), fill=BG, anchor="mm")
    d.text((MX + 60, 122), brand, font=font(28, "Bold"), fill=FG, anchor="lm")
    return img, d


def footer(d, text):
    d.text((MX, H - 112), text, font=font(26, "Medium"), fill=SUB)


def cover(data, brand, handle, kicker):
    img, d = base(brand)
    y = 250
    d.text((MX, y), kicker, font=font(40, "Bold"), fill=ACCENT)
    y += 80
    hf = fit(d, data["hook"], "Black", (128, 116, 104, 96), W - 2 * MX, 2)
    if len(wrap_idx(d, parse(data["hook"])[0], hf, W - 2 * MX)) > 2:
        hf = font(96, "Black")
    y = rich(d, (MX, y), data["hook"], hf, W - 2 * MX, lh=1.22) + 24
    y = rich(d, (MX, y), data["cover_sub"], font(42), W - 2 * MX, color=SUB, lh=1.4) + 56
    d.line([(MX, y), (W - MX, y)], fill=LINE, width=2)
    y += 36
    lf = font(36, "Medium")
    for i, it in enumerate(data["issues"]):
        plain, _ = parse(it["headline"])
        line = plain
        while d.textlength(line, font=lf) > W - 2 * MX - 70:
            line = line[:-1]
        if line != plain:          # 글자 중간이 아니라 단어 단위로 자르고 … 표시
            line = line.rsplit(" ", 1)[0].rstrip("…,·") + "…"
        d.text((MX, y), f"{i + 1:02d}", font=font(36, "Black"), fill=ACCENT)
        d.text((MX + 70, y), line, font=lf, fill=FG)
        y += 56
    d.text((W - MX, H - 112), "넘겨보기  →", font=font(30, "Bold"), fill=SUB, anchor="ra")
    d.text((MX, H - 112), handle, font=font(26, "Medium"), fill=SUB)
    return img


PRESETS = (  # 번호, 제목 크기들, 숫자, 본문
    dict(num=120, head=(84, 76), stat=104, body=42, gap=40),
    dict(num=104, head=(76, 68), stat=92, body=40, gap=32),
    dict(num=92, head=(68, 60), stat=80, body=40, gap=24),
)


def issue(it, n):
    for i, ps in enumerate(PRESETS):
        img, ok = _issue(it, n, ps)
        if ok or i == len(PRESETS) - 1:
            return img


def _issue(it, n, ps):
    """글이 넘치면 False -> 한 단계 작은 크기로 다시 그림(본문은 40px 아래로 안 줄임)."""
    img, d = base(it["_brand"])
    y = 200
    d.text((MX, y), f"{n:02d}", font=font(ps["num"], "Black"), fill=ACCENT)
    d.text((MX + int(ps["num"] * 1.4), y + int(ps["num"] * 0.32)), it["category"],
           font=font(34, "Bold"), fill=SUB)
    y += int(ps["num"] * 1.4)
    hf = fit(d, it["headline"], "Black", ps["head"], W - 2 * MX, 3)
    y = rich(d, (MX, y), it["headline"], hf, W - 2 * MX, lh=1.28) + ps["gap"]

    if it.get("stat"):                      # 핵심 숫자 하나를 크게
        sf = fit(d, it["stat"], "Black", (ps["stat"], ps["stat"] - 12), W - 2 * MX - 80, 1)
        bh = int(sf.size * 1.25) + 100
        d.rounded_rectangle([MX, y, W - MX, y + bh], radius=28, fill=PANEL)
        d.text((MX + 40, y + 28), it["stat"], font=sf, fill=ACCENT)
        d.text((MX + 40, y + 40 + int(sf.size * 1.25)), it.get("stat_label", ""),
               font=font(32, "Medium"), fill=SUB)
        y += bh + ps["gap"]

    pf = font(ps["body"])
    for p in it["points"][:3]:
        d.ellipse([MX + 2, y + int(ps["body"] * 0.55) - 8, MX + 18, y + int(ps["body"] * 0.55) + 8], fill=ACCENT)
        y = rich(d, (MX + 44, y), p, pf, W - 2 * MX - 44, lh=1.42) + 18

    if it.get("check"):                     # '체크'는 아래쪽에 고정
        cf = font(36, "Bold")
        plain, _ = parse(it["check"])
        lines = wrap_idx(d, plain, cf, W - 2 * MX - 170)[:2]
        bh = len(lines) * int(36 * 1.4) + 52
        by = max(y + 16, BOTTOM - bh - 16)
        y = by + bh
        d.rounded_rectangle([MX, by, W - MX, by + bh], radius=24, outline=ACCENT, width=3)
        d.text((MX + 36, by + 26), "체크", font=font(34, "Black"), fill=ACCENT)
        rich(d, (MX + 140, by + 26), it["check"], cf, W - 2 * MX - 170, lh=1.4, max_lines=2)
    footer(d, f"출처: {it['sources']}")
    return img, y <= BOTTOM - 10


def summary(data, brand):
    """저장용 한 장 요약 (마지막 직전 장)."""
    img, d = base(brand)
    y = TOP - 80
    d.text((MX, y), "저장용 요약", font=font(40, "Bold"), fill=ACCENT)
    y += 70
    y = rich(d, (MX, y), data.get("summary_title", "오늘 챙길 *5가지*"), font(92, "Black"),
             W - 2 * MX, lh=1.2) + 50
    for it in data["issues"]:
        d.rounded_rectangle([MX, y + 8, MX + 40, y + 48], radius=8, outline=ACCENT, width=4)
        plain, _ = parse(it["short"] if it.get("short") else it["headline"])
        y = rich(d, (MX + 64, y), plain, font(44, "Bold"), W - 2 * MX - 64, lh=1.3, max_lines=1)
        y = rich(d, (MX + 64, y), parse(it["check"])[0], font(34), W - 2 * MX - 64,
                 color=SUB, lh=1.35, max_lines=2) + 30
    return img


def ending(brand, handle):
    img, d = base(brand)
    y = 440
    y = rich(d, (MX, y), "이 카드, 필요한 사람에게 *보내주세요*", font(96, "Black"), W - 2 * MX, lh=1.22) + 40
    y = rich(d, (MX, y), "매일 저녁, 꼭 알아야 할 이슈만 한 번에 정리해 드려요.", font(42), W - 2 * MX,
             color=SUB, lh=1.4) + 70
    bf = font(40, "Bold")
    tw = d.textlength(f"팔로우 {handle}", font=bf)
    d.rounded_rectangle([MX, y, MX + tw + 96, y + 100], radius=50, fill=ACCENT)
    d.text((MX + 48, y + 50), f"팔로우 {handle}", font=bf, fill=BG, anchor="lm")
    footer(d, "각 언론사 보도를 바탕으로 요약했습니다.")
    return img


def render(data, outdir, brand="이슈 한 장", handle="@issue_onecard", kicker=""):
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    for it in data["issues"]:
        it["_brand"] = brand
    cards = [cover(data, brand, handle, kicker)]
    cards += [issue(it, i + 1) for i, it in enumerate(data["issues"])]
    cards += [summary(data, brand), ending(brand, handle)]
    paths = []
    for i, c in enumerate(cards, 1):
        p = outdir / f"{i:02d}.jpg"
        c.save(p, "JPEG", quality=92)
        paths.append(p)
    return paths


# 12/30 실제 게시물 내용(카드에 있던 사실만)으로 만든 미리보기 데이터
PREVIEW = {
    "hook": "직장인 세금, *19년 만에* 손본다",
    "cover_sub": "오늘 꼭 알아야 할 이슈 5가지를 한 장씩 정리했어요",
    "summary_title": "오늘 챙길 *5가지*",
    "issues": [
        {"category": "경제 · 세금", "headline": "소득세 과표 조정 추진, 직장인 *세 부담 줄어든다*",
         "short": "소득세 과표 조정 추진",
         "stat": "약 20만 원", "stat_label": "연봉 5,000만 원 기준 감세 효과(검토안)",
         "points": ["19년 만에 소득세 과세표준 구간 조정 추진", "식대 비과세 한도 5만 원 인상 안건도 포함"],
         "check": "앞으로 나올 세법 개정안과 비과세 항목 변경을 확인하세요", "sources": "한국경제, MBC 뉴스"},
        {"category": "사회 · 복지", "headline": "노인 *113만 명* '통합돌봄' 지원 확대",
         "short": "노인 통합돌봄 지원 확대",
         "stat": "113만 명", "stat_label": "통합돌봄 지원 대상 노인",
         "points": ["2030년까지 살던 집에서 의료·요양·돌봄 서비스 제공",
                    "재택임종 시범사업, 치매 돌봄 배우자 지원 포함"],
         "check": "본인이나 부모님이 지자체 통합돌봄 신청 대상인지 확인하세요",
         "sources": "이투데이, 대한민국 정책브리핑"},
        {"category": "IT · 보안", "headline": "콜센터 해킹에 식품·유통가 *개인정보 유출*",
         "short": "식품·유통가 개인정보 유출",
         "stat": "2만 4천 건", "stat_label": "위탁 콜센터에서 유출된 개인정보",
         "points": ["오뚜기·매일유업·동원F&B·팔도 등 유통업계 피해",
                    "고객 전화번호 등 유출 여부 확인 및 보안 조치 진행"],
         "check": "해당 식품·유통사 고객이라면 2차 스미싱 문자를 조심하세요",
         "sources": "연합뉴스TV, 전자신문"},
        {"category": "경제 · 기업", "headline": "담합 조사 시작 뒤 자진 신고하면 *감면 줄어든다*",
         "short": "담합 자진 신고 감면 축소",
         "stat": "75%만 감경", "stat_label": "공정위 조사 착수 뒤 자진 신고할 때 과징금",
         "points": ["조사 전 자진 신고 때만 과징금 전액 면제 유지",
                    "담합 은폐를 막고 빠른 자발 신고를 유도하려는 취지"],
         "check": "공정위의 담합 자진 신고 감면 개정안을 확인하세요", "sources": "SBS 뉴스"},
        {"category": "문화 · 스포츠", "headline": "김연경, 여성 운동선수 *최초* 연예대상",
         "short": "김연경, 연예대상 수상",
         "points": ["예능 프로그램 활약으로 2026 MBC 연예대상 최고 영예",
                    "여성 운동선수 출신 최초 대상 수상 기록",
                    "선수와 방송인 영역 모두에서 대중적 성과 인정"],
         "check": "수상 방송 다시보기에서 주요 장면을 확인해 보세요", "sources": "연합뉴스"},
    ],
}

if __name__ == "__main__":
    import sys
    out = Path(sys.argv[1] if len(sys.argv) > 1 else HERE / "preview" / "v2")
    for p in render(PREVIEW, out, kicker="12.30 저녁 이슈 5"):
        print(p)
