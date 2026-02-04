import hashlib
import logging
import json
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import Optional, List, Dict, Any
from ..database import get_db
from ..models import Summary, SummaryFeedback, SummarizationLog, Conversation
from ..schemas import (
    SummarizeRequest,
    SummarizeResponse,
    SummaryMetadata,
    ABTestRequest,
    ABTestResponse,
    ABTestSummary,
    FeedbackSubmission,
    FeedbackResponse,
    SummaryResponse,
    SummarizationStats
)
from ..services.summarizer_service import summarizer_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/summarize", tags=["Summarization"])


def _hash_text(text: str) -> str:
    """Create hash of text for matching in feedback"""
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def _should_trigger_ab_test(db: Session) -> bool:
    """
    Determine if we should trigger an A/B test.
    Strategy: Every 5th summarization request gets A/B test
    """
    total_summaries = db.query(func.count(Summary.id)).scalar()
    
    # Trigger A/B test every 10 summaries
    # You can adjust this logic based on your needs
    if total_summaries % 1 == 0:
        logger.info(f"🎲 Triggering A/B test (total summaries: {total_summaries})")
        return True
    return False


# ============ Main Summarization Endpoints ============

@router.post("/", response_model=SummarizeResponse)
def summarize_text(
    request: SummarizeRequest,
    db: Session = Depends(get_db)
):
    """
    Generate a summary for Arabic text OR handle chat with context.
    """
    # Check if we should do A/B test automatically (skip for chat mode)
    if request.mode != "chat" and _should_trigger_ab_test(db):
        logger.info("🔀 Auto-redirecting to A/B test")
        ab_request = ABTestRequest(
            text=request.text,
            mode=request.mode,
            conversation_id=request.conversation_id
        )
        # Actually call the A/B test endpoint
        return ab_test_summarization(ab_request, db)
    
    # Validate conversation exists if provided
    if request.conversation_id:
        conversation = db.query(Conversation).filter(
            Conversation.id == request.conversation_id
        ).first()
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
    
    # ✅ NEW: Convert Pydantic models to dicts for the service
    conversation_history = None
    if request.conversation_history:
        conversation_history = [
            {
                "role": msg.role,
                "content": msg.content
            }
            for msg in request.conversation_history
        ]
    
    # ✅ UPDATED: Pass conversation history and focus flag to service
    summary_text, error, processing_time_ms, metainfo = summarizer_service.summarize(
        text=request.text,
        mode=request.mode,
        temperature=request.temperature,
        top_p=request.top_p,
        conversation_history=conversation_history,           # ✅ NEW
        focus_on_last_summary=request.focus_on_last_summary  # ✅ NEW
    )
    
    # Log the request
    log_entry = SummarizationLog(
        input_word_count=len(request.text.split()),
        mode=request.mode,
        success=error is None,
        output_word_count=len(summary_text.split()) if summary_text else None,
        processing_time_ms=processing_time_ms,
        chunks_processed=metainfo.get("chunks_processed") if metainfo else None,
        error_message=error,
        is_ab_test=False
    )
    db.add(log_entry)
    db.commit()
    
    if error:
        return SummarizeResponse(
            success=False,
            error=error,
            processing_time_ms=processing_time_ms
        )
    
    # ✅ UPDATED: Only save to database for non-chat or important chat responses
    if request.mode != "chat" or request.focus_on_last_summary:
        db_summary = Summary(
            conversation_id=request.conversation_id,
            input_text=request.text,
            input_word_count=metainfo["input_words"],
            mode=request.mode,
            summary_text=summary_text,
            output_word_count=metainfo["output_words"],
            processing_time_ms=processing_time_ms,
            chunks_processed=metainfo["chunks_processed"],
            temperature=request.temperature,
            top_p=request.top_p,
            metainfo=metainfo,
            is_ab_test=False
        )
        db.add(db_summary)
        db.commit()
        db.refresh(db_summary)
        
        logger.info(f"✅ Summary saved with ID: {db_summary.id}")
        summary_id = db_summary.id
    else:
        summary_id = None
    
    return SummarizeResponse(
        success=True,
        summary=summary_text,
        processing_time_ms=processing_time_ms,
        metainfo=SummaryMetadata(**metainfo) if metainfo else None,
        summary_id=summary_id
    )


