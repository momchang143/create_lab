# 비서 에이전트 — 독립 실행 앱 (2번 방식 · Claude Agent SDK)

터미널에서 대화하며 **할 일 관리 · 메모 · 이메일 초안 작성**을 해주는,
간단하지만 실제로 동작하는 나만의 비서 프로그램입니다.

**Claude 구독 계정으로 로그인**해서, 플랜에 포함된 **Agent SDK 크레딧**으로 돌아갑니다.
(별도 API 키 과금 없음)

## 준비물
- Python 3.10 이상
- **Claude Code(CLI)** 한 번 설치 — 인증 토큰을 만들기 위해 필요합니다 → https://claude.com/code
- Agent SDK 크레딧이 포함된 플랜 (Pro / Max / Team / Enterprise)

## 빠른 시작

```bash
cd secretary_app
pip install -r requirements.txt

# 1) 인증 토큰 만들기 (Claude Code 설치 후)
claude setup-token          # 나온 토큰을 복사

# 2) .env 만들고 토큰 붙여넣기
cp .env.example .env
#   → .env 를 열어 CLAUDE_CODE_OAUTH_TOKEN 에 붙여넣기

# 3) 실행
python secretary.py
```

실행하면 이렇게 대화할 수 있어요:

```
나 > 내일까지 보고서 초안 쓰는 거 할 일에 넣어줘
비서 > 할 일 추가했습니다. ✅ 다음으로 일정도 정리해드릴까요?

나 > 거래처에 회의 잡자고 메일 초안 써줘
비서 > 초안을 만들어 저장했습니다 (보내지는 않았어요). 내용 확인해보세요...
```

## 💰 비용 — 구독 크레딧 방식

| 인증 | 어떻게 | 과금 |
|------|--------|------|
| **CLAUDE_CODE_OAUTH_TOKEN** (이 앱의 기본) | `claude setup-token` 으로 발급 | 플랜의 **Agent SDK 크레딧**에서 차감 · 별도 API 청구 ❌ |

> ⚠️ **주의**: 환경에 `ANTHROPIC_API_KEY` 가 설정돼 있으면 그게 우선해서 **API 과금**으로 빠집니다.
> 구독 크레딧으로 쓰려면 `ANTHROPIC_API_KEY` 를 설정하지 마세요 (있으면 `unset ANTHROPIC_API_KEY`).
>
> 구독 OAuth 토큰을 외부 프로그램에 직접 쓰는 건 정책상 금지(2026-02)되어 차단됩니다.
> 그래서 이 앱은 **Agent SDK 크레딧** 방식을 씁니다 — 구독 계정으로 로그인하되,
> 인터랙티브 사용량과는 별개인 크레딧 풀에서 차감되는 합법 경로입니다.

## 📱 모바일에서 쓰기 (텔레그램 봇)
휴대폰 텔레그램에서 비서에게 말 걸어 쓸 수 있어요. `telegram_bot.py` 가 그 역할을 합니다.

```bash
python telegram_bot.py
```

설정 방법(봇 토큰 발급, 내 ID 잠그기, 상시 실행)은 **[TELEGRAM.md](TELEGRAM.md)** 에 단계별로 정리돼 있습니다.

## 지금 할 수 있는 일
- ✅ 할 일 추가 / 목록 보기 / 완료 처리
- 📝 메모 저장 / 목록 보기
- 📧 이메일 **초안** 저장 (실제 발송은 안 함 — 안전장치)

데이터는 `secretary_app/data/memory.json` 에 저장됩니다.

## 다음 단계
- 진짜 Gmail 발송·캘린더 생성 연동 (Google OAuth)
- 모바일에서 쓰도록 봇/웹으로 배포
