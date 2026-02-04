import os
import uuid
import logging
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from sqlalchemy.orm import Session

from ..config import UPLOAD_DIR, ALLOWED_AUDIO_EXTENSIONS, MAX_AUDIO_SIZE_MB
from ..database import get_db
from ..models import TranscriptionLog
from ..schemas import TranscriptionResponse
from ..services.whisper_service import whisper_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/transcribe", tags=["Transcription"])


def validate_audio_file(file: UploadFile) -> None:
    """Validate the uploaded audio file"""
    # Check file extension
    file_ext = Path(file.filename).suffix.lower()
    if file_ext not in ALLOWED_AUDIO_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed types: {', '.join(ALLOWED_AUDIO_EXTENSIONS)}"
        )


@router.post("/", response_model=TranscriptionResponse)
async def transcribe_audio(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    Upload an audio file and get Arabic transcription.
    
    Supported formats: .wav, .mp3, .m4a, .webm, .ogg, .flac
    """
    # Validate file
    validate_audio_file(file)
    
    # Generate unique filename
    file_ext = Path(file.filename).suffix.lower()
    unique_filename = f"{uuid.uuid4()}{file_ext}"
    file_path = UPLOAD_DIR / unique_filename
    
    try:
        # Save uploaded file
        logger.info(f"📁 Saving uploaded file: {unique_filename}")
        content = await file.read()
        
        # Check file size
        file_size_mb = len(content) / (1024 * 1024)
        if file_size_mb > MAX_AUDIO_SIZE_MB:
            raise HTTPException(
                status_code=400,
                detail=f"File too large. Maximum size: {MAX_AUDIO_SIZE_MB}MB"
            )
        
        with open(file_path, "wb") as f:
            f.write(content)
        
        # Transcribe
        text, error, processing_time_ms, duration = whisper_service.transcribe(str(file_path))
        
        # Log transcription
        log_entry = TranscriptionLog(
            audio_filename=file.filename,
            audio_duration_seconds=int(duration) if duration else None,
            transcribed_text=text,
            success=error is None,
            error_message=error,
            processing_time_ms=processing_time_ms
        )
        db.add(log_entry)
        db.commit()
        
        if error:
            return TranscriptionResponse(
                success=False,
                error=error,
                processing_time_ms=processing_time_ms,
                audio_duration_seconds=duration
            )
        
        return TranscriptionResponse(
            success=True,
            text=text,
            processing_time_ms=processing_time_ms,
            audio_duration_seconds=duration
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error processing audio: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error processing audio: {str(e)}")
    
    finally:
        # Optionally clean up the file after processing
        # Uncomment if you don't want to keep audio files
        # if file_path.exists():
        #     os.remove(file_path)
        pass


@router.get("/status")
def get_transcription_status():
    """Get status of the transcription service"""
    return whisper_service.get_device_info()


@router.post("/load-model")
def load_model():
    """Manually trigger model loading (useful for warming up)"""
    try:
        whisper_service.load_model()
        return {
            "success": True,
            "message": "Model loaded successfully",
            **whisper_service.get_device_info()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load model: {str(e)}")
