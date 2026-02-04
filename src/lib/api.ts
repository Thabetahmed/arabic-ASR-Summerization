// API Configuration
const API_BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

// ============ Existing Types ============

export interface Conversation {
  id: number;
  title: string;
  created_at: string;
  updated_at?: string;
}

export interface Message {
  id: number;
  conversation_id: number;
  content: string;
  is_user: boolean;
  audio_path?: string;
  original_audio_filename?: string;
  created_at: string;
}

export interface ConversationWithMessages extends Conversation {
  messages: Message[];
}

export interface TranscriptionResponse {
  success: boolean;
  text?: string;
  error?: string;
  processing_time_ms?: number;
  audio_duration_seconds?: number;
}

export interface TranscriptionStatus {
  device: string;
  cuda_available: boolean;
  model_loaded: boolean;
  model_id: string;
  cuda_device_name?: string;
  cuda_memory_allocated?: string;
  cuda_memory_reserved?: string;
}

// ============ Summarization Types ============

export type SummaryMode = "detailed" | "short" | "bullets" | "chat";

// ✅ NEW: Chat message type for conversation history
export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
}

export interface SummaryMetadata {
  input_words: number;
  output_words: number;
  chunks_processed: number;
  mode: string;
  temperature: number;
  top_p: number;
}

// ✅ UPDATED: Added conversation_history and focus_on_last_summary
export interface SummarizeRequest {
  text: string;
  mode: SummaryMode;
  conversation_id?: number;
  temperature?: number;
  top_p?: number;
  conversation_history?: ChatMessage[];  // ✅ NEW
  focus_on_last_summary?: boolean;       // ✅ NEW
}

export interface SummarizeResponse {
  success: boolean;
  summary?: string;
  error?: string;
  processing_time_ms: number;
  metadata?: SummaryMetadata;
  summary_id?: number;
}

export interface ABTestSummary {
  summary_id: number;
  summary_text: string;
  metadata: SummaryMetadata;
}

export interface ABTestResponse {
  success: boolean;
  summary_a?: ABTestSummary;
  summary_b?: ABTestSummary;
  ab_test_pair_id?: number;
  error?: string;
  processing_time_ms: number;
}

export interface FeedbackSubmission {
  ab_test_pair_id: number;
  chosen_summary_id: number;
  rejected_summary_id: number;
  rating?: number;
  comment?: string;
}

export interface FeedbackResponse {
  success: boolean;
  message: string;
  feedback_id?: number;
}

export interface SummarizationStats {
  total_summaries: number;
  ab_tests_conducted: number;
  feedback_collected: number;
  avg_processing_time_ms?: number;
  mode_distribution: Record<string, number>;
  avg_compression_ratio?: number;
}

export interface SummarizerStatus {
  device: string;
  cuda_available: boolean;
  model_loaded: boolean;
  model_path: string;
  base_model: string;
  available_modes: string[];
  cuda_device_name?: string;
  cuda_memory_allocated?: string;
  cuda_memory_reserved?: string;
}

// API Error Handler
async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: "Unknown error" }));
    
    console.error("❌ API Error Details:", {
      status: response.status,
      url: response.url,
      error: error
    });
    
    let errorMessage = "Unknown error";
    if (typeof error.detail === 'string') {
      errorMessage = error.detail;
    } else if (Array.isArray(error.detail)) {
      errorMessage = error.detail.map((e: any) => 
        `${e.loc?.join('.')} - ${e.msg}`
      ).join(', ');
    } else if (error.detail) {
      errorMessage = JSON.stringify(error.detail);
    }
    
    throw new Error(errorMessage);
  }
  return response.json();
}

// ============ Conversation API ============

export async function getConversations(): Promise<Conversation[]> {
  const response = await fetch(`${API_BASE_URL}/api/conversations/`);
  return handleResponse<Conversation[]>(response);
}

export async function createConversation(title?: string): Promise<Conversation> {
  const response = await fetch(`${API_BASE_URL}/api/conversations/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title: title || "New Conversation" }),
  });
  return handleResponse<Conversation>(response);
}

export async function getConversation(id: number): Promise<ConversationWithMessages> {
  const response = await fetch(`${API_BASE_URL}/api/conversations/${id}`);
  return handleResponse<ConversationWithMessages>(response);
}

export async function updateConversation(id: number, title: string): Promise<Conversation> {
  const response = await fetch(`${API_BASE_URL}/api/conversations/${id}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title }),
  });
  return handleResponse<Conversation>(response);
}

