<p align="center"><img src="assets/hero.ko.png" alt="LLM은 서식만 입히고, 다른 건 안 바꿨다는 걸 증명해요. 글자 변조 1,309건 중 1,309건 적발(실측)." width="100%"></p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-191919?style=flat-square" alt="MIT"></a>
  <img src="https://img.shields.io/badge/python-3.9%2B-338ced?style=flat-square" alt="Python 3.9+">
  <img src="https://img.shields.io/badge/dependencies-0-00a888?style=flat-square" alt="의존성 0">
  <img src="https://img.shields.io/badge/tests-36_passing-00a888?style=flat-square" alt="테스트 36개 통과">
</p>

<h1 align="center">🛡️ 몰래 바뀐 글 1,309건을 전부 잡고,<br>멀쩡한 서식 560건은 하나도 안 막았어요.</h1>

<h3 align="center">LLM에게 문단 나누기와 굵게 표시만 시키고, 그 밖의 글자가 하나도 안 바뀌었다는 걸 증명하는 라이브러리예요.<br>바뀌었다면 처음 틀어진 글자를 정확히 알려 줘요. 의존성 없는 순수 파이썬, API 호출 없음. 영어·독일어·한국어·중국어 합성 말뭉치로 측정했어요.</h3>

<br>

<table align="center"><tr>
<td align="center" width="33%"><h2>🎯 100%</h2><b>변조된 글 1,309건 모두 거부</b><br><sub>공백 무시 비교 기준선은 74.6%</sub></td>
<td align="center" width="33%"><h2>✅ 0 / 560</h2><b>정상 서식 오거부</b><br><sub>문단 나누기·굵게·기울임·형광·중첩·CRLF</sub></td>
<td align="center" width="33%"><h2>⚡ 약 6 ms</h2><b>1만 글자당</b><br><sub>제 실행에서 5.2~7.5 ms, 스레드 하나</sub></td>
</tr></table>

<p align="center"><a href="#-설치">🚀 설치</a> · <a href="#-결과">📊 결과</a> · <a href="#%EF%B8%8F-작동-방식">⚙️ 작동 방식</a> · <a href="#%EF%B8%8F-한계">⚠️ 한계</a> · <a href="README.md">🇺🇸 English</a></p>

<p align="center"><img src="assets/results.ko.png" alt="변조 종류별 적발률: 가드와 공백 무시 기준선" width="100%"></p>

<p align="center"><img src="assets/flow.gif" alt="서식만 바꾼 답은 통과하고, 120을 12로 바꾼 답은 정확한 위치와 함께 거부돼요" width="88%"></p>

## 전후 비교

<p align="center"><img src="assets/before-after.ko.png" alt="Before and after" width="100%"></p>

왼쪽은 LLM이 120 mg를 12 mg로 바꾼 답을 그냥 diff로 본 모습, 오른쪽은 같은 예제 파일에 `llm-format-guard check`를 돌린 실제 출력이에요. `python analysis/before_after.py`로 다시 만들 수 있어요.

## 🤔 왜 만들었나요

"읽기 쉽게 다듬어 줘"라고 시키면 모델이 숫자를 고치거나, 문장을 바꾸거나, 링크를 빼먹거나, 하이픈을 모양만 비슷한 다른 문자로 바꾸기도 해요. 3,000단어짜리 글에서는 눈으로 찾을 수 없어요. 그래서 서식 작업을 **검증되는 작업**으로 만들었어요. 모델은 문단 나누기와 강조 표시만 할 수 있고, 그 밖의 변경은 통과하지 못해요.

| LLM이 해도 되는 것 | 그대로여야 하는 것 |
|---|---|
| 문단 사이 빈 줄 넣고 빼기 | 모든 단어·숫자·문장부호·유니코드 코드 포인트 |
| `**굵게**`, `*기울임*`, `==형광==`(바꿀 수 있어요) 감싸기 | 글의 순서 |
| 공백·탭·CRLF 바꾸기 | 코드 블록과 인라인 코드(바이트 단위) |
| | 보호할 표시(정규식, 예: `[IMAGE: ...]`) |
| | 표·인용·제목 줄의 내용·순서·바로 뒤의 빈 줄 |

실패하면 **처음** 어긋난 곳의 위치, 기대한 값, 받은 값, 첫 다른 글자의 유니코드 코드 포인트를 알려 줘요.

