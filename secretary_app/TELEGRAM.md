# 📱 비서를 텔레그램으로 — 모바일에서 쓰기

휴대폰 텔레그램에서 비서에게 말을 걸면 답해주는 봇을 만듭니다.
초보자 기준 약 10분이면 됩니다.

---

## 1단계 — 텔레그램 봇 만들기 (토큰 받기)
1. 텔레그램에서 **@BotFather** 를 검색해 대화를 시작합니다.
2. `/newbot` 입력 → 봇의 이름과 사용자명(@로 끝나는 이름)을 정합니다.
3. BotFather가 **토큰**(예: `123456:ABC-...`)을 줍니다. 이걸 복사하세요.

## 2단계 — Claude 인증 토큰 받기
```bash
claude setup-token      # Claude Code(CLI) 설치 후 실행, 토큰 복사
```

## 3단계 — .env 채우기
```bash
cd secretary_app
cp .env.example .env
```
`.env` 를 열어 두 토큰을 붙여넣습니다:
```
CLAUDE_CODE_OAUTH_TOKEN=<claude setup-token 결과>
TELEGRAM_BOT_TOKEN=<BotFather가 준 토큰>
TELEGRAM_ALLOWED_IDS=        ← 일단 비워두세요
```

## 4단계 — 실행 & 내 ID 잠그기
```bash
pip install -r requirements.txt
python telegram_bot.py
```
- 폰에서 방금 만든 봇을 찾아 **`/start`** 를 보냅니다.
- 봇이 **당신의 ID 숫자**를 알려줍니다.
- 그 숫자를 `.env` 의 `TELEGRAM_ALLOWED_IDS=` 에 넣고(여러 명이면 쉼표로 구분), 봇을 한 번 껐다(`Ctrl+C`) 다시 켭니다.
- 이제 **나만** 비서를 쓸 수 있어요. 🔒

> ⚠️ 봇은 누구나 말 걸 수 있으므로, 개인 비서라면 `TELEGRAM_ALLOWED_IDS` 잠금을 꼭 하세요.

## 이렇게 대화하면 됩니다
```
나:  내일까지 보고서 초안 쓰기 할 일에 넣어줘
비서: 할 일 추가했습니다 ✅
나:  지금 할 일 뭐 있지?
비서: 0. ⬜ 보고서 초안 (마감 내일)
```

---

## ⏰ 항상 켜두려면 (24시간 사용)
지금은 **내 PC에서 `python telegram_bot.py` 가 켜져 있는 동안만** 답합니다.
PC를 끄면 봇도 멈춰요. 24시간 쓰려면 둘 중 하나:

1. **집 PC/라즈베리파이를 항상 켜두기** — 가장 간단.
2. **클라우드 서버에 올리기** (예: 작은 VM). 서버에서도 `claude setup-token` 토큰과 `.env` 를
   똑같이 두고 `python telegram_bot.py` 를 백그라운드로 실행하면 됩니다.

원하시면 서버 배포(상시 실행)까지 같이 해드릴게요.

## 비용
- Claude 쪽: 플랜의 **Agent SDK 크레딧**에서 차감 (별도 API 청구 없음).
- 텔레그램: **무료**.
