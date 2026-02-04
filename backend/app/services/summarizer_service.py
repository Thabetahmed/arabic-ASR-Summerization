import torch
import gc
import time
import logging
import os
from typing import Optional, Tuple, Dict, List, Generator, AsyncGenerator
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig, TextIteratorStreamer
from peft import PeftModel
from threading import Thread

logger = logging.getLogger(__name__)

# Get the directory where this file is located, then go up to backend/
_BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class ArabicSummarizerService:
    """Service for summarizing Arabic text using hierarchical fine-tuned Qwen model
    Optimized for RTX 3060 6GB VRAM - Base model + LoRA adapter"""
    
    _instance = None
    _initialized = False
    
    # Model configuration
    LORA_ADAPTER_PATH = os.path.join(_BACKEND_DIR, "qwen7b_hierarchical_summarizer")
    BASE_MODEL = "Qwen/Qwen2.5-7B-Instruct"
    MAX_CONTEXT_TOKENS = 4096
    MAX_INPUT_WORDS = 2000
    MIN_INPUT_WORDS = 30
    
    MERGE_LORA = False
    
    # Summarization modes
    MODES = {
        "detailed": {
            "instruction": "اكتب ملخصاً شاملاً ومفصلاً للنص التالي باللغة العربية الفصحى",
            "max_tokens": 800,
            "combine_instruction": "اكتب ملخصاً شاملاً يجمع هذه الأفكار باللغة العربية الفصحى"
        },
        "short": {
            "instruction": "اكتب ملخصاً قصيراً في جملتين أو ثلاث جمل باللغة العربية الفصحى",
            "max_tokens": 200,
            "combine_instruction": "اكتب ملخصاً قصيراً في جملتين باللغة العربية الفصحى"
        },
        "bullets": {
            "instruction": "استخرج النقاط الرئيسية في شكل قائمة نقطية مرتبة باللغة العربية الفصحى. استخدم علامة (*) لكل نقطة",
            "max_tokens": 600,
            "combine_instruction": "اجمع هذه النقاط في قائمة نقطية موحدة ومرتبة باللغة العربية الفصحى"
        },
        "chat": {
            "instruction": "",
            "max_tokens": 600,
            "combine_instruction": ""
        }
    }
    
    def __new__(cls):
        """Singleton pattern to avoid loading model multiple times"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if ArabicSummarizerService._initialized:
            return
            
        self.model = None
        self.base_model = None
        self.tokenizer = None
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        
        logger.info(f"📝 Summarizer Service initialized (Device: {self.device})")
        ArabicSummarizerService._initialized = True
    
    def _clear_gpu_memory(self):
        """Clear GPU memory before loading model"""
        if hasattr(self, 'model') and self.model is not None:
            del self.model
            self.model = None
        
        if hasattr(self, 'base_model') and self.base_model is not None:
            del self.base_model
            self.base_model = None
        
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            torch.cuda.synchronize()
    
    def load_model(self):
        """Load base model with 4-bit quantization + LoRA adapter"""
        if self.model is not None:
            logger.info("Model already loaded, skipping...")
            return
        
        logger.info("=" * 70)
        if self.MERGE_LORA:
            logger.info("📥 Loading Model: MERGED (Base + LoRA)")
            logger.info("⚠️  WARNING: Merged model uses MORE VRAM!")
        else:
            logger.info("📥 Loading Model: Base (4-bit quantized) + LoRA Adapter")
        logger.info("=" * 70)
        logger.info(f"🎮 GPU: RTX 3060 6GB VRAM")
        logger.info(f"📦 Base Model: {self.BASE_MODEL}")
        logger.info(f"🔧 LoRA Adapter: {self.LORA_ADAPTER_PATH}")
        logger.info("")
        
        start_time = time.time()
        
        try:
            self._clear_gpu_memory()
            
            if torch.cuda.is_available():
                gpu_props = torch.cuda.get_device_properties(0)
                total_vram = gpu_props.total_memory / 1024**3
                free_vram = (gpu_props.total_memory - torch.cuda.memory_allocated(0)) / 1024**3
                logger.info(f"💾 Total VRAM: {total_vram:.2f}GB")
                logger.info(f"💾 Free VRAM: {free_vram:.2f}GB")
                logger.info("")
            
            logger.info("Step 1/3: Loading tokenizer...")
            self.tokenizer = AutoTokenizer.from_pretrained(
                self.BASE_MODEL, 
                trust_remote_code=True
            )
            self.tokenizer.pad_token = self.tokenizer.eos_token
            logger.info("✓ Tokenizer loaded")
            logger.info("")
            
            if self.device == "cuda":
                logger.info("Step 2/3: Loading base model with 8-bit quantization...")
                logger.info("   Quantization: INT8")
                logger.info("   Better accuracy than 4-bit, ~8GB VRAM usage")
                logger.info("")
                
                bnb_config = BitsAndBytesConfig(
                    load_in_8bit=True,
                    llm_int8_enable_fp32_cpu_offload=True,
                )
                
                self.base_model = AutoModelForCausalLM.from_pretrained(
                    self.BASE_MODEL,
                    quantization_config=bnb_config,
                    device_map="auto",
                    trust_remote_code=True,
                    low_cpu_mem_usage=True,
                )
                logger.info("✓ Base model loaded (8-bit quantized)")
                
                if torch.cuda.is_available():
                    allocated = torch.cuda.memory_allocated(0) / 1024**3
                    logger.info(f"   VRAM used: {allocated:.2f}GB")
                logger.info("")
                
                logger.info("Step 3/3: Loading LoRA adapter...")
                peft_model = PeftModel.from_pretrained(
                    self.base_model, 
                    self.LORA_ADAPTER_PATH,
                    is_trainable=False
                )
                
                if self.MERGE_LORA:
                    logger.info("🔄 Merging LoRA weights into base model...")
                    logger.info("   This will increase VRAM usage!")
                    self.model = peft_model.merge_and_unload()
                    logger.info("✓ LoRA adapter MERGED into base model")
                    
                    del peft_model
                    gc.collect()
                    torch.cuda.empty_cache()
                else:
                    self.model = peft_model
                    logger.info("✓ LoRA adapter loaded (NOT merged)")
                
                self.model.eval()
                
            else:
                logger.warning("⚠️ CUDA not available - falling back to CPU")
                logger.warning("⚠️ This will be EXTREMELY SLOW (2-5 minutes per summary)")
                logger.info("")
                
                self.base_model = AutoModelForCausalLM.from_pretrained(
                    self.BASE_MODEL,
                    device_map={"": "cpu"},
                    trust_remote_code=True,
                    torch_dtype=torch.float32,
                    low_cpu_mem_usage=True,
                )
                
                peft_model = PeftModel.from_pretrained(
                    self.base_model, 
                    self.LORA_ADAPTER_PATH
                )
                
                if self.MERGE_LORA:
                    self.model = peft_model.merge_and_unload()
                else:
                    self.model = peft_model
            
            self.model.eval()
            
            for param in self.model.parameters():
                param.requires_grad = False
            
            load_time = time.time() - start_time
            
            logger.info("")
            logger.info("=" * 70)
            logger.info(f"✅ MODEL LOADED SUCCESSFULLY in {load_time:.2f}s")
            logger.info("=" * 70)
            
            if torch.cuda.is_available():
                allocated = torch.cuda.memory_allocated(0) / 1024**3
                reserved = torch.cuda.memory_reserved(0) / 1024**3
                free = total_vram - allocated
                
                logger.info(f"💾 VRAM allocated: {allocated:.2f}GB")
                logger.info(f"💾 VRAM reserved: {reserved:.2f}GB")
                logger.info(f"💾 VRAM free: {free:.2f}GB")
                logger.info("")
                
                if allocated > 5.5:
                    logger.warning("⚠️  VRAM usage is high! May cause OOM during inference.")
                    logger.warning("   Consider reducing MAX_CONTEXT_TOKENS or MAX_INPUT_WORDS")
                    if self.MERGE_LORA:
                        logger.warning("   Or try setting MERGE_LORA = False")
                else:
                    logger.info("✓ VRAM usage looks good!")
            
            logger.info("=" * 70)
            
        except RuntimeError as e:
            if "out of memory" in str(e).lower():
                logger.error("")
                logger.error("=" * 70)
                logger.error("❌ OUT OF VRAM!")
                logger.error("=" * 70)
                logger.error("Your RTX 3060 ran out of VRAM. Solutions:")
                logger.error("")
                if self.MERGE_LORA:
                    logger.error("0. Set MERGE_LORA = False (merged models use more VRAM)")
                    logger.error("")
                logger.error("1. Close ALL other applications using GPU")
                logger.error("2. Reduce context window in the code")
                logger.error("3. Use a smaller model")
                logger.error("4. Restart your computer to free up VRAM")
                logger.error("=" * 70)
            self._clear_gpu_memory()
            raise
            
        except Exception as e:
            logger.error("")
            logger.error("=" * 70)
            logger.error(f"❌ Failed to load model: {str(e)}")
            logger.error(f"   Error type: {type(e).__name__}")
            logger.error("=" * 70)
            
            import traceback
            logger.debug(traceback.format_exc())
            self._clear_gpu_memory()
            raise
    
    def _split_text(self, text: str, max_words: int = None) -> List[str]:
        """Split long text into manageable chunks"""
        if max_words is None:
            max_words = self.MAX_INPUT_WORDS
            
        words = text.split()
        if len(words) <= max_words:
            return [text]
        
        chunk_size = max_words
        overlap = 50
        
        chunks = []
        chunks.append(" ".join(words[:chunk_size]))
        mid_start = len(words) // 2 - chunk_size // 2
        chunks.append(" ".join(words[mid_start:mid_start + chunk_size]))
        chunks.append(" ".join(words[-chunk_size:]))
        
        return chunks
    
    def _generate_single(
        self, 
        text: str, 
        instruction: str, 
        max_tokens: int,
        temperature: float = 0.15,
        top_p: float = 0.85,
        is_chat: bool = False,
        messages: list = None  # ✅ NEW: Accept pre-built messages
    ) -> str:
        """Generate summary or chat response"""
        print("🟡 [GEN] Building prompt...")
        
        # ✅ NEW: Use provided messages if available
        if messages:
            prompt_messages = messages
        elif is_chat:
            prompt_messages = [
                {
                    "role": "system", 
                    "content": "أنت مساعد ذكي متخصص في معالجة النصوص العربية والإجابة على الأسئلة. قدم إجابات واضحة ومفيدة."
                },
                {
                    "role": "user", 
                    "content": text
                }
            ]
        else:
            prompt_messages = [
                {
                    "role": "system", 
                    "content": "أنت مساعد ذكي متخصص في تلخيص النصوص العربية. قدم ملخصاً واضحاً ومفيداً بناءً على المعلومات الموجودة في النص فقط."
                },
                {
                    "role": "user", 
                    "content": f"{instruction}:\n\n{text}"
                }
            ]
        
        print("🟡 [GEN] Tokenizing input...")
        prompt = self.tokenizer.apply_chat_template(
            prompt_messages, tokenize=False, add_generation_prompt=True
        )
        
        inputs = self.tokenizer(
            prompt, 
            return_tensors="pt", 
            truncation=True, 
            max_length=self.MAX_CONTEXT_TOKENS
        )
        input_len = inputs['input_ids'].shape[1]
        print(f"🟢 [GEN] Tokenized ({input_len} tokens)")
        
        # Move inputs to device (skip for quantized models as they use device_map="auto")
        if not hasattr(self.model, 'hf_device_map'):
            inputs = {k: v.to(self.device) for k, v in inputs.items()}
        
        print("🔥 [GEN] Starting generation...")
        with torch.no_grad():
            outputs = self.model.generate(
                **inputs,
                max_new_tokens=max_tokens,
                temperature=temperature,
                do_sample=True,
                top_p=top_p,
                top_k=50,
                repetition_penalty=1.05,
                no_repeat_ngram_size=0,
                pad_token_id=self.tokenizer.pad_token_id,
                eos_token_id=self.tokenizer.eos_token_id,
            )
        
        print(f"✅ [GEN] Generation finished")
        result = self.tokenizer.decode(outputs[0][input_len:], skip_special_tokens=True)
        print(f"⏱️ [GEN] Decoding finished") 
        
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        
        return result.replace("<|im_end|>", "").strip()

    def _generate_streaming(
        self, 
        text: str, 
        instruction: str, 
        max_tokens: int,
        temperature: float = 0.15,
        top_p: float = 0.85,
        is_chat: bool = False,
        messages: list = None
    ) -> Generator[str, None, None]:
        """Generate summary with streaming output"""
        
        # Build prompt messages
        if messages:
            prompt_messages = messages
        elif is_chat:
            prompt_messages = [
                {
                    "role": "system", 
                    "content": "أنت مساعد ذكي متخصص في معالجة النصوص العربية والإجابة على الأسئلة. قدم إجابات واضحة ومفيدة."
                },
                {
                    "role": "user", 
                    "content": text
                }
            ]
        else:
            prompt_messages = [
                {
                    "role": "system", 
                    "content": "أنت مساعد ذكي متخصص في تلخيص النصوص العربية. قدم ملخصاً واضحاً ومفيداً بناءً على المعلومات الموجودة في النص فقط."
                },
                {
                    "role": "user", 
                    "content": f"{instruction}:\n\n{text}"
                }
            ]
        
        prompt = self.tokenizer.apply_chat_template(
            prompt_messages, tokenize=False, add_generation_prompt=True
        )
        
        inputs = self.tokenizer(
            prompt, 
            return_tensors="pt", 
            truncation=True, 
            max_length=self.MAX_CONTEXT_TOKENS
        )
        
        # Create streamer
        streamer = TextIteratorStreamer(
            self.tokenizer, 
            skip_prompt=True, 
            skip_special_tokens=True
        )
        
        # Generation kwargs
        generation_kwargs = dict(
            **inputs,
            max_new_tokens=max_tokens,
            temperature=temperature,
            do_sample=True,
            top_p=top_p,
            top_k=50,
            repetition_penalty=1.05,
            no_repeat_ngram_size=0,
            pad_token_id=self.tokenizer.pad_token_id,
            eos_token_id=self.tokenizer.eos_token_id,
            streamer=streamer,
        )
        
        # Run generation in a separate thread
        thread = Thread(target=self.model.generate, kwargs=generation_kwargs)
        thread.start()
        
        # Yield tokens as they are generated
        for token in streamer:
            clean_token = token.replace("<|im_end|>", "")
            if clean_token:
                yield clean_token
        
        thread.join()
        
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    def summarize_streaming(
        self, 
        text: str, 
        mode: str = "detailed",
        temperature: float = 0.15,
        top_p: float = 0.85,
        conversation_history: list = None,
        focus_on_last_summary: bool = False
    ) -> Generator[str, None, None]:
        """
        Streaming version of summarize - yields tokens as they are generated.
        """
        if self.model is None:
            try:
                self.load_model()
            except Exception as e:
                yield f"[ERROR] Failed to load model: {str(e)}"
                return
        
        word_count = len(text.split())
        if mode != "chat" and word_count < self.MIN_INPUT_WORDS:
            yield f"[ERROR] Text too short. Minimum {self.MIN_INPUT_WORDS} words required."
            return
        
        if mode not in self.MODES:
            yield f"[ERROR] Invalid mode. Choose from: {', '.join(self.MODES.keys())}"
            return
        
        config = self.MODES[mode]
        is_chat = (mode == "chat")
        
        logger.info(f"📝 Streaming {'chat' if is_chat else f'summary ({mode})'}")
        
        # Handle chat with context
        if is_chat:
            if focus_on_last_summary and conversation_history:
                last_summary = None
                last_original = None
                
                for i in range(len(conversation_history) - 1, -1, -1):
                    msg = conversation_history[i]
                    if msg.get("role") == "assistant" and len(msg.get("content", "").split()) > 50:
                        last_summary = msg.get("content")
                        if i > 0:
                            last_original = conversation_history[i-1].get("content")
                        break
                
                if last_summary:
                    system_prompt = f"""أنت مساعد ذكي متخصص في معالجة النصوص العربية.