@router.post("/stream")
async def summarize_text_streaming(request: SummarizeRequest):
    """
    Stream summary generation token by token using Server-Sent Events.
    """
    # Convert Pydantic models to dicts for the service
    conversation_history = None
    if request.conversation_history:
        conversation_history = [
            {"role": msg.role, "content": msg.content}
            for msg in request.conversation_history
        ]
    
    def generate():
        try:
            for token in summarizer_service.summarize_streaming(
                text=request.text,
                mode=request.mode,
                temperature=request.temperature,
                top_p=request.top_p,
                conversation_history=conversation_history,
                focus_on_last_summary=request.focus_on_last_summary
            ):
                # Check for error messages
                if token.startswith("[ERROR]"):
                    yield f"data: {json.dumps({'error': token[7:].strip()})}\n\n"
                    return
                yield f"data: {json.dumps({'token': token})}\n\n"
            
            # Send completion signal
            yield f"data: {json.dumps({'done': True})}\n\n"
        except Exception as e:
            logger.error(f"Streaming error: {e}")
            yield f"data: {json.dumps({'error': str(e)})}\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@router.post("/ab-test", response_model=ABTestResponse)
def ab_test_summarization(
    request: ABTestRequest,
    db: Session = Depends(get_db)
):
    """
    Generate two candidate summaries (A and B) for user comparison.
    
    This is used for collecting preference data for future DPO/RL fine-tuning.
    The two summaries use different temperature settings to create variation.
    """
    # Validate conversation exists if provided
    if request.conversation_id:
        conversation = db.query(Conversation).filter(
            Conversation.id == request.conversation_id
        ).first()
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
    
    # Generate two summaries
    result, error, processing_time_ms = summarizer_service.generate_two_summaries(
        text=request.text,
        mode=request.mode
    )
    
    # Log the A/B test request
    log_entry = SummarizationLog(
        input_word_count=len(request.text.split()),
        mode=request.mode,
        success=error is None,
        processing_time_ms=processing_time_ms,
        error_message=error,
        is_ab_test=True
    )
    db.add(log_entry)
    db.commit()
    
    if error:
        return ABTestResponse(
            success=False,
            error=error,
            processing_time_ms=processing_time_ms
        )
    
    # Generate unique pair ID for linking the two summaries
    ab_test_pair_id = int(hashlib.md5(
        f"{request.text[:100]}{request.mode}".encode()
    ).hexdigest()[:8], 16)
    
    # Save Summary A
    summary_a = Summary(
        conversation_id=request.conversation_id,
        input_text=request.text,
        input_word_count=result["metadata_a"]["input_words"],
        mode=request.mode,
        summary_text=result["summary_a"],
        output_word_count=result["metadata_a"]["output_words"],
        processing_time_ms=processing_time_ms // 2,
        chunks_processed=result["metadata_a"]["chunks_processed"],
        temperature=result["metadata_a"]["temperature"],
        top_p=result["metadata_a"]["top_p"],
        metainfo=result["metadata_a"],
        is_ab_test=True,
        ab_test_pair_id=ab_test_pair_id
    )
    db.add(summary_a)
    
    # Save Summary B
    summary_b = Summary(
        conversation_id=request.conversation_id,
        input_text=request.text,
        input_word_count=result["metadata_b"]["input_words"],
        mode=request.mode,
        summary_text=result["summary_b"],
        output_word_count=result["metadata_b"]["output_words"],
        processing_time_ms=processing_time_ms // 2,
        chunks_processed=result["metadata_b"]["chunks_processed"],
        temperature=result["metadata_b"]["temperature"],
        top_p=result["metadata_b"]["top_p"],
        metainfo=result["metadata_b"],
        is_ab_test=True,
        ab_test_pair_id=ab_test_pair_id
    )
    db.add(summary_b)
    
    db.commit()
    db.refresh(summary_a)
    db.refresh(summary_b)
    
    logger.info(f"✅ A/B test summaries saved (pair_id: {ab_test_pair_id})")
    logger.info(f"   Summary A ID: {summary_a.id} (temp={summary_a.temperature})")
    logger.info(f"   Summary B ID: {summary_b.id} (temp={summary_b.temperature})")
    
    return ABTestResponse(
        success=True,
        summary_a=ABTestSummary(
            summary_id=summary_a.id,
            summary_text=result["summary_a"],
            metadata=SummaryMetadata(**result["metadata_a"])
        ),
        summary_b=ABTestSummary(
            summary_id=summary_b.id,
            summary_text=result["summary_b"],
            metadata=SummaryMetadata(**result["metadata_b"])
        ),
        ab_test_pair_id=ab_test_pair_id,
        processing_time_ms=processing_time_ms
    )

