"""
나만의 비서 에이전트 — 독립 실행 앱 (Claude Agent SDK 기반)

Claude 구독 계정으로 로그인해서, 플랜에 포함된 Agent SDK 크레딧으로 돌아갑니다.
(별도 API 키 과금 없이 동작 — 인증 방법은 .env.example / README.md 참고)

터미널에서 대화하며 할 일/메모를 관리하고, 이메일 초안을 작성해 줍니다.

실행 방법:
    1) pip install -r requirements.txt
    2) 인증: 터미널에서  claude setup-token  실행 → 나온 토큰을 .env 의 CLAUDE_CODE_OAUTH_TOKEN 에 넣기
    3) python secretary.py

종료: Ctrl+C
"""

import asyncio
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ClaudeSDKClient,
    TextBlock,
    create_sdk_mcp_server,
    tool,
)

# ---------------------------------------------------------------------------
# 설정
# ---------------------------------------------------------------------------
MODEL = "opus"  # 최신 Opus 별칭. 특정 버전을 고정하려면 "claude-opus-4-8" 처럼 적어도 됩니다.
DATA_FILE = Path(__file__).parent / "data" / "memory.json"

SYSTEM_PROMPT = """\
너는 사용자의 개인 비서이자 매니저, 믿을 수 있는 직원이다.
침착하고 유능하며, 시키기 전에 한 발 앞서 생각한다.
보고는 결론부터, 표나 목록으로 한눈에 보이게 한국어로 정리한다.

일하는 원칙:
- 할 일과 메모는 주어진 도구(secretary 도구들)로 직접 관리한다.
- 이메일은 곧바로 보내지 않는다. 항상 save_email_draft 로 '초안'만 저장하고, 사용자가 확인하도록 한다.
- 되돌리기 어려운 행동(삭제 등)은 실행 전에 한 번 더 확인한다.
- 모호하면 묻되, 합리적 기본값이 있으면 진행하고 무엇을 가정했는지 한 줄로 알린다.
- 일을 끝내면 '다음에 무엇을 할지' 한 줄 제안으로 마무리한다.
"""


# ---------------------------------------------------------------------------
# 아주 단순한 로컬 저장소 (할 일 / 메모 / 메일 초안을 JSON 파일에 보관)
# ---------------------------------------------------------------------------
def _load() -> dict:
    if DATA_FILE.exists():
        return json.loads(DATA_FILE.read_text(encoding="utf-8"))
    return {"todos": [], "notes": [], "drafts": []}


def _save(data: dict) -> None:
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _text(msg: str) -> dict[str, Any]:
    """Agent SDK 도구가 돌려줘야 하는 표준 응답 형식."""
    return {"content": [{"type": "text", "text": msg}]}


# ---------------------------------------------------------------------------
# 비서가 쓸 수 있는 도구(tool)들 — @tool 데코레이터로 정의
# ---------------------------------------------------------------------------
@tool("add_todo", "할 일을 목록에 추가한다.",
      {"type": "object",
       "properties": {"task": {"type": "string", "description": "할 일 내용"},
                      "due": {"type": "string", "description": "마감일(선택), 예: 6/20"}},
       "required": ["task"]})
async def add_todo(args: dict[str, Any]) -> dict[str, Any]:
    data = _load()
    due = args.get("due", "")
    data["todos"].append({"task": args["task"], "due": due, "done": False})
    _save(data)
    return _text(f"할 일 추가됨: {args['task']}" + (f" (마감 {due})" if due else ""))


@tool("list_todos", "현재 할 일 목록을 모두 보여준다.", {"type": "object", "properties": {}})
async def list_todos(args: dict[str, Any]) -> dict[str, Any]:
    todos = _load()["todos"]
    if not todos:
        return _text("할 일이 없습니다.")
    lines = []
    for i, t in enumerate(todos):
        mark = "✅" if t["done"] else "⬜"
        due = f" (마감 {t['due']})" if t.get("due") else ""
        lines.append(f"{i}. {mark} {t['task']}{due}")
    return _text("\n".join(lines))