الملخص الحالي الذي نعمل عليه:
{last_summary}

النص الأصلي:
{last_original if last_original else "غير متوفر"}

عند الإجابة على أسئلة المستخدم، ركز على هذا الملخص."""
                else:
                    system_prompt = "أنت مساعد ذكي متخصص في معالجة النصوص العربية والإجابة على الأسئلة. قدم إجابات واضحة ومفيدة."
            else:
                system_prompt = "أنت مساعد ذكي متخصص في معالجة النصوص العربية والإجابة على الأسئلة. قدم إجابات واضحة ومفيدة."
            
            messages = [{"role": "system", "content": system_prompt}]
            
            if conversation_history:
                for msg in conversation_history:
                    messages.append({
                        "role": msg.get("role", "user"),
                        "content": msg.get("content", "")
                    })
            
            messages.append({"role": "user", "content": text})
            
            yield from self._generate_streaming(
                text="",
                instruction="",
                max_tokens=config["max_tokens"],
                temperature=temperature,
                top_p=top_p,
                is_chat=True,
                messages=messages
            )
        else:
            # Regular summarization
            yield from self._generate_streaming(
                text, 
                config["instruction"], 
                config["max_tokens"],
                temperature,
                top_p,
                is_chat=False
            )
    
    # ✅ UPDATED: Added conversation_history and focus_on_last_summary parameters
    def summarize(
        self, 
        text: str, 
        mode: str = "detailed",
        temperature: float = 0.15,
        top_p: float = 0.85,
        conversation_history: list = None,      # ✅ NEW
        focus_on_last_summary: bool = False     # ✅ NEW
    ) -> Tuple[Optional[str], Optional[str], int, Dict]:
        """
        Summarize Arabic text OR handle chat with conversation context.
        
        Args:
            text: The Arabic text to summarize OR chat message
            mode: Summarization mode or "chat"
            temperature: Generation temperature
            top_p: Nucleus sampling parameter
            conversation_history: List of previous messages for chat context
            focus_on_last_summary: Whether to focus responses on the last summary
            
        Returns:
            Tuple of (summary_text, error_message, processing_time_ms, metadata)
        """
        start_time = time.time()
        
        if self.model is None:
            try:
                self.load_model()
            except Exception as e:
                return None, f"Failed to load model: {str(e)}", 0, {}
        
        word_count = len(text.split())
        if mode != "chat" and word_count < self.MIN_INPUT_WORDS:
            return None, f"Text too short. Minimum {self.MIN_INPUT_WORDS} words required.", 0, {}
        
        if mode not in self.MODES:
            return None, f"Invalid mode. Choose from: {', '.join(self.MODES.keys())}", 0, {}
        
        config = self.MODES[mode]
        is_chat = (mode == "chat")
        
        try:
            logger.info(f"📝 {'Processing chat with context' if is_chat else f'Summarizing text ({word_count} words, mode: {mode})'}")
            
            # ✅ NEW: Handle chat with context
            if is_chat:
                # Build context-aware prompt
                if focus_on_last_summary and conversation_history:
                    # Find the last summary in conversation
                    last_summary = None
                    last_original = None
                    
                    for i in range(len(conversation_history) - 1, -1, -1):
                        msg = conversation_history[i]
                        if msg.get("role") == "assistant" and len(msg.get("content", "").split()) > 50:
                            last_summary = msg.get("content")
                            if i > 0:
                                last_original = conversation_history[i-1].get("content")
                            break
                    
                    if last_summary:
                        logger.info("🎯 Chat mode: Focusing on last summary")
                        system_prompt = f"""أنت مساعد ذكي متخصص في معالجة النصوص العربية.