@router.post("/feedback", response_model=FeedbackResponse)
def submit_feedback(
    feedback: FeedbackSubmission,
    db: Session = Depends(get_db)
):
    """
    Submit user preference for A/B test summaries.
    
    If feedback already exists for this A/B test pair, it will be updated
    with the new selection.
    
    This data is stored for future DPO (Direct Preference Optimization) or 
    RL (Reinforcement Learning) fine-tuning.
    """
    # Validate that both summaries exist
    chosen_summary = db.query(Summary).filter(Summary.id == feedback.chosen_summary_id).first()
    rejected_summary = db.query(Summary).filter(Summary.id == feedback.rejected_summary_id).first()
    
    if not chosen_summary:
        raise HTTPException(status_code=404, detail="Chosen summary not found")
    if not rejected_summary:
        raise HTTPException(status_code=404, detail="Rejected summary not found")
    
    # Verify they are from the same A/B test
    if chosen_summary.ab_test_pair_id != feedback.ab_test_pair_id:
        raise HTTPException(status_code=400, detail="Chosen summary does not match A/B test pair")
    if rejected_summary.ab_test_pair_id != feedback.ab_test_pair_id:
        raise HTTPException(status_code=400, detail="Rejected summary does not match A/B test pair")
    
    # Check if feedback already exists for this pair
    existing_feedback = db.query(SummaryFeedback).filter(
        SummaryFeedback.ab_test_pair_id == feedback.ab_test_pair_id
    ).first()
    
    if existing_feedback:
        # UPDATE existing feedback instead of rejecting
        logger.info(f"🔄 Updating existing feedback (ID: {existing_feedback.id})")
        
        existing_feedback.chosen_summary_id = feedback.chosen_summary_id
        existing_feedback.rejected_summary_id = feedback.rejected_summary_id
        existing_feedback.chosen_text = chosen_summary.summary_text
        existing_feedback.rejected_text = rejected_summary.summary_text
        existing_feedback.chosen_temperature = chosen_summary.temperature
        existing_feedback.chosen_top_p = chosen_summary.top_p
        existing_feedback.rejected_temperature = rejected_summary.temperature
        existing_feedback.rejected_top_p = rejected_summary.top_p
        existing_feedback.rating = feedback.rating
        existing_feedback.comment = feedback.comment
        
        db.commit()
        db.refresh(existing_feedback)
        
        logger.info(f"✅ Feedback updated (ID: {existing_feedback.id})")
        logger.info(f"   New Chosen: Summary {feedback.chosen_summary_id}")
        logger.info(f"   New Rejected: Summary {feedback.rejected_summary_id}")
        
        return FeedbackResponse(
            success=True,
            message="Feedback updated successfully. Thank you for helping improve our model!",
            feedback_id=existing_feedback.id
        )
    
    # CREATE new feedback record if it doesn't exist
    feedback_record = SummaryFeedback(
        chosen_summary_id=feedback.chosen_summary_id,
        rejected_summary_id=feedback.rejected_summary_id,
        ab_test_pair_id=feedback.ab_test_pair_id,
        mode=chosen_summary.mode,
        input_text_hash=_hash_text(chosen_summary.input_text),
        input_text=chosen_summary.input_text,
        chosen_text=chosen_summary.summary_text,
        rejected_text=rejected_summary.summary_text,
        chosen_temperature=chosen_summary.temperature,
        chosen_top_p=chosen_summary.top_p,
        rejected_temperature=rejected_summary.temperature,
        rejected_top_p=rejected_summary.top_p,
        rating=feedback.rating,
        comment=feedback.comment
    )
    
    db.add(feedback_record)
    db.commit()
    db.refresh(feedback_record)
    
    logger.info(f"✅ Feedback recorded (ID: {feedback_record.id})")
    logger.info(f"   Chosen: Summary {feedback.chosen_summary_id}")
    logger.info(f"   Rejected: Summary {feedback.rejected_summary_id}")
    
    return FeedbackResponse(
        success=True,
        message="Feedback recorded successfully. Thank you for helping improve our model!",
        feedback_id=feedback_record.id
    )

