"""
비서 에이전트 — 텔레그램 봇 (모바일에서 사용)

휴대폰 텔레그램에서 비서에게 말을 걸면, 이 프로그램이 받아서
Claude Agent SDK 비서로 처리하고 답장을 보냅니다.

사용한 도구/설정(할 일·메모·메일초안)은 secretary.py 의 것을 그대로 재사용합니다.

실행 방법:
    1) pip install -r requirements.txt
    2) .env 채우기:
         - CLAUDE_CODE_OAUTH_TOKEN  (claude setup-token 결과)
         - TELEGRAM_BOT_TOKEN       (텔레그램 @BotFather 에서 발급)
         - TELEGRAM_ALLOWED_IDS     (내 텔레그램 숫자 ID, 쉼표로 여러 개)  ← 처음엔 비워도 됨
    3) python telegram_bot.py
    4) 텔레그램에서 내 봇을 찾아 /start

종료: Ctrl+C
자세한 안내는 TELEGRAM.md 참고
"""

import os
from pathlib import Path

from claude_agent_sdk import AssistantMessage, TextBlock, query
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

# secretary.py 에 정의된 비서 설정(시스템 프롬프트 + 도구들)을 그대로 사용
from secretary import OPTIONS

TELEGRAM_MAX = 4000  # 텔레그램 한 메시지 글자 제한(여유분 포함)


# ---------------------------------------------------------------------------
# 권한 관리: 내 ID만 비서를 쓰도록 (봇은 누구나 말 걸 수 있으므로 중요)
# ---------------------------------------------------------------------------
def _allowed_ids() -> set[int]:
    raw = os.getenv("TELEGRAM_ALLOWED_IDS", "")
    return {int(x) for x in raw.replace(" ", "").split(",") if x}


def is_allowed(user_id: int) -> bool:
    allowed = _allowed_ids()
    return (not allowed) or (user_id in allowed)  # 비어 있으면 일단 모두 허용(테스트용)


def _split(text: str) -> list[str]:
    return [text[i:i + TELEGRAM_MAX] for i in range(0, len(text), TELEGRAM_MAX)] or [text]


# ---------------------------------------------------------------------------
# 비서에게 물어보기 (메시지 1건 처리)
# ---------------------------------------------------------------------------
async def ask_secretary(user_text: str) -> str:
    chunks: list[str] = []
    try:
        async for message in query(prompt=user_text, options=OPTIONS):
            if isinstance(message, AssistantMessage):
                for block in message.content:
                    if isinstance(block, TextBlock) and block.text.strip():
                        chunks.append(block.text)
    except Exception as exc:  # 인증/네트워크 오류 등을 사용자에게 알려줌
        return f"⚠️ 처리 중 오류가 났어요: {exc}"
    return "\n".join(chunks) or "(응답이 없습니다)"


# ---------------------------------------------------------------------------
# 텔레그램 핸들러
# ---------------------------------------------------------------------------
async def on_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    uid = update.effective_user.id
    await update.message.reply_text(
        "🧑‍💼 비서입니다. 무엇을 도와드릴까요?\n"
        "예) 내일까지 보고서 초안 쓰기 할 일에 넣어줘\n\n"
        f"(참고: 당신의 텔레그램 ID는 {uid} 입니다. "
        "나만 쓰려면 이 ID를 .env 의 TELEGRAM_ALLOWED_IDS 에 넣으세요.)"
    )


async def on_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    uid = update.effective_user.id
    if not is_allowed(uid):
        await update.message.reply_text(
            f"⛔ 사용 권한이 없습니다.\n당신의 ID: {uid}\n"
            "이 ID를 .env 의 TELEGRAM_ALLOWED_IDS 에 추가하면 쓸 수 있어요."
        )
        return

    try:
        await context.bot.send_chat_action(update.effective_chat.id, "typing")
    except Exception:
        pass

    reply = await ask_secretary(update.message.text)
    for part in _split(reply):
        await update.message.reply_text(part)


def main() -> None:
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        print("⚠️ TELEGRAM_BOT_TOKEN 이 없습니다. .env 를 확인하세요 (TELEGRAM.md 참고).")
        raise SystemExit(1)
    if not _allowed_ids():
        print("⚠️ 주의: TELEGRAM_ALLOWED_IDS 가 비어 있어 누구나 봇을 쓸 수 있습니다.")
        print("   /start 로 내 ID를 확인한 뒤 .env 에 넣어 잠그세요.")

    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", on_start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_message))
    print("🤖 텔레그램 비서 봇 실행 중... (Ctrl+C 로 종료)")
    app.run_polling()


if __name__ == "__main__":
    try:
        from dotenv import load_dotenv
        load_dotenv(Path(__file__).parent / ".env")
    except ImportError:
        pass
    main()