## 🚀 설치

<p align="center"><img src="assets/terminal.gif" alt="pip install, 좋은 답과 나쁜 답 두 개 검사, 벤치마크를 실제 출력으로 보여 줘요" width="88%"></p>

```sh
git clone https://github.com/Cray5TP/llm-format-guard
cd llm-format-guard
pip install .        # 파이썬 3.9 이상, 의존성 없음
```

```python
from llm_format_guard import Rules, check, verify, apply

rules = Rules(protect=(r"\[IMAGE:[^\]]*\]",))      # 보호할 표시(정규식)
result = check(original, llm_output, rules)       # 서식만 바뀌었으면 참
if not result:
    print(result.violation)                       # 처음 어긋난 곳(위치·코드 포인트 포함)
verify(original, llm_output, rules)               # 같은 검사, 실패하면 FormatError
apply("post.md", llm_output, rules, backup_dir="backups")  # 현재 파일과 다시 대조 후 백업하고 한 번에 교체
```

어떤 LLM 함수든 감쌀 수 있어요(OpenAI·Anthropic·Ollama·llama.cpp·CLI). 라이브러리는 API를 직접 부르지 않아요([examples/wrap_llm.py](examples/wrap_llm.py)).

```python
from llm_format_guard import format_with

def llm(prompt: str) -> str: ...                  # 여기에 본인 호출을 넣어요

formatted = format_with(llm, text, rules, retries=1)   # 증명을 통과한 출력만 돌려줘요
```

CLI는 종료 코드 0=통과, 1=거부, 2=사용법·파일 오류예요.

```sh
python -m llm_format_guard check original.md formatted.md --protect '\[IMAGE:[^\]]*\]'
python -m llm_format_guard apply post.md formatted.md --backup-dir backups     # "-"면 표준입력에서 답을 읽어요
```

