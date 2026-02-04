from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey, Float, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .database import Base


class Conversation(Base):
    """Represents a chat conversation/session"""
    __tablename__ = "conversations"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), default="New Conversation")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")
    summaries = relationship("Summary", back_populates="conversation", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Conversation(id={self.id}, title='{self.title}')>"


class Message(Base):
    """Represents a single message in a conversation"""
    __tablename__ = "messages"
    
    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False)
    content = Column(Text, nullable=False)
    is_user = Column(Boolean, default=True)
    audio_path = Column(String(500), nullable=True)
    original_audio_filename = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationship
    conversation = relationship("Conversation", back_populates="messages")
    
    def __repr__(self):
        return f"<Message(id={self.id}, conversation_id={self.conversation_id})>"


class TranscriptionLog(Base):
    """Logs all transcription requests for debugging/analytics"""
    __tablename__ = "transcription_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    audio_filename = Column(String(255), nullable=False)
    audio_duration_seconds = Column(Integer, nullable=True)
    transcribed_text = Column(Text, nullable=True)
    success = Column(Boolean, default=True)
    error_message = Column(Text, nullable=True)
    processing_time_ms = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    def __repr__(self):
        return f"<TranscriptionLog(id={self.id}, success={self.success})>"


class Summary(Base):
    """Stores generated summaries for conversations"""
    __tablename__ = "summaries"
    
    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False)
    
    # Input text and configuration
    input_text = Column(Text, nullable=False)
    input_word_count = Column(Integer, nullable=False)
    mode = Column(String(50), nullable=False)  # detailed, short, bullets
    
    # Generated summary
    summary_text = Column(Text, nullable=False)
    output_word_count = Column(Integer, nullable=False)
    
    # Processing metainfo
    processing_time_ms = Column(Integer, nullable=True)
    chunks_processed = Column(Integer, default=1)
    temperature = Column(Float, default=0.15)
    top_p = Column(Float, default=0.85)
    metainfo = Column(JSON, nullable=True)  # Additional metainfo
    
    # A/B testing tracking
    is_ab_test = Column(Boolean, default=False)
    ab_test_pair_id = Column(Integer, nullable=True)  # Links paired summaries
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    conversation = relationship("Conversation", back_populates="summaries")
    feedback = relationship("SummaryFeedback", back_populates="summary", cascade="all, delete-orphan", uselist=False)
    
    def __repr__(self):
        return f"<Summary(id={self.id}, mode='{self.mode}', is_ab_test={self.is_ab_test})>"


class SummaryFeedback(Base):
    """Stores user preferences for A/B testing (for future DPO/RL training)"""
    __tablename__ = "summary_feedback"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Which summary was chosen
    chosen_summary_id = Column(Integer, ForeignKey("summaries.id"), nullable=False)
    rejected_summary_id = Column(Integer, nullable=False)  # ID of the other summary
    
    # AB test pair tracking
    ab_test_pair_id = Column(Integer, nullable=False, index=True)
    
    # User feedback details
    mode = Column(String(50), nullable=False)
    input_text_hash = Column(String(64), nullable=True)  # Hash for matching original input
    input_text = Column(Text, nullable=False)  # Full input text for DPO training
    
    # Chosen vs rejected summaries (stored for DPO training)
    chosen_text = Column(Text, nullable=False)
    rejected_text = Column(Text, nullable=False)
    
    # Chosen vs rejected parameters
    chosen_temperature = Column(Float, nullable=True)
    chosen_top_p = Column(Float, nullable=True)
    rejected_temperature = Column(Float, nullable=True)
    rejected_top_p = Column(Float, nullable=True)
    
    # Optional: explicit rating or comment
    rating = Column(Integer, nullable=True)  # 1-5 scale
    comment = Column(Text, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationship
    summary = relationship("Summary", back_populates="feedback")
    
    def __repr__(self):
        return f"<SummaryFeedback(id={self.id}, ab_test_pair_id={self.ab_test_pair_id})>"


class SummarizationLog(Base):
    """Logs all summarization requests for analytics and monitoring"""
    __tablename__ = "summarization_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Request details
    input_word_count = Column(Integer, nullable=False)
    mode = Column(String(50), nullable=False)
    
    # Result
    success = Column(Boolean, default=True)
    output_word_count = Column(Integer, nullable=True)
    processing_time_ms = Column(Integer, nullable=True)
    chunks_processed = Column(Integer, nullable=True)
    
    # Error tracking
    error_message = Column(Text, nullable=True)
    
    # A/B test tracking
    is_ab_test = Column(Boolean, default=False)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    def __repr__(self):
        return f"<SummarizationLog(id={self.id}, success={self.success}, is_ab_test={self.is_ab_test})>"