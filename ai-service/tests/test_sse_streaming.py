"""Unit tests cho hai endpoint SSE streaming: nhận dạng giọng nói và chấm điểm."""

from __future__ import annotations

import json
from unittest.mock import patch

from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.main import app
from app.routers import rag_access
from app.services import rag_service, stt_service

client = TestClient(app)


def _parse_sse_events(body: str) -> list[tuple[str, dict]]:
    events: list[tuple[str, dict]] = []
    current_event = "message"
    data_lines: list[str] = []

    for raw_line in body.splitlines():
        line = raw_line.strip("\r")
        if not line:
            if data_lines:
                events.append((current_event, json.loads("\n".join(data_lines))))
                current_event = "message"
                data_lines = []
            continue
        if line.startswith("event:"):
            current_event = line[len("event:") :].strip()
        elif line.startswith("data:"):
            data_lines.append(line[len("data:") :].strip())

    if data_lines:
        events.append((current_event, json.loads("\n".join(data_lines))))
    return events


def test_transcription_stream_emits_stages_and_result():
    with patch.object(stt_service, "has_gemini_api_key", return_value=False):
        resp = client.post(
            "/ai/transcriptions/upload/stream",
            files={"file": ("sample.webm", b"fake-audio-bytes", "audio/webm")},
            data={
                "course_id": "CNPM",
                "session_id": "session-1",
                "question_text": "Trình bày 4 tính chất của OOP",
                "stt_provider": "mock",
                "enable_spell_correction": "true",
            },
        )

    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/event-stream")
    events = _parse_sse_events(resp.text)
    event_names = [name for name, _ in events]
    assert event_names == ["stage", "stage", "result"]
    assert events[0][1]["stage"] == "transcribing"
    assert events[0][1]["provider"] == "mock"
    assert events[1][1]["stage"] == "correcting"
    result_payload = events[2][1]
    assert "raw_transcript" in result_payload
    assert "corrected_transcript" in result_payload
    assert result_payload["stt_model"] == "mock-stt"


def test_transcription_stream_skips_correcting_when_disabled():
    resp = client.post(
        "/ai/transcriptions/upload/stream",
        files={"file": ("sample.webm", b"fake-audio-bytes", "audio/webm")},
        data={
            "course_id": "CNPM",
            "stt_provider": "mock",
            "enable_spell_correction": "false",
        },
    )

    assert resp.status_code == 200
    events = _parse_sse_events(resp.text)
    assert [name for name, _ in events] == ["stage", "result"]
    assert events[0][1]["stage"] == "transcribing"
    assert events[1][1]["correction_model"] == "disabled"


def test_transcription_stream_emits_error_event_on_failure():
    with patch.object(
        stt_service,
        "transcribe_with_groq",
        side_effect=ValueError("File âm thanh không hợp lệ."),
    ):
        resp = client.post(
            "/ai/transcriptions/upload/stream",
            files={"file": ("sample.webm", b"fake-audio-bytes", "audio/webm")},
            data={
                "course_id": "CNPM",
                "stt_provider": "groq",
            },
        )

    assert resp.status_code == 200
    events = _parse_sse_events(resp.text)
    assert [name for name, _ in events] == ["stage", "error"]
    assert events[0][1]["stage"] == "transcribing"
    assert events[1][1]["code"] == 400
    assert "không hợp lệ" in events[1][1]["message"]


def test_transcription_stream_checks_course_access_before_streaming(monkeypatch):
    captured = {}

    async def deny(request):
        captured["operation"] = request.state.ai_operation
        captured["course"] = request.state.ai_course
        raise HTTPException(403, "Không có quyền truy cập học phần.")

    monkeypatch.setattr(rag_access, "require_ai_access", deny)

    resp = client.post(
        "/ai/transcriptions/upload/stream",
        files={"file": ("sample.webm", b"fake-audio-bytes", "audio/webm")},
        data={"course_id": "CNPM", "stt_provider": "mock"},
    )

    assert resp.status_code == 403
    assert captured == {"operation": "read", "course": "CNPM"}


def test_evaluation_stream_emits_rag_rubric_citations_and_result():
    with patch.object(rag_service, "query_relevant_chunks", return_value=[]):
        resp = client.post(
            "/ai/evaluations/stream",
            json={
                "session_id": "session-eval-1",
                "course_id": "CNPM",
                "question": "Kiểm thử tích hợp là gì?",
                "transcript": "Kiểm thử tích hợp kiểm tra sự phối hợp giữa các module.",
                "llm_model": "mock",
                "rag_config": {"enabled": True, "top_k": 3},
            },
        )

    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/event-stream")
    events = _parse_sse_events(resp.text)
    assert [name for name, _ in events] == ["stage", "stage", "stage", "result"]
    assert [payload["stage"] for _, payload in events[:3]] == [
        "retrieving_rag",
        "grading_rubric",
        "verifying_citations",
    ]
    result = events[3][1]
    assert result["max_score"] == 10.0
    assert len(result["criteria"]) == 2
    assert result["metadata"]["llm_model"] == "mock"


def test_evaluation_stream_skips_rag_stage_when_disabled():
    resp = client.post(
        "/ai/evaluations/stream",
        json={
            "session_id": "session-eval-2",
            "course_id": "CNPM",
            "question": "Kiểm thử tích hợp là gì?",
            "transcript": "Kiểm thử tích hợp kiểm tra sự phối hợp giữa các module.",
            "llm_model": "mock",
            "rag_config": {"enabled": False},
        },
    )

    assert resp.status_code == 200
    events = _parse_sse_events(resp.text)
    assert [name for name, _ in events] == ["stage", "stage", "result"]
    assert [payload["stage"] for _, payload in events[:2]] == [
        "grading_rubric",
        "verifying_citations",
    ]


def test_evaluation_stream_checks_access_before_streaming(monkeypatch):
    async def deny(request):
        raise HTTPException(401, "Bạn cần đăng nhập.")

    monkeypatch.setattr(rag_access, "require_ai_access", deny)

    resp = client.post(
        "/ai/evaluations/stream",
        json={
            "session_id": "session-eval-3",
            "course_id": "CNPM",
            "question": "Câu hỏi?",
            "transcript": "Trả lời.",
            "llm_model": "mock",
        },
    )

    assert resp.status_code == 401
