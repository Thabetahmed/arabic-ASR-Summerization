import torch
import time
import logging
import subprocess
import os
from pathlib import Path
from typing import Optional, Tuple
from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor, pipeline
import librosa
import numpy as np

from ..config import WHISPER_MODEL_ID

logger = logging.getLogger(__name__)

# Base model for processor (your fine-tuned model may not have processor files)
BASE_PROCESSOR_ID = "openai/whisper-large-v3-turbo"

# Audio formats that need conversion to WAV
FORMATS_NEED_CONVERSION = {".m4a", ".mp4", ".aac", ".wma", ".opus", ".webm", ".ogg"}


class WhisperTranscriptionService:
    """Service for transcribing Arabic audio using the fine-tuned Whisper model"""
    
    _instance = None
    _initialized = False
    
    def __new__(cls):
        """Singleton pattern to avoid loading model multiple times"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if WhisperTranscriptionService._initialized:
            return
            
        self.model = None
        self.processor = None
        self.pipe = None
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.torch_dtype = torch.float16 if self.device == "cuda" else torch.float32
        
        logger.info(f"🎤 Whisper Service initialized (Device: {self.device})")
        WhisperTranscriptionService._initialized = True
    
    def load_model(self):
        """Load the Whisper model (lazy loading)"""
        if self.pipe is not None:
            logger.info("Model already loaded, skipping...")
            return
        
        logger.info(f"📥 Loading Whisper model: {WHISPER_MODEL_ID}")
        start_time = time.time()
        
        try:
            # Load model
            self.model = AutoModelForSpeechSeq2Seq.from_pretrained(
                WHISPER_MODEL_ID,
                torch_dtype=self.torch_dtype,
                low_cpu_mem_usage=True,
                use_safetensors=True
            )
            self.model.to(self.device)
            
            # Load processor from base model (fine-tuned models often don't include processor files)
            try:
                self.processor = AutoProcessor.from_pretrained(WHISPER_MODEL_ID)
                logger.info("✅ Loaded processor from fine-tuned model")
            except Exception as e:
                logger.warning(f"⚠️ Could not load processor from fine-tuned model: {e}")
                logger.info(f"📥 Loading processor from base model: {BASE_PROCESSOR_ID}")
                self.processor = AutoProcessor.from_pretrained(BASE_PROCESSOR_ID)
            
            # Create pipeline with optimized settings
            self.pipe = pipeline(
                "automatic-speech-recognition",
                model=self.model,
                tokenizer=self.processor.tokenizer,
                feature_extractor=self.processor.feature_extractor,
                chunk_length_s=30,
                stride_length_s=(5, 5),  # 5 second overlap to avoid word cuts
                batch_size=8,  # Smaller batch for better accuracy
                torch_dtype=self.torch_dtype,
                device=0 if self.device == "cuda" else -1,
            )
            
            load_time = time.time() - start_time
            logger.info(f"✅ Model loaded successfully in {load_time:.2f}s")
            
        except Exception as e:
            logger.error(f"❌ Failed to load model: {str(e)}")
            raise
    
    def get_audio_duration(self, audio_path: str) -> Optional[float]:
        """Get duration of audio file in seconds"""
        try:
            duration = librosa.get_duration(path=audio_path)
            return duration
        except Exception as e:
            logger.warning(f"Could not get audio duration: {e}")
            return None
    
    def _filter_hallucinations(self, text: str) -> str:
        """
        Detect and filter hallucinated/repetitive text.
        Common Whisper hallucinations include repeated phrases.
        """
        if not text:
            return ""
        
        # Known hallucination patterns (from training data leakage)
        KNOWN_HALLUCINATIONS = [
            "ترجمة نانسي",
            "نانسي قنقر",
            "ترجمة:",
            "شكراً للمشاهدة",
            "اشترك في القناة",
            "لا تنسى الاشتراك",
            "تابعونا",
        ]
        
        # Check for known hallucinations
        for pattern in KNOWN_HALLUCINATIONS:
            if pattern in text:
                # Count occurrences - if repeated, it's likely hallucination
                count = text.count(pattern)
                if count >= 2:
                    logger.warning(f"⚠️ Detected hallucination pattern: '{pattern}' x{count}")
                    return ""
        
        # Check for excessive repetition of any phrase
        words = text.split()
        if len(words) < 4:
            return text
        
        # Check for repeating n-grams (3-word phrases)
        ngram_size = 3
        ngrams = []
        for i in range(len(words) - ngram_size + 1):
            ngram = " ".join(words[i:i + ngram_size])
            ngrams.append(ngram)
        
        # If any 3-gram repeats more than 3 times, it's likely hallucination
        from collections import Counter
        ngram_counts = Counter(ngrams)
        for ngram, count in ngram_counts.most_common(5):
            if count >= 3:
                logger.warning(f"⚠️ Detected repetitive pattern: '{ngram}' x{count}")
                return ""
        
        return text
    
    def _convert_to_wav(self, audio_path: str) -> Tuple[str, bool]:
        """
        Convert audio file to WAV format using ffmpeg.
        Returns (path, was_converted) - if converted, caller should clean up the temp file.
        """
        file_ext = Path(audio_path).suffix.lower()
        
        if file_ext not in FORMATS_NEED_CONVERSION:
            return audio_path, False
        
        # Create temp WAV file path
        wav_path = audio_path.rsplit('.', 1)[0] + '_converted.wav'
        
        try:
            logger.info(f"🔄 Converting {file_ext} to WAV...")
            
            # Use ffmpeg to convert to WAV (16kHz, mono, 16-bit)
            cmd = [
                'ffmpeg', '-y',  # Overwrite output
                '-i', audio_path,  # Input file
                '-ar', '16000',  # Sample rate 16kHz (Whisper's native rate)
                '-ac', '1',  # Mono channel
                '-sample_fmt', 's16',  # 16-bit
                '-f', 'wav',  # Output format
                wav_path
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=60  # 60 second timeout
            )
            
            if result.returncode != 0:
                logger.error(f"FFmpeg error: {result.stderr}")
                return audio_path, False
            
            logger.info(f"✅ Converted to: {wav_path}")
            return wav_path, True
            
        except subprocess.TimeoutExpired:
            logger.error("FFmpeg conversion timed out")
            return audio_path, False
        except Exception as e:
            logger.error(f"Conversion failed: {e}")
            return audio_path, False

    def transcribe(self, audio_path: str) -> Tuple[Optional[str], Optional[str], int, Optional[float]]:
        """
        Transcribe an audio file to Arabic text.
        
        Args:
            audio_path: Path to the audio file
            
        Returns:
            Tuple of (transcribed_text, error_message, processing_time_ms, audio_duration)
        """
        start_time = time.time()
        
        # Validate file exists
        if not Path(audio_path).exists():
            return None, f"Audio file not found: {audio_path}", 0, None
        
        # Load model if not loaded
        if self.pipe is None:
            try:
                self.load_model()
            except Exception as e:
                return None, f"Failed to load model: {str(e)}", 0, None
        
        # Convert audio if needed (M4A, AAC, etc.)
        working_path, was_converted = self._convert_to_wav(audio_path)
        
        # Get audio duration (from converted file if applicable)
        duration = self.get_audio_duration(working_path)
        
        # Check minimum audio duration (avoid hallucinations on very short audio)
        MIN_AUDIO_DURATION = 1.0  # seconds
        if duration is not None and duration < MIN_AUDIO_DURATION:
            return None, f"الملف الصوتي قصير جداً ({duration:.1f} ثانية). الحد الأدنى {MIN_AUDIO_DURATION} ثانية.", 0, duration
        
        try:
            logger.info(f"🎙️ Transcribing: {working_path}")
            
            # Perform transcription with optimized settings for Arabic
            result = self.pipe(
                working_path,
                generate_kwargs={
                    "language": "arabic",
                    "task": "transcribe",
                    "condition_on_prev_tokens": True,  # Use context from previous chunks
                    "compression_ratio_threshold": 1.2,  # Lower = stricter hallucination detection
                    "no_speech_threshold": 0.5,  # Higher = more sensitive to silence
                    "temperature": 0.0,  # Deterministic (greedy) decoding
                    "logprob_threshold": -0.5,  # Stricter token acceptance
                }
            )
            
            transcribed_text = result["text"].strip()
            
            # Post-process: detect and filter hallucinations (repetitive text)
            transcribed_text = self._filter_hallucinations(transcribed_text)
            
            # Check if result is empty after filtering
            if not transcribed_text:
                return None, "لم يتم اكتشاف كلام في الملف الصوتي.", int((time.time() - start_time) * 1000), duration
            
            processing_time_ms = int((time.time() - start_time) * 1000)
            
            logger.info(f"✅ Transcription complete in {processing_time_ms}ms")
            logger.info(f"📝 Result: {transcribed_text[:100]}...")
            
            return transcribed_text, None, processing_time_ms, duration
            
        except Exception as e:
            processing_time_ms = int((time.time() - start_time) * 1000)
            error_msg = f"Transcription failed: {str(e)}"
            logger.error(f"❌ {error_msg}")
            return None, error_msg, processing_time_ms, duration
        
        finally:
            # Clean up converted file
            if was_converted and os.path.exists(working_path):
                try:
                    os.remove(working_path)
                    logger.info(f"🗑️ Cleaned up temp file: {working_path}")
                except Exception as e:
                    logger.warning(f"Could not clean up temp file: {e}")
    
    def is_model_loaded(self) -> bool:
        """Check if the model is loaded"""
        return self.pipe is not None
    
    def get_device_info(self) -> dict:
        """Get information about the device being used"""
        info = {
            "device": self.device,
            "cuda_available": torch.cuda.is_available(),
            "model_loaded": self.is_model_loaded(),
            "model_id": WHISPER_MODEL_ID
        }
        
        if torch.cuda.is_available():
            info["cuda_device_name"] = torch.cuda.get_device_name(0)
            info["cuda_memory_allocated"] = f"{torch.cuda.memory_allocated(0) / 1024**3:.2f} GB"
            info["cuda_memory_reserved"] = f"{torch.cuda.memory_reserved(0) / 1024**3:.2f} GB"
        
        return info


# Global instance
whisper_service = WhisperTranscriptionService()
