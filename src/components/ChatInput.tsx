import { useState, useRef, useEffect, useCallback } from "react";
import { Send, Mic, MicOff, Upload, X, Loader2, FileAudio, Sparkles, MessageSquare } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useAudioRecorder } from "@/hooks/use-audio-recorder";
import { transcribeAudio } from "@/lib/api";
import { SummaryModeSelector } from "@/components/SummaryModeSelector";
import type { SummaryMode } from "@/lib/api";

interface ChatInputProps {
  onSend: (message: string) => void;
  onSummarize: (text: string, mode: SummaryMode) => void;
  isLoading: boolean;
  currentMode: SummaryMode;
  onModeChange: (mode: SummaryMode) => void;
}

type InputMode = "summarize" | "chat";

export function ChatInput({ 
  onSend, 
  onSummarize, 
  isLoading, 
  currentMode, 
  onModeChange 
}: ChatInputProps) {
  const [message, setMessage] = useState("");
  const [inputMode, setInputMode] = useState<InputMode>("summarize");
  const [isTranscribing, setIsTranscribing] = useState(false);
  const [transcriptionError, setTranscriptionError] = useState<string | null>(null);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  // Auto-resize textarea
  const adjustTextareaHeight = () => {
    const textarea = textareaRef.current;
    if (textarea) {
      textarea.style.height = 'auto';
      const newHeight = Math.min(textarea.scrollHeight, 200); // Max 200px
      textarea.style.height = `${newHeight}px`;
    }
  };

  const {
    isRecording,
    duration,
    startRecording,
    stopRecording,
    error: recordingError,
  } = useAudioRecorder({
    onRecordingComplete: async (blob) => {
      const file = new File([blob], "recording.webm", { type: blob.type });
      await handleTranscription(file);
    },
    onError: (error) => {
      setTranscriptionError(error.message);
    },
  });

  const handleTranscription = async (file: File) => {
    setIsTranscribing(true);
    setTranscriptionError(null);

    try {
      const result = await transcribeAudio(file);

      if (result.success && result.text) {
        setMessage((prev) => (prev ? `${prev} ${result.text}` : result.text));
        setSelectedFile(null);
      } else {
        setTranscriptionError(result.error || "Transcription failed");
      }
    } catch (error) {
      setTranscriptionError(
        error instanceof Error ? error.message : "Transcription failed"
      );
    } finally {
      setIsTranscribing(false);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (message.trim() && !isLoading && !isTranscribing) {
      if (inputMode === "summarize") {
        onSummarize(message.trim(), currentMode);
      } else {
        onSend(message.trim());
      }
      setMessage("");
      setSelectedFile(null);
      setTranscriptionError(null);
    }
  };

  const toggleRecording = useCallback(async () => {
    if (isRecording) {
      stopRecording();
    } else {
      setTranscriptionError(null);
      await startRecording();
    }
  }, [isRecording, startRecording, stopRecording]);

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      // Check by extension as MIME types can be unreliable
      const fileName = file.name.toLowerCase();
      const validExtensions = ['.wav', '.mp3', '.m4a', '.webm', '.ogg', '.flac', '.mp4', '.aac', '.opus'];
      const hasValidExtension = validExtensions.some(ext => fileName.endsWith(ext));
      
      // Also check MIME types as fallback
      const validMimeTypes = [
        "audio/wav",
        "audio/x-wav",
        "audio/mp3",
        "audio/mpeg",
        "audio/m4a",
        "audio/x-m4a",
        "audio/mp4",
        "audio/aac",
        "audio/webm",
        "audio/ogg",
        "audio/flac",
        "audio/x-flac",
        "video/mp4",  // Some M4A files report as video/mp4
      ];
      const hasValidMime = validMimeTypes.some(type => file.type.includes(type.split("/")[1]));
      
      if (!hasValidExtension && !hasValidMime) {
        setTranscriptionError(
          "نوع الملف غير صالح. يرجى رفع ملف WAV أو MP3 أو M4A أو WebM أو OGG أو FLAC."
        );
        return;
      }

      if (file.size > 50 * 1024 * 1024) {
        setTranscriptionError("حجم الملف كبير جداً. الحد الأقصى 50 ميجابايت.");
        return;
      }

      setSelectedFile(file);
      setTranscriptionError(null);
    }
  };

  const handleUploadClick = () => {
    fileInputRef.current?.click();
  };

  const handleTranscribeSelectedFile = async () => {
    if (selectedFile) {
      await handleTranscription(selectedFile);
    }
  };

  const clearSelectedFile = () => {
    setSelectedFile(null);
    setTranscriptionError(null);
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  };

  const formatDuration = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}:${secs.toString().padStart(2, "0")}`;
  };

  useEffect(() => {
    textareaRef.current?.focus();
  }, []);

  useEffect(() => {
    adjustTextareaHeight();
  }, [message]);

  return (
    <div className="sticky bottom-0 w-full bg-gradient-to-t from-background via-background to-transparent pt-4 pb-4 px-4">
      <div className="max-w-3xl mx-auto">
        {/* Mode Toggle and Summary Mode Selector */}
        <div className="mb-3 flex items-center gap-3">
          {/* Toggle between Summarize and Chat */}
          <div className="flex gap-2 bg-muted/50 rounded-lg p-1">
            <Button
              type="button"
              variant={inputMode === "summarize" ? "default" : "ghost"}
              size="sm"
              onClick={() => setInputMode("summarize")}
              className="gap-2"
            >
              <Sparkles className="w-4 h-4" />
              تلخيص
            </Button>
            <Button
              type="button"
              variant={inputMode === "chat" ? "default" : "ghost"}
              size="sm"
              onClick={() => setInputMode("chat")}
              className="gap-2"
            >
              <MessageSquare className="w-4 h-4" />
              محادثة
            </Button>
          </div>

          {/* Summary Mode Selector (only show in summarize mode) */}
          {inputMode === "summarize" && (
            <SummaryModeSelector
              selectedMode={currentMode}
              onModeChange={onModeChange}
            />
          )}
        </div>

        {/* Selected File Preview */}
        {selectedFile && (
          <div className="mb-2">
            <div className="flex items-center gap-2 bg-muted/50 rounded-lg px-3 py-2 text-sm">
              <FileAudio className="w-4 h-4 text-primary" />
              <span className="flex-1 truncate">{selectedFile.name}</span>
              <span className="text-muted-foreground">
                {(selectedFile.size / 1024 / 1024).toFixed(2)} MB
              </span>
              <Button
                type="button"
                variant="ghost"
                size="sm"
                onClick={handleTranscribeSelectedFile}
                disabled={isTranscribing}
                className="h-7 px-2"
              >
                {isTranscribing ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                  "تحويل"
                )}
              </Button>
              <Button
                type="button"
                variant="ghost"
                size="sm"
                onClick={clearSelectedFile}
                className="h-7 w-7 p-0"
              >
                <X className="w-4 h-4" />
              </Button>
            </div>
          </div>
        )}

        {/* Error Message */}
        {(transcriptionError || recordingError) && (
          <div className="mb-2">
            <div className="flex items-center gap-2 bg-destructive/10 text-destructive rounded-lg px-3 py-2 text-sm">
              <span>{transcriptionError || recordingError?.message}</span>
              <Button
                type="button"
                variant="ghost"
                size="sm"
                onClick={() => setTranscriptionError(null)}
                className="h-6 w-6 p-0 ml-auto"
              >
                <X className="w-4 h-4" />
              </Button>
            </div>
          </div>
        )}

        <form onSubmit={handleSubmit}>
          {/* Hidden file input */}
          <input
            ref={fileInputRef}
            type="file"
            accept="audio/*,.wav,.mp3,.m4a,.webm,.ogg,.flac"
            onChange={handleFileSelect}
            className="hidden"
          />

          <div className="relative flex items-end">
            <textarea
              ref={textareaRef}
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault();
                  handleSubmit(e);
                }
              }}
              placeholder={
                isRecording
                  ? "جاري التسجيل..."
                  : isTranscribing
                  ? "جاري التحويل..."
                  : inputMode === "summarize"
                  ? "اكتب أو الصق النص للتلخيص..."
                  : "اكتب سؤالاً أو أمراً (مثل: اجعله أقصر)..."
              }
              disabled={isLoading || isTranscribing || isRecording}
              className="chat-input w-full resize-none overflow-hidden"
              rows={1}
            />

            <div className="absolute left-2 flex items-center gap-1">
              {/* Upload Button */}
              <Button
                type="button"
                variant="icon"
                size="icon"
                onClick={handleUploadClick}
                disabled={isLoading || isRecording || isTranscribing}
                title="رفع ملف صوتي"
              >
                <Upload className="w-5 h-5" />
              </Button>

              {/* Microphone Button */}
              <Button
                type="button"
                variant={isRecording ? "recording" : "icon"}
                size="icon"
                onClick={toggleRecording}
                disabled={isLoading || isTranscribing}
                className={isRecording ? "bg-recording" : ""}
                title={isRecording ? "إيقاف التسجيل" : "بدء التسجيل"}
              >
                {isTranscribing ? (
                  <Loader2 className="w-5 h-5 animate-spin" />
                ) : isRecording ? (
                  <MicOff className="w-5 h-5" />
                ) : (
                  <Mic className="w-5 h-5" />
                )}
              </Button>

              {/* Send Button */}
              <Button
                type="submit"
                variant="icon-primary"
                size="icon"
                disabled={!message.trim() || isLoading || isTranscribing}
                className="disabled:opacity-40"
              >
                <Send className="w-4 h-4" />
              </Button>
            </div>
          </div>

          {/* Recording Status */}
          {isRecording && (
            <p className="text-xs text-recording text-center mt-2 animate-fade-in">
              🔴 جاري التسجيل: {formatDuration(duration)} — انقر على الميكروفون للإيقاف
            </p>
          )}

          {/* Transcribing Status */}
          {isTranscribing && (
            <p className="text-xs text-primary text-center mt-2 animate-fade-in">
              ⏳ جاري تحويل الصوت باستخدام Whisper AI...
            </p>
          )}
        </form>
      </div>
    </div>
  );
}