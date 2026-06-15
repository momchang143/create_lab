# create_lab — 나만의 비서 에이전트

내 일을 도와주는 개인 비서 에이전트를, **두 가지 방식**으로 만들어 둔 저장소입니다.
매니저이자 비서이자 직원처럼 부려 쓸 수 있어요.

## 1️⃣ Claude Code 서브에이전트 (지금 바로, 추가 비용 없음)

`.claude/agents/secretary.md` 에 비서 에이전트가 정의돼 있습니다.
이 저장소에서 Claude Code를 쓸 때 **"비서야, 오늘 일정 정리해줘"** 처럼 부르면,
연결돼 있는 **Gmail · 캘린더 · Slack · Notion** 도구를 바로 활용해 일을 처리합니다.

- 추가 설치·코딩·API 키 불필요
- 대화로 그때그때 유연하게 시키기 좋음
- 외부로 나가는 행동(메일 발송 등)은 항상 확인 후 실행하도록 설계됨

> 사용법: Claude Code에서 `@secretary` 로 부르거나, 비서 업무를 요청하면 자동으로 동작합니다.

## 2️⃣ 독립 실행 앱 (내가 소유한 프로그램)

`secretary_app/` 에 파이썬으로 만든 독립 비서 프로그램이 있습니다.
터미널에서 대화하며 할 일·메모·이메일 초안을 관리해요.

```bash
cd secretary_app
pip install -r requirements.txt
cp .env.example .env      # 인증 정보 채우기
python secretary.py
```

자세한 내용과 **비용(구독 vs API)** 설명은 [`secretary_app/README.md`](secretary_app/README.md) 참고.

## 📱 모바일에서 쓸 수 있나?
- **1번**: ✅ 가능 — Claude 앱 / `claude.ai/code` 를 휴대폰에서 열어 "비서야~" 하고 부르면 됩니다.
- **2번**: ✅ **텔레그램 봇**으로 폰에서 사용 가능 → `secretary_app/telegram_bot.py` ([설정법: TELEGRAM.md](secretary_app/TELEGRAM.md))

## 💰 비용 요약
- **1번**: 현재 Claude Code 환경에서 동작 → 추가 비용 없음
- **2번**: Claude **구독 계정 로그인**으로 인증, 플랜의 **Agent SDK 크레딧**에서 차감 (별도 API 청구 없음)
  - ⚠️ 구독 OAuth 토큰을 외부 앱에 직접 쓰는 건 정책상 금지(2026-02)되어, Agent SDK 크레딧 방식을 사용합니다.

## 다음에 할 수 있는 것
- 텔레그램 봇을 **서버에 올려 24시간 상시 실행** (TELEGRAM.md 참고)
- 2번 앱에 실제 Gmail 발송·캘린더 생성 연동 (Google OAuth)
- "매일 아침 자동 일정 브리핑" 같은 자동 실행 (n8n 워크플로우)

필요할 때 말씀해 주세요.
