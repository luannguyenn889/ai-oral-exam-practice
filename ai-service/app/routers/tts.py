"""Router cung cấp API đọc văn bản thành giọng nói tiếng Việt miễn phí (Edge TTS)."""

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from app.routers.rag_access import ai_access
from app.schemas.tts_schema import TtsSynthesizeRequest, TtsVoiceOption, TtsVoicesResponse
from app.services import tts_service
from app.services.rate_limit import rate_limit

router = APIRouter(prefix="/ai/tts", tags=["tts"])


@router.get("/voices", response_model=TtsVoicesResponse)
def list_tts_voices() -> TtsVoicesResponse:
    """Trả về danh sách giọng đọc tiếng Việt Neural được hỗ trợ."""
    return TtsVoicesResponse(
        default_voice=tts_service.resolve_tts_voice(),
        voices=[TtsVoiceOption(**v) for v in tts_service.AVAILABLE_TTS_VOICES],
    )


@router.post("", dependencies=[*ai_access("speech"), rate_limit("tts")])
async def synthesize_tts_audio(request: TtsSynthesizeRequest) -> Response:
    """Tổng hợp văn bản thành luồng âm thanh MP3 qua Microsoft Edge TTS."""
    try:
        audio_bytes, voice_used, cache_hit = await tts_service.synthesize_speech(
            text=request.text,
            voice=request.voice,
            rate=request.rate,
        )
        return Response(
            content=audio_bytes,
            media_type="audio/mpeg",
            headers={
                "Content-Disposition": 'inline; filename="feedback.mp3"',
                "Cache-Control": "public, max-age=86400",
                "X-TTS-Voice": voice_used,
                "X-TTS-Cache": "HIT" if cache_hit else "MISS",
            },
        )
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve)) from ve
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Không thể tổng hợp giọng nói từ Edge TTS: {exc}",
        ) from exc
