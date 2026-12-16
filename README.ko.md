<p align="center"><img src="assets/hero.ko.png" alt="DOM은 괜찮다고 하지만 스크린샷에서는 사진 밑에 깔려 있어요. 심어 둔 결함 160개 중 160개 검출, 깨끗한 페이지 오탐 0/40." width="100%"></p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-191919?style=flat-square" alt="MIT"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-338ced?style=flat-square" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/tests-15_passing-00a888?style=flat-square" alt="테스트 15개 통과">
  <img src="https://img.shields.io/badge/measured-160%2F160_planted_%C2%B7_0%2F40_false_alarms-d28e05?style=flat-square" alt="측정 결과">
</p>

<h1 align="center">🔍 심어 둔 글자 결함 160개를 전부 잡았고<br>깨끗한 페이지 40장에서 오탐은 0건이에요.</h1>

<h3 align="center">브라우저가 실제로 그린 결과를 보고 판단하는 Playwright 감사 도구예요. 이미지에 가려진 글자, 실제 픽셀 기준 대비, 잘린 글자, 글자끼리 겹침을 찾아요.<br>결함을 심은 합성 페이지에서 DOM만 보는 검사와 비교해 측정했어요.</h3>

<br>

<table align="center"><tr>
<td align="center" width="33%"><h2>🎨 40/40 vs 10/40</h2><b>대비 부족 페이지 검출</b><br><sub>render-text-audit vs axe 방식 DOM 검사 (나머지 30장은 판단 보류)</sub></td>
<td align="center" width="33%"><h2>🖼️ 0 vs 5</h2><b>글자 위 투명 PNG에서의 오탐</b><br><sub>픽셀 비교 vs z-순서만 보기, 깨끗한 페이지 40장</sub></td>
<td align="center" width="33%"><h2>⏱️ 69 ms</h2><b>페이지당 중앙값</b><br><sub>800x450, Chromium, p95 135 ms</sub></td>
</tr></table>

<p align="center"><a href="#-설치">🚀 설치</a> · <a href="#-결과">📊 결과</a> · <a href="#%EF%B8%8F-동작-방식">⚙️ 동작 방식</a> · <a href="#%EF%B8%8F-한계">⚠️ 한계</a> · <a href="README.md">🇺🇸 English</a></p>

<p align="center"><img src="assets/results.ko.png" alt="검사별 검출 결과" width="100%"></p>