| 옵션 | 기본값 | 뜻 |
|---|---|---|
| `Rules.emphasis` / `--emphasis` | `** __ * _ ==` | 생기거나 사라져도 되는 표시, 짝이 맞을 때만 |
| `Rules.protect` / `--protect` | 없음 | 바이트 단위로 그대로여야 하는 구간의 정규식(순서 포함) |
| `Rules.line_prefixes` / `--prefix` | `\| > #` | 이렇게 시작하는 줄이 든 블록은 내용·순서 유지 |
| `Rules.whitespace` / `--whitespace` | `words` | `words`는 단어 순서 같음, `ignore`는 모든 공백 무시(중국어·일본어용) |
| `Rules.keep_code` | `True` | 코드 펜스(```` ``` ````, `~~~`)와 인라인 코드를 보호해요 |

## 📊 결과

<table align="center">
<tr>
<td align="center" width="50%"><img src="assets/fig-speed.ko.png" alt="1만 글자당 시간"><br><sub><b>그림 1</b> 1만 글자당 약 5~7.5 ms, 10만 글자까지 비례해요.</sub></td>
<td align="center" width="50%"><img src="assets/fig-legit.ko.png" alt="정상 서식은 모두 통과"><br><sub><b>그림 2</b> 정상 서식 560건 모두 통과해요(코드 펜스로 감싼 답 포함).</sub></td>
</tr>
<tr>
<td align="center" width="50%"><img src="assets/fig-diff.ko.png" alt="실제 거부 메시지"><br><sub><b>그림 3</b> 실제 메시지: 위치, 기대 값과 받은 값, 코드 포인트(영어 단어 속 키릴 "е").</sub></td>
<td align="center" width="50%"><img src="assets/fig-limits.ko.png" alt="못 잡는 경우"><br><sub><b>그림 4</b> 글이 달라도 통과하는 경우예요. 100%에 숨기지 않고 따로 적었어요.</sub></td>
</tr>
</table>

측정 방법(2026-12-14, Windows 11, AMD64 Family 25 CPU, Python 3.12.8, 스레드 하나): `python analysis/bench.py`가 고정 시드로 1,869건을 만들고(언어당 문서 14개, 4개 언어) [analysis/results.json](analysis/results.json)에 적어요. 560건은 통과해야 하는 정상 서식이고, 1,309건은 거부해야 하는 변조(26종)예요. 단어·문장 빼기·중복·끼워 넣기·바꿔치기, 숫자 바꾸기, 키릴·전각 닮은 문자, 제로폭 공백, 공백 대신 NBSP, 단어 쪼개기·붙이기, 문장부호 빼기, NFC→NFD, 짝 없는 강조 표시, 표시·표 칸·표 행·인용 줄·코드 수정, 표 뒤나 코드 안 빈 줄 삭제를 넣었어요. 기준선은 두 글에서 `*`, `=`, 모든 공백을 지우고 비교하는 방식이고, 1,309건 중 333건을 놓쳐요(단어 쪼개기·붙이기, NBSP, 짝 없는 표시, 코드 안 변경, 표 뒤 빈 줄).

속도는 1만 글자 100회, 10만 글자 30회의 중앙값이에요. 여러 번 돌리면 1만 글자당 5~9 ms로 흔들려서 "한 자리 밀리초"로 읽어 주세요.

## ⚙️ 작동 방식

1. **가리기**: 코드 펜스, 보호 정규식, 인라인 코드를 각각 전용 문자 하나로 바꾸고 따로 저장해요. 두 글에서 같은 구간이 같은 순서로 바이트까지 같아야 해요.
2. **강조 벗기기**: 남은 글에서 *짝이 맞는* 표시(`**x**`, `*x*`, `==x==`, 빈 줄을 넘지 않고, 단어 속 `_`는 제외)만 지워요. 짝 없는 `**`는 글에 남아 비교에서 걸려요.
3. **비교**: 남은 단어(`words`)나 글자(`ignore`)를 비교하고, 처음 다른 곳을 앞뒤 문맥과 함께 알려 줘요. 보호 구간은 전용 문자로 바뀌어 있어서 글 속 위치도 함께 확인돼요.
4. **블록**: 표·인용·제목 줄이 든 문단은 줄 단위로 같아야 해요(공백은 합치고 강조는 벗김). 표 뒤 빈 줄을 지우거나 표를 쪼개면 걸려요.

서식으로 치는 공백은 ASCII 공백뿐이에요. NBSP, 제로폭 공백, 닮은 글자, 다른 유니코드 정규화 형태는 내용으로 보고 거부해요.

## ⚠️ 한계

- **말뭉치는 제가 만든 거예요.** 문서와 변조를 제 템플릿으로 만들었기 때문에 "100%"는 이 26종에서 증명이 빈틈없다는 뜻이지, LLM이 지어낼 수 있는 모든 변경을 막는다는 뜻이 아니에요. 실제 LLM 출력은 측정하지 않았어요.
- **네 가지 언어**의 합성 문장(숫자, 표, 인용, 코드, 표시 두 개)만 넣었어요. HTML, 중첩 목록, 각주, 수식은 없어요.
- **설계상 통과하는 것**: 원문에 있던 강조를 지우거나 옮기기, `ignore` 모드에서 공백 옮기기, 원문의 `==a==` 같은 글자 쌍(양쪽에서 서식으로 취급해서 `==`를 지워도 통과), 목록 항목(보호 블록이 아니라서 한 줄로 합쳐도 통과), 강조로 인한 뜻의 뉘앙스 변화(서식이지 의미 검사가 아니에요).
- 마크다운 처리는 일부러 작게 했어요. 코드 펜스·인라인 코드와 지정한 줄 머리 기호만 다뤄요. 들여쓴 코드 블록과 HTML은 정규식으로 보호하지 않으면 일반 글이에요.
- 인용·표 줄이 든 문단을 쪼개면 거부돼요(문단 전체가 보호 단위라서요). CommonMark 렌더링보다 엄격할 수 있어요.
- 파이썬 3.12에서만 돌려 봤어요. 3.9는 실행해 보지 않았어요.
- 속도는 한 대에서만 쟀어요. 실행마다 5~9 ms로 흔들리는 건 알고리즘이 아니라 데스크톱 잡음이에요.

## ⭐ 도움이 됐다면

별을 눌러 주시면 다른 분이 찾기 쉬워져요. 실제 LLM 출력 중에 검사를 빠져나간 사례를 이슈로 남겨 주시는 게 가장 도움이 돼요.

## 📄 라이선스

MIT, [LICENSE](LICENSE) 참고. 테스트 글은 모두 `analysis/corpus.py`가 만든 합성 데이터이고, 제3자 자료는 포함하지 않아요.
