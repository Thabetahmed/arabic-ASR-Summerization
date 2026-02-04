import { Copy, Check } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useState } from "react";
import type { Message } from "@/types/chat";

interface MessageBubbleProps {
  message: Message;
  isStreaming?: boolean;
}

// Thinking animation component
function ThinkingAnimation() {
  return (
    <div className="flex items-center gap-2 py-1">
      <div className="flex gap-1.5">
        <span className="thinking-dot w-2.5 h-2.5 bg-primary rounded-full"></span>
        <span className="thinking-dot w-2.5 h-2.5 bg-primary rounded-full"></span>
        <span className="thinking-dot w-2.5 h-2.5 bg-primary rounded-full"></span>
      </div>
      <span className="text-sm text-muted-foreground mr-2">جاري التلخيص...</span>
    </div>
  );
}

export function MessageBubble({ message, isStreaming = false }: MessageBubbleProps) {
  const [copied, setCopied] = useState(false);
  const isUser = message.role === "user";
  const isEmpty = !message.content || message.content.trim() === "";

  const handleCopy = async () => {
    await navigator.clipboard.writeText(message.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  // Simple markdown-like rendering for AI messages
  const renderContent = (content: string) => {
    if (isUser) return content;

    // Split by lines and handle basic formatting
    const lines = content.split('\n');
    
    return lines.map((line, index) => {
      // Handle bullet points
      if (line.trim().startsWith('•') || line.trim().startsWith('-')) {
        return (
          <li key={index} className="ml-4 mb-1">
            {renderFormattedText(line.replace(/^[\s]*[•-]\s*/, ''))}
          </li>
        );
      }
      
      // Handle bold headers (lines that are **text**)
      if (line.trim().startsWith('**') && line.trim().endsWith('**')) {
        return (
          <p key={index} className="font-semibold mt-3 mb-1">
            {line.replace(/\*\*/g, '')}
          </p>
        );
      }

      // Regular paragraph
      if (line.trim()) {
        return (
          <p key={index} className="mb-2">
            {renderFormattedText(line)}
          </p>
        );
      }

      return null;
    });
  };

  // Handle inline bold text
  const renderFormattedText = (text: string) => {
    const parts = text.split(/(\*\*[^*]+\*\*)/g);
    return parts.map((part, i) => {
      if (part.startsWith('**') && part.endsWith('**')) {
        return <strong key={i}>{part.slice(2, -2)}</strong>;
      }
      return part;
    });
  };

  return (
    <div
      className={`flex w-full mb-4 animate-fade-in ${
        isUser ? "justify-end" : "justify-start"
      }`}
    >
      <div
        className={`relative max-w-[85%] sm:max-w-[70%] ${
          isUser ? "message-bubble-user" : "message-bubble-ai"
        }`}
      >
        <div className="text-sm leading-relaxed">
          {isEmpty && !isUser ? (
            <ThinkingAnimation />
          ) : isUser ? (
            message.content
          ) : (
            renderContent(message.content)
          )}
        </div>
        
        {!isUser && !isEmpty && (
          <div className="flex items-center gap-1 mt-3 pt-2 border-t border-border/50">
            <Button
              variant="ghost"
              size="icon-sm"
              onClick={handleCopy}
              className="h-7 w-7 text-muted-foreground hover:text-foreground"
            >
              {copied ? (
                <Check className="w-3.5 h-3.5 text-primary" />
              ) : (
                <Copy className="w-3.5 h-3.5" />
              )}
            </Button>
          </div>
        )}
      </div>
    </div>
  );
}