export async function deleteConversation(id: number): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/api/conversations/${id}`, {
    method: "DELETE",
  });
  if (!response.ok) {
    throw new Error("Failed to delete conversation");
  }
}

// ============ Message API ============

export async function getMessages(conversationId: number): Promise<Message[]> {
  const response = await fetch(`${API_BASE_URL}/api/conversations/${conversationId}/messages`);
  return handleResponse<Message[]>(response);
}

export async function createMessage(
  conversationId: number,
  content: string,
  isUser: boolean = true,
  audioPath?: string,
  originalFilename?: string
): Promise<Message> {
  const response = await fetch(`${API_BASE_URL}/api/conversations/${conversationId}/messages`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      content,
      is_user: isUser,
      audio_path: audioPath,
      original_audio_filename: originalFilename,
    }),
  });
  return handleResponse<Message>(response);
}

export async function deleteMessage(conversationId: number, messageId: number): Promise<void> {
  const response = await fetch(
    `${API_BASE_URL}/api/conversations/${conversationId}/messages/${messageId}`,
    { method: "DELETE" }
  );
  if (!response.ok) {
    throw new Error("Failed to delete message");
  }
}

// ============ Transcription API ============

export async function transcribeAudio(audioFile: File): Promise<TranscriptionResponse> {
  const formData = new FormData();
  formData.append("file", audioFile);

  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(),  600000);

  try {
    const response = await fetch(`${API_BASE_URL}/api/transcribe/`, {
      method: "POST",
      body: formData,
      signal: controller.signal,
    });
    clearTimeout(timeoutId);
    return handleResponse<TranscriptionResponse>(response);
  } catch (error) {
    clearTimeout(timeoutId);
    if (error instanceof Error && error.name === 'AbortError') {
      return {
        success: false,
        error: "Transcription timed out. Please try a shorter audio file.",
      };
    }
    throw error;
  }
}

export async function getTranscriptionStatus(): Promise<TranscriptionStatus> {
  const response = await fetch(`${API_BASE_URL}/api/transcribe/status`);
  return handleResponse<TranscriptionStatus>(response);
}

export async function loadTranscriptionModel(): Promise<{ success: boolean; message: string }> {
  const response = await fetch(`${API_BASE_URL}/api/transcribe/load-model`, {
    method: "POST",
  });
  return handleResponse<{ success: boolean; message: string }>(response);
}

// ============ Summarization API ============

export async function summarizeText(request: SummarizeRequest): Promise<SummarizeResponse> {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), 180000);

  try {
    const response = await fetch(`${API_BASE_URL}/api/summarize/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(request),
      signal: controller.signal,
    });
    clearTimeout(timeoutId);
    return handleResponse<SummarizeResponse>(response);
  } catch (error) {
    clearTimeout(timeoutId);
    if (error instanceof Error && error.name === 'AbortError') {
      return {
        success: false,
        error: "Summarization timed out. Please try a shorter text.",
        processing_time_ms: 0,
      };
    }
    throw error;
  }
}

// Streaming summarization with Server-Sent Events
export async function summarizeTextStreaming(
  request: SummarizeRequest,
  onToken: (token: string) => void,
  onComplete: () => void,
  onError: (error: string) => void
): Promise<void> {
  const controller = new AbortController();
  
  try {
    const response = await fetch(`${API_BASE_URL}/api/summarize/stream`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(request),
      signal: controller.signal,
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: "Unknown error" }));
      onError(error.detail || "Streaming failed");
      return;
    }

    const reader = response.body?.getReader();
    if (!reader) {
      onError("No response body");
      return;
    }

    const decoder = new TextDecoder();
    let buffer = "";

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split("\n");
      buffer = lines.pop() || "";

      for (const line of lines) {
        if (line.startsWith("data: ")) {
          try {
            const data = JSON.parse(line.slice(6));
            if (data.token) {
              onToken(data.token);
            } else if (data.error) {
              onError(data.error);
              return;
            } else if (data.done) {
              onComplete();
              return;
            }
          } catch (e) {
            // Skip invalid JSON
          }
        }
      }
    }
    
    onComplete();
  } catch (error) {
    if (error instanceof Error && error.name === 'AbortError') {
      onError("Request was cancelled");
    } else {
      onError(error instanceof Error ? error.message : "Streaming failed");
    }
  }
}

export async function generateABTestSummaries(
  text: string,
  mode: SummaryMode,
  conversationId?: number
): Promise<ABTestResponse> {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), 180000);

  try {
    const response = await fetch(`${API_BASE_URL}/api/summarize/ab-test`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        text,
        mode,
        conversation_id: conversationId,
      }),
      signal: controller.signal,
    });
    clearTimeout(timeoutId);
    return handleResponse<ABTestResponse>(response);
  } catch (error) {
    clearTimeout(timeoutId);
    if (error instanceof Error && error.name === 'AbortError') {
      return {
        success: false,
        error: "A/B test timed out. Please try a shorter text.",
        processing_time_ms: 0,
      };
    }
    throw error;
  }
}

export async function submitFeedback(feedback: FeedbackSubmission): Promise<FeedbackResponse> {
  const response = await fetch(`${API_BASE_URL}/api/summarize/feedback`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(feedback),
  });
  return handleResponse<FeedbackResponse>(response);
}

export async function getSummarizationStats(): Promise<SummarizationStats> {
  const response = await fetch(`${API_BASE_URL}/api/summarize/stats`);
  return handleResponse<SummarizationStats>(response);
}

export async function getSummarizerStatus(): Promise<SummarizerStatus> {
  const response = await fetch(`${API_BASE_URL}/api/summarize/status`);
  return handleResponse<SummarizerStatus>(response);
}

export async function loadSummarizerModel(): Promise<{ success: boolean; message: string }> {
  const response = await fetch(`${API_BASE_URL}/api/summarize/load-model`, {
    method: "POST",
  });
  return handleResponse<{ success: boolean; message: string }>(response);
}

// ============ Health Check ============

export async function healthCheck(): Promise<{ status: string }> {
  const response = await fetch(`${API_BASE_URL}/health`);
  return handleResponse<{ status: string }>(response);
}