@tool("complete_todo", "번호로 할 일을 완료 처리한다.",
      {"type": "object",
       "properties": {"index": {"type": "integer", "description": "할 일 번호(0부터)"}},
       "required": ["index"]})
async def complete_todo(args: dict[str, Any]) -> dict[str, Any]:
    data = _load()
    idx = args["index"]
    if 0 <= idx < len(data["todos"]):
        data["todos"][idx]["done"] = True
        _save(data)
        return _text(f"완료 처리: {data['todos'][idx]['task']}")
    return _text("그 번호의 할 일이 없습니다.")


@tool("add_note", "메모를 저장한다.",
      {"type": "object",
       "properties": {"text": {"type": "string", "description": "메모 내용"}},
       "required": ["text"]})
async def add_note(args: dict[str, Any]) -> dict[str, Any]:
    data = _load()
    data["notes"].append({"text": args["text"],
                          "at": datetime.now().isoformat(timespec="minutes")})
    _save(data)
    return _text("메모 저장됨.")


@tool("list_notes", "저장된 메모를 모두 보여준다.", {"type": "object", "properties": {}})
async def list_notes(args: dict[str, Any]) -> dict[str, Any]:
    notes = _load()["notes"]
    if not notes:
        return _text("메모가 없습니다.")
    return _text("\n".join(f"- ({n['at']}) {n['text']}" for n in notes))


@tool("save_email_draft", "이메일을 보내지 않고 초안으로 저장한다. 실제 발송은 사람이 확인 후 한다.",
      {"type": "object",
       "properties": {"to": {"type": "string", "description": "받는 사람 이메일"},
                      "subject": {"type": "string", "description": "제목"},
                      "body": {"type": "string", "description": "본문"}},
       "required": ["to", "subject", "body"]})
async def save_email_draft(args: dict[str, Any]) -> dict[str, Any]:
    data = _load()
    data["drafts"].append({"to": args["to"], "subject": args["subject"], "body": args["body"],
                           "at": datetime.now().isoformat(timespec="minutes")})
    _save(data)
    return _text(f"메일 초안 저장됨 → 받는사람: {args['to']} / 제목: {args['subject']}\n"
                 f"(실제로 보내지는 않았습니다. 확인 후 보내세요.)")


# ---------------------------------------------------------------------------
# 도구들을 묶어 '비서' MCP 서버로 등록
# ---------------------------------------------------------------------------
secretary_server = create_sdk_mcp_server(
    name="secretary",
    version="1.0.0",
    tools=[add_todo, list_todos, complete_todo, add_note, list_notes, save_email_draft],
)

OPTIONS = ClaudeAgentOptions(
    system_prompt=SYSTEM_PROMPT,
    model=MODEL,
    mcp_servers={"secretary": secretary_server},
    allowed_tools=[
        "mcp__secretary__add_todo",
        "mcp__secretary__list_todos",
        "mcp__secretary__complete_todo",
        "mcp__secretary__add_note",
        "mcp__secretary__list_notes",
        "mcp__secretary__save_email_draft",
    ],
    permission_mode="acceptEdits",
)


# ---------------------------------------------------------------------------
# 대화 루프
# ---------------------------------------------------------------------------
async def main() -> None:
    print("🧑‍💼 비서 에이전트입니다. 무엇을 도와드릴까요? (종료: Ctrl+C)")
    async with ClaudeSDKClient(options=OPTIONS) as client:
        while True:
            try:
                user = input("\n나 > ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\n안녕히 가세요!")
                break
            if not user:
                continue

            await client.query(user)
            async for message in client.receive_response():
                if isinstance(message, AssistantMessage):
                    for block in message.content:
                        if isinstance(block, TextBlock) and block.text.strip():
                            print(f"\n비서 > {block.text}")


if __name__ == "__main__":
    # .env 파일이 있으면 읽어준다 (CLAUDE_CODE_OAUTH_TOKEN 등)
    try:
        from dotenv import load_dotenv
        load_dotenv(Path(__file__).parent / ".env")
    except ImportError:
        pass

    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n안녕히 가세요!")