الملخص الحالي الذي نعمل عليه:
{last_summary}

النص الأصلي:
{last_original if last_original else "غير متوفر"}

عند الإجابة على أسئلة المستخدم، ركز على هذا الملخص. إذا طلب تعديلات (مثل: "اجعله أقصر"، "أعد صياغته"، "اشرح أكثر")، قم بتطبيقها على الملخص أعلاه."""
                    else:
                        system_prompt = "أنت مساعد ذكي متخصص في معالجة النصوص العربية والإجابة على الأسئلة. قدم إجابات واضحة ومفيدة."
                else:
                    system_prompt = "أنت مساعد ذكي متخصص في معالجة النصوص العربية والإجابة على الأسئلة. قدم إجابات واضحة ومفيدة."
                
                messages = [{"role": "system", "content": system_prompt}]
                
                # Add conversation history
                if conversation_history:
                    for msg in conversation_history:
                        messages.append({
                            "role": msg.get("role", "user"),
                            "content": msg.get("content", "")
                        })
                
                # Add current message
                messages.append({"role": "user", "content": text})
                
                logger.info(f"   Building chat with {len(messages)} messages (including system)")
                
                summary = self._generate_single(
                    text="",
                    instruction="",
                    max_tokens=config["max_tokens"],
                    temperature=temperature,
                    top_p=top_p,
                    is_chat=True,
                    messages=messages  # ✅ Pass full conversation
                )
                chunks_used = 1
                
            elif word_count <= self.MAX_INPUT_WORDS:
                summary = self._generate_single(
                    text, 
                    config["instruction"], 
                    config["max_tokens"],
                    temperature,
                    top_p,
                    is_chat=False
                )
                chunks_used = 1
            else:
                chunks = self._split_text(text, self.MAX_INPUT_WORDS)
                chunks_used = len(chunks)
                
                partial_summaries = []
                for i, chunk in enumerate(chunks):
                    logger.info(f"   Processing chunk {i+1}/{chunks_used}...")
                    partial = self._generate_single(
                        chunk, 
                        config["instruction"], 
                        config["max_tokens"] // 2,
                        temperature,
                        top_p,
                        is_chat=False
                    )
                    partial_summaries.append(partial)
                
                combined = "\n\n".join(partial_summaries)
                logger.info("   Combining partial summaries...")
                summary = self._generate_single(
                    combined, 
                    config["combine_instruction"], 
                    config["max_tokens"],
                    temperature,
                    top_p,
                    is_chat=False
                )
            
            processing_time_ms = int((time.time() - start_time) * 1000)
            
            metainfo = {
                "input_words": word_count,
                "output_words": len(summary.split()),
                "chunks_processed": chunks_used,
                "mode": mode,
                "temperature": temperature,
                "top_p": top_p,
                "merged_lora": self.MERGE_LORA,
                "had_context": bool(conversation_history),           # ✅ NEW
                "focused_on_summary": focus_on_last_summary          # ✅ NEW
            }
            
            logger.info(f"✅ {'Chat response' if is_chat else 'Summary'} generated in {processing_time_ms}ms")
            logger.info(f"   Input: {word_count} words → Output: {metainfo['output_words']} words")
            
            return summary, None, processing_time_ms, metainfo
            
        except Exception as e:
            processing_time_ms = int((time.time() - start_time) * 1000)
            error_msg = f"{'Chat' if is_chat else 'Summarization'} failed: {str(e)}"
            logger.error(f"❌ {error_msg}")
            return None, error_msg, processing_time_ms, {}
    
    def generate_two_summaries(
        self, 
        text: str, 
        mode: str = "detailed"
    ) -> Tuple[Optional[Dict], Optional[str], int]:
        """Generate two candidate summaries with different parameters for A/B testing."""
        start_time = time.time()
        
        try:
            summary_a, error_a, time_a, meta_a = self.summarize(
                text, mode, temperature=0.15, top_p=0.85
            )
            
            if error_a:
                return None, error_a, int((time.time() - start_time) * 1000)
            
            summary_b, error_b, time_b, meta_b = self.summarize(
                text, mode, temperature=0.3, top_p=0.9
            )
            
            if error_b:
                return None, error_b, int((time.time() - start_time) * 1000)
            
            processing_time_ms = int((time.time() - start_time) * 1000)
            
            result = {
                "summary_a": summary_a,
                "summary_b": summary_b,
                "metadata_a": meta_a,
                "metadata_b": meta_b
            }
            
            logger.info(f"✅ Generated 2 candidate summaries in {processing_time_ms}ms")
            
            return result, None, processing_time_ms
            
        except Exception as e:
            processing_time_ms = int((time.time() - start_time) * 1000)
            error_msg = f"Failed to generate candidate summaries: {str(e)}"
            logger.error(f"❌ {error_msg}")
            return None, error_msg, processing_time_ms
    
    def is_model_loaded(self) -> bool:
        """Check if the model is loaded"""
        return self.model is not None
    
    def get_device_info(self) -> dict:
        """Get information about the device being used"""
        info = {
            "device": self.device,
            "cuda_available": torch.cuda.is_available(),
            "model_loaded": self.is_model_loaded(),
            "lora_adapter_path": self.LORA_ADAPTER_PATH,
            "base_model": self.BASE_MODEL,
            "available_modes": list(self.MODES.keys()),
            "merge_lora": self.MERGE_LORA
        }
        
        if torch.cuda.is_available():
            info["cuda_device_name"] = torch.cuda.get_device_name(0)
            info["cuda_memory_allocated"] = f"{torch.cuda.memory_allocated(0) / 1024**3:.2f} GB"
            info["cuda_memory_reserved"] = f"{torch.cuda.memory_reserved(0) / 1024**3:.2f} GB"
            info["cuda_memory_free"] = f"{(torch.cuda.get_device_properties(0).total_memory - torch.cuda.memory_allocated(0)) / 1024**3:.2f} GB"
        
        return info


# Global instance
summarizer_service = ArabicSummarizerService()