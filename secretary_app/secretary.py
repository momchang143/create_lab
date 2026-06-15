"""
나만의 비서 에이전트 — 독립 실행 앱 (Anthropic API 기반)

터미널에서 대화하며 할 일/메모를 관리하고, 이메일 초안을 작성해 주는
간단하지만 진짜로 동작하는 비서입니다.

실행 방법:
    1) pip install -r requirements.txt
    2) .env 파일에 ANTHROPIC_API_KEY=... 를 채운다 (.env.example 참고)
    3) python secretary.py

종료: "종료", "exit", "quit" 입력
"""

import json
import os
from datetime import datetime
from pathlib import Path

import anthropic

# ---------------------------------------------------------------------------
# 설정
# ---------------------------------------------------------------------------
MODEL = "claude-opus-4-8"          # 가장 똑똑한 최신 모델. "sonnet"으로 바꾸면 더 저렴.
DATA_FILE = Path(__file__).parent / "data" / "memory.json"

SYSTEM_PROMPT = """\
너는 사용자의 개인 비서이자 매니저, 믿을 수 있는 직원이다.
침착하고 유능하며, 시키기 전에 한 발 앞서 생각한다.
보고는 결론부터, 표나 목록으로 한눈에 보이게 한국어로 정리한다.

일하는 원칙:
- 할 일과 메모는 주어진 도구로 직접 관리한다.
- 이메일은 곧바로 보내지 않는다. 항상 '초안'을 만들어 저장하고, 사용자가 확인하도록 한다.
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


# ---------------------------------------------------------------------------
# 비서가 쓸 수 있는 도구(tool)들
# 각 도구는 함수 하나 + API에 알려줄 스키마 하나로 이뤄진다.
# ---------------------------------------------------------------------------
def add_todo(task: str, due: str = "") -> str:
    data = _load()
    data["todos"].append({"task": task, "due": due, "done": False})
    _save(data)
    return f"할 일 추가됨: {task}" + (f" (마감 {due})" if due else "")


def list_todos() -> str:
    todos = _load()["todos"]
    if not todos:
        return "할 일이 없습니다."
    lines = []
    for i, t in enumerate(todos):
        mark = "✅" if t["done"] else "⬜"
        due = f" (마감 {t['due']})" if t.get("due") else ""
        lines.append(f"{i}. {mark} {t['task']}{due}")
    return "\n".join(lines)


def complete_todo(index: int) -> str:
    data = _load()
    if 0 <= index < len(data["todos"]):
        data["todos"][index]["done"] = True
        _save(data)
        return f"완료 처리: {data['todos'][index]['task']}"
    return "그 번호의 할 일이 없습니다."


def add_note(text: str) -> str:
    data = _load()
    data["notes"].append({"text": text, "at": datetime.now().isoformat(timespec="minutes")})
    _save(data)
    return "메모 저장됨."


def list_notes() -> str:
    notes = _load()["notes"]
    if not notes:
        return "메모가 없습니다."
    return "\n".join(f"- ({n['at']}) {n['text']}" for n in notes)


def save_email_draft(to: str, subject: str, body: str) -> str:
    """이메일을 '보내지 않고' 초안으로만 저장한다. 실제 발송은 사람이 확인 후."""
    data = _load()
    data["drafts"].append({"to": to, "subject": subject, "body": body,
                           "at": datetime.now().isoformat(timespec="minutes")})
    _save(data)
    return (f"메일 초안 저장됨 → 받는사람: {to} / 제목: {subject}\n"
            f"(실제로 보내지는 않았습니다. 확인 후 보내세요.)")


# 함수 이름 → 실제 함수 매핑
TOOL_FUNCS = {
    "add_todo": add_todo,
    "list_todos": list_todos,
    "complete_todo": complete_todo,
    "add_note": add_note,
    "list_notes": list_notes,
    "save_email_draft": save_email_draft,
}

# Claude에게 알려줄 도구 설명(스키마)
TOOLS = [
    {
        "name": "add_todo",
        "description": "할 일을 목록에 추가한다.",
        "input_schema": {
            "type": "object",
            "properties": {
                "task": {"type": "string", "description": "할 일 내용"},
                "due": {"type": "string", "description": "마감일(선택), 예: 6/20"},
            },
            "required": ["task"],
        },
    },
    {
        "name": "list_todos",
        "description": "현재 할 일 목록을 모두 보여준다.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "complete_todo",
        "description": "번호로 할 일을 완료 처리한다.",
        "input_schema": {
            "type": "object",
            "properties": {"index": {"type": "integer", "description": "할 일 번호(0부터)"}},
            "required": ["index"],
        },
    },
    {
        "name": "add_note",
        "description": "메모를 저장한다.",
        "input_schema": {
            "type": "object",
            "properties": {"text": {"type": "string", "description": "메모 내용"}},
            "required": ["text"],
        },
    },
    {
        "name": "list_notes",
        "description": "저장된 메모를 모두 보여준다.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "save_email_draft",
        "description": "이메일을 보내지 않고 초안으로 저장한다. 실제 발송은 사람이 확인 후 한다.",
        "input_schema": {
            "type": "object",
            "properties": {
                "to": {"type": "string", "description": "받는 사람 이메일"},
                "subject": {"type": "string", "description": "제목"},
                "body": {"type": "string", "description": "본문"},
            },
            "required": ["to", "subject", "body"],
        },
    },
]


def run_tool(name: str, tool_input: dict) -> str:
    func = TOOL_FUNCS.get(name)
    if func is None:
        return f"알 수 없는 도구: {name}"
    try:
        return func(**tool_input)
    except Exception as exc:  # 도구 실행 오류를 비서에게 그대로 전달
        return f"도구 실행 오류: {exc}"


# ---------------------------------------------------------------------------
# 대화 루프
# ---------------------------------------------------------------------------
def main() -> None:
    client = anthropic.Anthropic()  # ANTHROPIC_API_KEY 환경변수를 자동으로 읽음
    messages: list[dict] = []

    print("🧑‍💼 비서 에이전트입니다. 무엇을 도와드릴까요? (종료하려면 '종료')")
    while True:
        try:
            user = input("\n나 > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n안녕히 가세요!")
            break
        if user.lower() in ("종료", "exit", "quit"):
            print("안녕히 가세요!")
            break
        if not user:
            continue

        messages.append({"role": "user", "content": user})

        # 한 번의 사용자 발화에 대해, 도구 호출이 끝날 때까지 반복
        while True:
            resp = client.messages.create(
                model=MODEL,
                max_tokens=16000,
                system=SYSTEM_PROMPT,
                tools=TOOLS,
                messages=messages,
            )
            messages.append({"role": "assistant", "content": resp.content})

            for block in resp.content:
                if block.type == "text" and block.text.strip():
                    print(f"\n비서 > {block.text}")

            if resp.stop_reason != "tool_use":
                break

            tool_results = []
            for block in resp.content:
                if block.type == "tool_use":
                    output = run_tool(block.name, block.input)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": output,
                    })
            messages.append({"role": "user", "content": tool_results})


if __name__ == "__main__":
    # .env 파일이 있으면 읽어준다 (python-dotenv 설치 시)
    try:
        from dotenv import load_dotenv
        load_dotenv(Path(__file__).parent / ".env")
    except ImportError:
        pass

    if not os.getenv("ANTHROPIC_API_KEY"):
        print("⚠️  ANTHROPIC_API_KEY가 설정되지 않았습니다. .env.example을 참고해 .env를 만드세요.")
        raise SystemExit(1)

    main()
