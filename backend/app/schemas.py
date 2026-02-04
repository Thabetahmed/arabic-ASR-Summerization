from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


# ============ Enums ============

class SummaryMode(str, Enum):
    """Available summarization modes"""
    detailed = "detailed"
    short = "short"
    bullets = "bullets"


# ============ Conversation Schemas ============

class ConversationBase(BaseModel):
    title: Optional[str] = "New Conversation"


class ConversationCreate(ConversationBase):
    pass


class ConversationUpdate(BaseModel):
    title: Optional[str] = None


class ConversationResponse(ConversationBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ============ Message Schemas ============

class MessageBase(BaseModel):
    content: str
    is_user: bool = True


class MessageCreate(MessageBase):
    audio_path: Optional[str] = None
    original_audio_filename: Optional[str] = None


class MessageResponse(MessageBase):
    id: int
    conversation_id: int
    audio_path: Optional[str] = None
    original_audio_filename: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class ConversationWithMessages(ConversationResponse):
    messages: List[MessageResponse] = []

    class Config:
        from_attributes = True


# ============ Transcription Schemas ============

class TranscriptionResponse(BaseModel):
    success: bool
    text: Optional[str] = None
    error: Optional[str] = None
    processing_time_ms: Optional[int] = None
    audio_duration_seconds: Optional[float] = None


class TranscriptionRequest(BaseModel):
    audio_path: str


# ============ Summarization Schemas ============

# ✅ NEW: Chat message schema for conversation history
class ChatMessage(BaseModel):
    role: str = Field(..., pattern="^(user|assistant)$")
    content: str


# ✅ UPDATED: Added conversation_history and focus_on_last_summary
class SummarizeRequest(BaseModel):
    """Request for single summary generation or chat"""
    mode: str = Field(default="detailed", description="Summarization mode")
    text: str = Field(..., min_length=1, description="Arabic text to summarize or chat message")
    conversation_id: Optional[int] = Field(None, description="Optional conversation ID")
    temperature: Optional[float] = Field(0.15, ge=0.0, le=2.0, description="Generation temperature")
    top_p: Optional[float] = Field(0.85, ge=0.0, le=1.0, description="Nucleus sampling parameter")
    conversation_history: Optional[List[ChatMessage]] = Field(None, description="Chat history for context")  # ✅ NEW
    focus_on_last_summary: Optional[bool] = Field(False, description="Whether to focus on the last summary")  # ✅ NEW
    
    @validator('mode')
    def validate_mode(cls, v):
        """Validate mode is one of the allowed values"""
        allowed_modes = ["detailed", "short", "bullets", "chat"]
        if v not in allowed_modes:
            raise ValueError(f"Mode must be one of: {allowed_modes}")
        return v
    
    @validator('text')
    def validate_word_count(cls, v, values):
        """Skip word count validation for chat mode"""
        mode = values.get('mode', 'detailed')
        
        if mode != "chat":
            word_count = len(v.split())
            if word_count < 30:
                raise ValueError(f"Text must have at least 30 words (got {word_count})")
        
        return v


class SummaryMetadata(BaseModel):
    """Metadata about the summarization process"""
    input_words: int
    output_words: int
    chunks_processed: int
    mode: str
    temperature: float
    top_p: float


class SummarizeResponse(BaseModel):
    """Response for single summary generation"""
    success: bool
    summary: Optional[str] = None
    error: Optional[str] = None
    processing_time_ms: int
    metainfo: Optional[SummaryMetadata] = None
    summary_id: Optional[int] = None


class ABTestRequest(BaseModel):
    """Request for A/B test summary generation"""
    text: str = Field(..., min_length=30, description="Arabic text to summarize")
    mode: str = Field(default="detailed", description="Summarization mode")
    conversation_id: Optional[int] = Field(None, description="Optional conversation ID")
    
    @validator('text')
    def validate_word_count(cls, v):
        word_count = len(v.split())
        if word_count < 30:
            raise ValueError(f"Text must have at least 30 words (got {word_count})")
        return v
    
    @validator('mode')
    def validate_mode(cls, v):
        """Validate mode is one of the allowed values"""
        allowed_modes = ["detailed", "short", "bullets"]
        if v not in allowed_modes:
            raise ValueError(f"Mode must be one of: {allowed_modes}")
        return v


class ABTestSummary(BaseModel):
    """Single summary in A/B test"""
    summary_id: int
    summary_text: str
    metadata: SummaryMetadata


class ABTestResponse(BaseModel):
    """Response for A/B test with two candidate summaries"""
    success: bool
    summary_a: Optional[ABTestSummary] = None
    summary_b: Optional[ABTestSummary] = None
    ab_test_pair_id: Optional[int] = None
    error: Optional[str] = None
    processing_time_ms: int


class FeedbackSubmission(BaseModel):
    """User feedback submission for A/B test"""
    ab_test_pair_id: int = Field(..., description="ID linking the two summaries")
    chosen_summary_id: int = Field(..., description="ID of the preferred summary")
    rejected_summary_id: int = Field(..., description="ID of the rejected summary")
    rating: Optional[int] = Field(None, ge=1, le=5, description="Optional 1-5 rating")
    comment: Optional[str] = Field(None, max_length=1000, description="Optional comment")


class FeedbackResponse(BaseModel):
    """Response after submitting feedback"""
    success: bool
    message: str
    feedback_id: Optional[int] = None


# ============ Summary Database Schemas ============

class SummaryBase(BaseModel):
    """Base summary schema"""
    input_text: str
    mode: str
    summary_text: str


class SummaryCreate(SummaryBase):
    """Schema for creating a summary in database"""
    conversation_id: Optional[int] = None
    input_word_count: int
    output_word_count: int
    processing_time_ms: int
    chunks_processed: int
    temperature: float
    top_p: float
    metainfo: Optional[Dict[str, Any]] = None
    is_ab_test: bool = False
    ab_test_pair_id: Optional[int] = None


class SummaryResponse(SummaryBase):
    """Schema for summary response from database"""
    id: int
    conversation_id: Optional[int]
    input_word_count: int
    output_word_count: int
    processing_time_ms: Optional[int]
    chunks_processed: int
    temperature: float
    top_p: float
    is_ab_test: bool
    ab_test_pair_id: Optional[int]
    created_at: datetime

    class Config:
        from_attributes = True


class SummaryWithFeedback(SummaryResponse):
    """Summary with optional feedback"""
    feedback: Optional['FeedbackResponse'] = None

    class Config:
        from_attributes = True


# ============ Analytics Schemas ============

class SummarizationStats(BaseModel):
    """Statistics about summarization usage"""
    total_summaries: int
    ab_tests_conducted: int
    feedback_collected: int
    avg_processing_time_ms: Optional[float]
    mode_distribution: Dict[str, int]
    avg_compression_ratio: Optional[float]