> [!NOTE]
> 페이지가 합성이고 결함도 뚜렷하게 심었기 때문에 160/160은 실제 환경의 재현율이 아니라 동작 확인 수치예요. 비교 대상과 오탐 수가 핵심이에요. [한계](#%EF%B8%8F-한계)를 봐 주세요.

<p align="center"><img src="assets/demo.gif" alt="가상의 야시장 포스터에서 문제 네 개가 하나씩 표시되는 모습" width="88%"></p>

## 🙋 처음이라면

템플릿으로 포스터, 슬라이드, SNS 카드, 이메일을 만들다 보면 눈으로 봐야만 아는 방식으로 제목이 안 읽히는 일이 생겨요. 연한 사진 위의 연한 글씨, 스티커 밑에 가려진 글씨, 가장자리 밖으로 밀려난 글씨, 서로 겹쳐 찍힌 두 줄이에요. 페이지의 코드만 읽는 프로그램은 이걸 못 봐요. 코드는 멀쩡해 보이기 때문이에요. `render-text-audit`은 진짜 브라우저에서 페이지를 열고 화면을 캡처해서 실제로 그려진 것을 검사하고, 문제 둘레에 윤곽선을 그려 줘요. 디자인을 자동으로 많이 만들면서 각각을 로봇이 보게 하고 싶은 사람에게 맞아요. 대표 숫자 "160개 중 160개 적발, 오경보 0"은 일부러 문제를 심은 페이지 160개를 시험했더니 전부 찾았고, 깨끗한 페이지 40개는 하나도 잘못 걸지 않았다는 뜻이에요. 그 아래 안내는 솔직해요. 시험 페이지가 쉬워서, 검사가 작동한다는 증명일 뿐 실제 페이지가 완벽한 점수를 받는다는 뜻은 아니에요.

### 📖 용어 풀이

- **Playwright / Chromium / 헤드리스**: 보지 않아도 코드로 진짜 웹 브라우저(Chromium)를 조종하는 도구예요.
- **DOM**: 브라우저가 메모리에 갖고 있는 페이지의 구조예요. 글, 이미지, 스타일은 있지만 최종 그림은 아니에요.
- **DOM 전용 검사 / axe 같은**: 그림이 아니라 페이지의 코드를 읽는 검사예요. "axe"는 유명한 접근성 검사 도구이고, "axe 같은"은 그 동작을 흉내 낸 작은 스크립트예요.
- **렌더 / 그려진 픽셀**: 브라우저가 화면에 실제로 점 하나하나 그린 것이에요.
- **z-order(쌓임 순서)**: 어느 요소가 어느 요소 위에 그려지는지예요. 쌓인 종이와 같아요.
- **가려짐(occluded)**: 글 위에 이미지가 놓여서 글이 안 보이는 상태예요.
- **낮은 대비 / WCAG 비율 / 4.5:1**: 글씨 색과 배경 색이 얼마나 다른지예요. WCAG는 접근성 표준이고, 보통 글씨는 비율이 4.5 대 1 이상(큰 글씨는 3 대 1)이어야 읽기 쉬워요.
- **잘림(clipped)**: 보이는 영역(뷰포트) 밖으로 삐져나와서 잘려 나간 것이에요.
- **뷰포트**: 페이지에서 보이는 영역이에요. 여기서는 포스터나 카드의 크기예요.
- **글자 겹침 / 잉크 띠**: 서로 다른 두 줄의 글이 겹쳐 찍힌 것이에요. 잉크 띠는 글 줄에서 글자가 실제로 있는 가운데 부분이에요.
- **글리프**: 그려진 글자 하나의 모양이에요.
- **줄 상자 / 경계 상자**: 글 한 줄을 둘러싼 직사각형이에요.
- **불투명도 / 투명 PNG**: 얼마나 비쳐 보이는지, 그리고 모서리에 색이 없어서 뒤가 비쳐 보이는 PNG 그림이에요.
- **CSS / `background-image` / `<img>`**: 웹 페이지의 스타일 언어, 배경으로 깐 그림, 페이지에 놓은 그림이에요.
- **섀도 DOM / iframe / canvas**: 이 도구가 안을 들여다볼 수 없는 웹 페이지 부분이에요.
- **오경보 / 재현율 / 심은 결함**: 깨끗한 페이지를 잘못 걸러 낸 것, 진짜 문제 중 찾은 비율, 시험하려고 일부러 넣은 문제예요.
- **중앙값 / p95 / ms**: 가운데 시간, 페이지의 95%가 그보다 빠른 시간, 1000분의 1초예요.
- **시드(seed)**: "무작위" 시험 페이지를 매번 똑같게 만드는 숫자예요.
- **종료 코드**: 명령이 끝날 때 돌려주는 작은 숫자예요. 여기서 1은 뭔가 발견됐다는 뜻이에요.
- **pip / pytest**: 파이썬 설치 도구, 그리고 자동 검사 실행 도구예요.

## 전후 비교

<p align="center"><img src="assets/before-after.ko.png" alt="전후 비교" width="100%"></p>

브라우저가 그린 데모 포스터(왼쪽)와 `python -m render_text_audit demo.html --png`를 돌린 뒤(오른쪽)예요. 심어 둔 문제 4개가 실제 픽셀 위에 표시돼요. `python analysis/before_after.py`로 다시 만들어요.

## 🤔 왜 만들었나요

CSS를 읽으면 브라우저에 무엇을 그리라고 했는지는 알 수 있지만, 사람이 실제로 무엇을 보는지는 알 수 없어요. 제목이 색 대비 검사를 통과해도 사진 위에 얹혀 있거나, 스티커 뒤에 숨거나, 캔버스 밖으로 나가거나, 다른 줄과 겹칠 수 있어요. 포스터·슬라이드·SNS 이미지·메일처럼 템플릿과 데이터로 페이지를 만들면 이런 실수가 일부 입력에서만 나타나서 사람이 가장 늦게 발견해요.

`render-text-audit`은 로드된 Playwright 페이지를 CSS 스위치(글자 투명, 이미지 숨김)로 몇 번 캡처해서 실제로 그려진 모습을 재요.

| 문제 | 찾는 방법 | 픽셀 필요 |
|---|---|:-:|
| `occluded` | z-순서상 이미지가 글자 위에 있고, 이미지를 숨기면 글자 픽셀이 다시 나타남 | 예 |
| `low_contrast` | 글자 상자 뒤 스크린샷 픽셀(글자를 투명하게 한 상태)과 글자색의 WCAG 대비 | 예 |
| `clipped` | 줄 상자의 25% 넘는 부분이 뷰포트 밖 | 아니요 |
| `text_overlap` | 서로 관계없는 두 글자 요소의 잉크 띠가 교차 (중첩된 `<mark>`·`<b>`는 제외) | 아니요 |

## 🚀 설치

<p align="center"><img src="assets/terminal.gif" alt="터미널: 데모 페이지, 감사 출력, 테스트 15개 통과" width="80%"></p>

```bash
git clone https://github.com/Cray5TP/render-text-audit && cd render-text-audit
pip install -e ".[dev]" && playwright install chromium
python -m render_text_audit page.html --size 1280x720 --png annotated.png   # 문제가 있으면 종료 코드 1
python -m pytest -q
```

파이썬에서는 이렇게 써요.

```python
from playwright.sync_api import sync_playwright
from render_text_audit import audit, overlay, reasons

with sync_playwright() as p:
    page = p.chromium.launch().new_page(viewport={"width": 1280, "height": 720})
    page.goto("file:///path/to/page.html")
    issues = audit(page)          # [{type, text, value, by, box, el}], 빈 목록이면 통과
    print(reasons(issues))        # ["Text contrast is too low: Lantern row (1.32)", ...]
    overlay(page, issues)         # 라벨 달린 윤곽선을 그린 뒤 page.screenshot(...)
```

검사할 대상의 전체 크기로 뷰포트를 맞춰 주세요. 뷰포트 밖에 있는 글자는 잘린 것으로 세요.

## 📊 결과

<table>
<tr>
<td width="50%"><img src="assets/fig1-bg.ko.png" alt="배경 종류별 대비 부족 검출"><br><sub><b>그림 1</b> 글자 뒤 배경별 대비 부족 검출. 계산된 스타일 검사는 단색 10/10, 그라디언트 2/10, CSS 사진 7/10, &lt;img&gt; 사진 4/10이고 일부는 흰 바탕을 가정해서 우연히 맞은 거예요. axe 방식은 30장 모두 판단을 보류해요.</sub></td>
<td width="50%"><img src="assets/fig2-false.ko.png" alt="잘못 표시된 깨끗한 페이지"><br><sub><b>그림 2</b> 잘못 표시된 깨끗한 페이지(40장 중). 계산된 스타일 6, z-순서만 5, render-text-audit 0.</sub></td>
</tr>
<tr>
<td width="50%"><img src="assets/fig3-time.ko.png" alt="페이지당 감사 시간 중앙값"><br><sub><b>그림 3</b> <code>audit()</code> 시간 중앙값: 페이지당 57~70 ms, 글자 위에 이미지가 있어 스크린샷 두 장이 더 필요하면 105 ms.</sub></td>
<td width="50%"><img src="assets/overlay.png" alt="데모 포스터 위 감사 윤곽선"><br><sub><b>그림 4</b> 가상의 데모 포스터(<code>examples/demo_page.py</code>) 위 윤곽선: 심은 문제 4개에 윤곽선 4개.</sub></td>
</tr>
</table>

측정 방법: `python analysis/run_benchmark.py` (원본 수치는 `analysis/results.json`), 2026-12-14, Windows, Python 3.12.8, Playwright 1.64.1, Chromium 156. 결함 종류마다 40장, 깨끗한 대조군 40장이고 한 페이지에 결함 하나와 정상 제목 하나를 넣었어요. 시드가 고정이라 실행할 때마다 같은 페이지가 나와요. 대비 부족 페이지의 배경은 단색·그라디언트·CSS 사진·`<img>` 사진 각 10장이에요. 대조군에는 빽빽한 줄 쌓기, 인라인 `<mark>`, 글자 위 투명 PNG, 가장자리 안쪽에 붙은 글자가 들어 있어요. 4.5:1 기준 바로 아래·위에 24px 글자를 둔 40장씩 두 묶음도 쟀는데, 아래쪽은 40/40을 표시하고 위쪽은 0/40을 표시했어요.

DOM 전용 기준선은 진짜 axe-core가 아니라 `analysis/dom_only.py`의 작은 스크립트예요. "axe 방식"은 배경 이미지나 그라디언트가 보이면 판단하지 않는 axe의 문서화된 동작을 흉내 낸 거예요.

**숫자 읽는 법.** 적발한 페이지 수는 높을수록 좋고 40개 중 40개가 목표예요. 비교값(DOM 전용 검사는 40개 중 10개)은 코드만 보는 검사가 얼마나 놓치는지 보여 줘요. 깨끗한 페이지에 대한 오경보는 0이 좋은 값이에요. 오경보는 사람의 시간을 낭비하고 로봇을 무시하게 만들기 때문이에요. 페이지당 시간은 낮을수록 좋아요. 약 70 ms면 디자인 수백 개를 1분 안에 검사할 수 있어요. 4.5:1 한계 바로 위아래의 페이지 쌍(아래는 40개 중 40개 걸림, 위는 40개 중 0개)은 기준선이 있어야 할 곳에서 칼같이 갈린다는 걸 보여 줘요.

## ⚙️ 동작 방식

1. **DOM 단계**(`collect`): 보이는 글자 노드를 돌며 `Range.getClientRects`로 줄 상자, 색, 크기, 굵기, 실효 투명도를 얻고, 줄마다 8개 지점을 `elementsFromPoint`로 찍어 위에 이미지가 있는지 봐요.
2. **대비**: `-webkit-text-fill-color: transparent`를 넣고 스크린샷을 찍어요. 각 줄 상자 아래 픽셀이 글자가 놓인 실제 배경이에요. 픽셀마다 WCAG 비율(글자 불투명도 반영)을 계산하고 픽셀의 35% 넘게 4.5(큰 글자는 3.0) 미만이면 실패예요.
3. **가림**: 이미지 후보가 있을 때만 이미지를 숨긴 스크린샷을 두 장 더 찍어요. 이미지가 있을 때 보이는 글자 픽셀 / 없을 때 글자 픽셀이 0.7 미만이면 가려진 거예요. PNG의 투명한 모서리는 글자를 가리지 않으니 보고하지 않아요.
4. **기하**: 뷰포트 밖 줄 상자는 `clipped`, 줄 상자 가운데 74%(폰트의 빈 descent를 뺀 "잉크 띠")가 다른 요소와 교차하면 `text_overlap`이에요.

조정값은 `render_text_audit/audit.py`의 모듈 상수(`FAIL_FRACTION`, `VISIBLE_MIN`, `CLIP_MAX` 등)이고, `audit()`는 `cover_selector`·`skip_selector`를 받아요(기본은 `[aria-hidden]` 건너뜀).

## ⚠️ 한계

- 뚜렷한 결함을 심은 합성 페이지예요. 여기서 만점이 나와도 검사가 의도대로 동작한다는 뜻이지 실제 디자인에서 100%가 나온다는 뜻은 아니에요. 실제 페이지 모음에서는 돌려 보지 않았어요.
- 뷰포트만 검사해요. 화면 아래쪽 글자나 화면 안에 있는 `overflow:hidden` 상자에 잘린 글자는 잘림으로 보고하지 않아요.
- 대비는 글자 상자 아래 픽셀별 비율이에요. 복잡한 사진 위 작은 글자는 사람이 읽을 수 있는지가 아니라 실패 픽셀 수로 판단해요. 글자 그림자·외곽선은 스크린샷상 배경에 포함돼요(대체로 도움이 되지만 따로 모델링하지는 않아요).
- 섀도 DOM, iframe, `<canvas>` 안의 글자는 보지 못해요. 이미지는 `cover_selector`에 맞는 요소뿐이라 글자 위 CSS `background-image`는 "이미지"로 안 세요.
- 속도: 대비는 줄 상자마다 72px 썸네일을 도는 순수 파이썬 루프라서 페이지당 글자 요소 수십 개까지가 적당해요. 전용 유휴 머신에서 잰 게 아니라서 밀리초는 자릿수 정도로 봐 주세요.
- 기준선은 DOM 전용 검사를 제가 흉내 낸 것이고 axe-core 자체가 아니에요.

## ⭐ 도움이 됐다면

별을 눌러 주시면 다른 분이 찾기 쉬워져요. 감사를 속이는 페이지를 이슈로 보내 주시면 가장 큰 도움이 돼요.

## 📄 라이선스

MIT, [LICENSE](LICENSE)를 봐 주세요. 제3자 표기는 [CREDITS.md](CREDITS.md)에 있어요.