# ============ History & Analytics Endpoints ============

@router.get("/history", response_model=List[SummaryResponse])
def get_summary_history(
    conversation_id: Optional[int] = None,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """
    Get summary history, optionally filtered by conversation.
    """
    query = db.query(Summary)
    
    if conversation_id:
        query = query.filter(Summary.conversation_id == conversation_id)
    
    summaries = query.order_by(Summary.created_at.desc()).limit(limit).all()
    return summaries


@router.get("/history/{summary_id}", response_model=SummaryResponse)
def get_summary_by_id(
    summary_id: int,
    db: Session = Depends(get_db)
):
    """Get a specific summary by ID"""
    summary = db.query(Summary).filter(Summary.id == summary_id).first()
    if not summary:
        raise HTTPException(status_code=404, detail="Summary not found")
    return summary


@router.get("/stats", response_model=SummarizationStats)
def get_summarization_stats(db: Session = Depends(get_db)):
    """
    Get statistics about summarization usage and A/B testing.
    """
    total_summaries = db.query(func.count(Summary.id)).scalar()
    ab_tests = db.query(func.count(Summary.id)).filter(Summary.is_ab_test == True).scalar()
    feedback_count = db.query(func.count(SummaryFeedback.id)).scalar()
    
    # Average processing time
    avg_time = db.query(func.avg(Summary.processing_time_ms)).scalar()
    
    # Mode distribution
    mode_counts = db.query(
        Summary.mode, 
        func.count(Summary.id)
    ).group_by(Summary.mode).all()
    mode_distribution = {mode: count for mode, count in mode_counts}
    
    # Average compression ratio
    avg_compression = db.query(
        func.avg(Summary.input_word_count / Summary.output_word_count)
    ).scalar()
    
    return SummarizationStats(
        total_summaries=total_summaries or 0,
        ab_tests_conducted=ab_tests or 0,
        feedback_collected=feedback_count or 0,
        avg_processing_time_ms=float(avg_time) if avg_time else None,
        mode_distribution=mode_distribution,
        avg_compression_ratio=float(avg_compression) if avg_compression else None
    )


@router.get("/feedback/export")
def export_feedback_for_training(
    limit: int = 1000,
    format: str = "dpo",
    db: Session = Depends(get_db)
):
    """
    Export feedback data in format suitable for DPO/RL training.
    
    Formats:
    - "dpo": Ready for HuggingFace TRL DPOTrainer (prompt, chosen, rejected)
    - "raw": Full data with all metadata
    
    Returns JSON with chosen/rejected pairs and metadata.
    """
    feedback_records = db.query(SummaryFeedback).order_by(
        SummaryFeedback.created_at.desc()
    ).limit(limit).all()
    
    training_data = []
    for record in feedback_records:
        if format == "dpo":
            training_data.append({
                "prompt": record.input_text,
                "chosen": record.chosen_text,
                "rejected": record.rejected_text,
            })
        else:
            training_data.append({
                "prompt": {
                    "input_text": record.input_text,
                    "mode": record.mode,
                    "input_text_hash": record.input_text_hash
                },
                "chosen": {
                    "text": record.chosen_text,
                    "temperature": record.chosen_temperature,
                    "top_p": record.chosen_top_p
                },
                "rejected": {
                    "text": record.rejected_text,
                    "temperature": record.rejected_temperature,
                    "top_p": record.rejected_top_p
                },
                "rating": record.rating,
                "comment": record.comment,
                "timestamp": record.created_at.isoformat()
            })
    
    logger.info(f"📤 Exported {len(training_data)} feedback records for training (format: {format})")
    
    return {
        "total_records": len(training_data),
        "format": format,
        "data": training_data
    }


# ============ Service Management Endpoints ============

@router.get("/status")
def get_summarizer_status():
    """Get status of the summarization service"""
    return summarizer_service.get_device_info()


@router.post("/load-model")
def load_model():
    """Manually trigger model loading (useful for warming up)"""
    try:
        summarizer_service.load_model()
        return {
            "success": True,
            "message": "Summarizer model loaded successfully",
            **summarizer_service.get_device_info()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load model: {str(e)}")