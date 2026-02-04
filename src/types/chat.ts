import type { SummaryMode } from "@/lib/api";

export interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  timestamp: Date;
  metadata?: {
    mode?: SummaryMode;
    processingTime?: number;
    wordCount?: number;
    isABTest?: boolean;
  };
}

export interface ExamplePrompt {
  id: string;
  title: string;
  description: string;
  icon: string;
  mode?: SummaryMode;
}

export interface ChatState {
  messages: Message[];
  isLoading: boolean;
  conversationId: number | null;
  summaryMode: SummaryMode;
}