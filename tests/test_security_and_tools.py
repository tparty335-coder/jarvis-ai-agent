"""Unit tests for Jarvis Agent security guardrails, sandboxed tools, and SQLite memory."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agent.memory import Memory  # noqa: E402
from agent.security import contains_financial_data, is_financial_action_request  # noqa: E402
from agent.tools_impl import calculator, files  # noqa: E402


def test_calculator_evaluates_math_and_blocks_code_execution() -> None:
    assert calculator.calculate("(15 + 7) * 3") == "66"
    assert calculator.calculate("2 ** 10") == "1024"
    err = calculator.calculate("__import__('os').system('echo hacked')")
    assert "خطأ" in err


def test_files_workspace_sandboxing_blocks_path_traversal(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(files, "WORKSPACE", tmp_path)
    write_msg = files.write_file("notes/hello.txt", "safe content")
    assert "بنجاح" in write_msg
    assert files.read_file("notes/hello.txt") == "safe content"

    traversal = files.read_file("../../etc/passwd")
    assert "خطأ" in traversal


def test_financial_security_filters() -> None:
    assert contains_financial_data("My card is 4111-1111-1111-1111") is True
    assert contains_financial_data("Order tracking number 123456789012345") is False
    assert is_financial_action_request("ممكن تعمل تحويل مبلغ لحساب") is True


def test_sqlite_memory_persists_facts_and_history(tmp_path: Path) -> None:
    mem = Memory(db_path=str(tmp_path / "test_mem.db"))
    mem.remember_fact("role", "AI Engineer")
    assert mem.recall_fact("role") == "AI Engineer"
    assert "AI Engineer" in mem.facts_as_context_block()

    mem.log_message("user", "hello")
    mem.log_message("assistant", "hi")
    history = mem.recent_history(limit=5)
    assert [m["role"] for m in history] == ["user", "assistant"]
