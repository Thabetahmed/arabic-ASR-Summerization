import { useState, useEffect } from "react";
import { SidebarProvider } from "@/components/ui/sidebar";
import { AppSidebar } from "@/components/AppSidebar";
import { ChatHeader } from "@/components/ChatHeader";
import { EmptyState } from "@/components/EmptyState";
import { ChatMessages } from "@/components/ChatMessages";
import { ChatInput } from "@/components/ChatInput";
import { ABTestModal } from "@/components/ABTestModal";
import { SummaryModeSelector } from "@/components/SummaryModeSelector";
import { useToast } from "@/hooks/use-toast";
import {
  summarizeText,
  summarizeTextStreaming,
  generateABTestSummaries,
  submitFeedback,
  createConversation,
  createMessage,
  getConversation,
  updateConversation,
  type SummaryMode,
  type ABTestResponse,
} from "@/lib/api";

// Helper function to generate a smart title from text
function generateSmartTitle(text: string, mode: SummaryMode): string {
  // Clean the text
  const cleanText = text.trim();
  
  // Try to extract a meaningful title
  // 1. If it starts with a header (# or ##), use that
  const headerMatch = cleanText.match(/^#+ (.+?)[\n\r]/);
  if (headerMatch) {
    return headerMatch[1].slice(0, 50);
  }
  
  // 2. Get first meaningful words (skip common Arabic starting phrases)
  const skipPhrases = ['يعيش', 'إن', 'لقد', 'من', 'في', 'على', 'هذا', 'هذه', 'كان', 'كانت'];
  const words = cleanText.split(/\s+/).filter(w => w.length > 1);
  
  let titleWords: string[] = [];
  let startIndex = 0;
  
  // Skip common starting words
  while (startIndex < words.length && skipPhrases.includes(words[startIndex])) {
    startIndex++;
  }
  
  // Get 4-6 meaningful words
  for (let i = startIndex; i < Math.min(startIndex + 6, words.length); i++) {
    titleWords.push(words[i]);
    if (titleWords.join(' ').length > 40) break;
  }
  
  let title = titleWords.join(' ');
  
  // Add mode indicator
  const modeLabels: Record<SummaryMode, string> = {
    detailed: '📝',
    short: '📄',
    bullets: '📋',
    chat: '💬'
  };
  
  if (title.length > 0) {
    return `${modeLabels[mode]} ${title}...`;
  }
  
  // Fallback
  return `${modeLabels[mode]} ملخص جديد`;
}

interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  timestamp: Date;
  metadata?: {
    mode?: SummaryMode;
    processingTime?: number;
    wordCount?: number;
  };
}

const Index = () => {
  const [messages, setMessages] = useState<Message[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [summaryMode, setSummaryMode] = useState<SummaryMode>("detailed");
  const [conversationId, setConversationId] = useState<number | null>(null);
  const [abTestData, setAbTestData] = useState<ABTestResponse | null>(null);
  const [showABTestModal, setShowABTestModal] = useState(false);
  const [refreshTrigger, setRefreshTrigger] = useState(0);
  
  // ✅ NEW: Track the last summary for chatbot context
  const [lastSummaryContext, setLastSummaryContext] = useState<{
    originalText: string;
    summary: string;
    mode: SummaryMode;
  } | null>(null);
  
  const { toast } = useToast();

  // Create conversation on mount
  useEffect(() => {
    const initConversation = async () => {
      try {
        const conversation = await createConversation("جلسة تلخيص جديدة");
        setConversationId(conversation.id);
      } catch (error) {
        console.error("Failed to create conversation:", error);
        toast({
          title: "خطأ في الاتصال",
          description: "تعذر الاتصال بالخادم. يرجى التأكد من تشغيل الخادم الخلفي.",
          variant: "destructive",
        });
      }
    };
    initConversation();
  }, []);

  const handleNewChat = () => {
    setMessages([]);
    setSummaryMode("detailed");
    setAbTestData(null);
    setLastSummaryContext(null); // ✅ NEW: Clear summary context
    // Create new conversation
    createConversation("جلسة تلخيص جديدة").then((conv) => {
      setConversationId(conv.id);
      setRefreshTrigger((prev) => prev + 1);
    });
  };

  const handleSelectConversation = async (convId: number) => {
    try {
      setIsLoading(true);
      const conversation = await getConversation(convId);
      setConversationId(convId);
      
      // Convert API messages to local Message format
      const loadedMessages: Message[] = conversation.messages.map((msg) => ({
        id: msg.id.toString(),
        role: msg.is_user ? "user" : "assistant",
        content: msg.content,
        timestamp: new Date(msg.created_at),
      }));
      
      setMessages(loadedMessages);
      setAbTestData(null);
      setLastSummaryContext(null); // ✅ NEW: Clear summary context when switching conversations
    } catch (error) {
      console.error("Failed to load conversation:", error);
      toast({
        title: "خطأ في التحميل",
        description: "تعذر تحميل المحادثة. يرجى المحاولة مرة أخرى.",
        variant: "destructive",
      });
    } finally {
      setIsLoading(false);
    }
  };

  // Counter for A/B test triggering (every 15th summarization)
  const [summarizeCount, setSummarizeCount] = useState(0);

  const handleSummarize = async (text: string, mode: SummaryMode) => {
    // Trigger A/B test every 15th summarization
    const newCount = summarizeCount + 1;
    setSummarizeCount(newCount);
    
    if (newCount % 15 === 0) {
      return handleABTest(text, mode);
    }
    
    // Original streaming logic
    if (!text.trim()) return;
    
    // Validate minimum word count
    const wordCount = text.trim().split(/\s+/).length;
    if (wordCount < 30) {
      toast({
        title: "النص قصير جداً",
        description: "يرجى إدخال 30 كلمة على الأقل للتلخيص.",
        variant: "destructive",
      });
      return;
    }

    // Add user message
    const userMessage: Message = {
      id: Date.now().toString(),
      role: "user",
      content: text,
      timestamp: new Date(),
      metadata: { mode, wordCount },
    };
    setMessages((prev) => [...prev, userMessage]);
    setIsLoading(true);

    // Create placeholder for streaming AI response
    const aiMessageId = (Date.now() + 1).toString();
    const aiMessage: Message = {
      id: aiMessageId,
      role: "assistant",
      content: "",
      timestamp: new Date(),
      metadata: { mode },
    };
    setMessages((prev) => [...prev, aiMessage]);

    const startTime = Date.now();
    let fullContent = "";

    try {
      // Save user message to database
      if (conversationId) {
        await createMessage(conversationId, text, true);
      }

      // Use streaming API
      await summarizeTextStreaming(
        {
          text,
          mode,
          conversation_id: conversationId || undefined,
        },
        // onToken - update the message content as tokens arrive
        (token: string) => {
          fullContent += token;
          setMessages((prev) =>
            prev.map((msg) =>
              msg.id === aiMessageId
                ? { ...msg, content: fullContent }
                : msg
            )
          );
        },
        // onComplete
        async () => {
          const processingTime = Date.now() - startTime;
          
          // Update final metadata
          setMessages((prev) =>
            prev.map((msg) =>
              msg.id === aiMessageId
                ? {
                    ...msg,
                    content: fullContent,
                    metadata: {
                      mode,
                      processingTime,
                      wordCount: fullContent.split(/\s+/).length,
                    },
                  }
                : msg
            )
          );

          // Save AI message to database
          if (conversationId && fullContent) {
            await createMessage(conversationId, fullContent, false);
            
            // Update conversation title if this is the first message
            if (messages.length === 0) {
              const smartTitle = generateSmartTitle(text, mode);
              await updateConversation(conversationId, smartTitle);
            }
          }

          // Refresh sidebar
          setRefreshTrigger((prev) => prev + 1);

          toast({
            title: "تم إنشاء الملخص",
            description: `تمت المعالجة في ${(processingTime / 1000).toFixed(1)} ثانية`,
          });
          
          setIsLoading(false);
        },
        // onError
        (error: string) => {
          setMessages((prev) =>
            prev.map((msg) =>
              msg.id === aiMessageId
                ? { ...msg, content: `❌ عذراً، حدث خطأ: ${error}` }
                : msg
            )
          );
          
          toast({
            title: "فشل التلخيص",
            description: error,
            variant: "destructive",
          });
          
          setIsLoading(false);
        }
      );
    } catch (error) {
      console.error("Summarization error:", error);
      
      setMessages((prev) =>
        prev.map((msg) =>
          msg.id === aiMessageId
            ? { ...msg, content: `❌ عذراً، حدث خطأ: ${error instanceof Error ? error.message : "خطأ غير معروف"}` }
            : msg
        )
      );

      toast({
        title: "فشل التلخيص",
        description: error instanceof Error ? error.message : "يرجى المحاولة مرة أخرى",
        variant: "destructive",
      });
      
      setIsLoading(false);
    }
  };

  const handleABTest = async (text: string, mode: SummaryMode) => {
    if (!text.trim()) return;
    
    const wordCount = text.trim().split(/\s+/).length;
    if (wordCount < 30) {
      toast({
        title: "النص قصير جداً",
        description: "يرجى إدخال 30 كلمة على الأقل لاختبار A/B.",
        variant: "destructive",
      });
      return;
    }

    // Add user message
    const userMessage: Message = {
      id: Date.now().toString(),
      role: "user",
      content: text,
      timestamp: new Date(),
      metadata: { mode, wordCount },
    };
    setMessages((prev) => [...prev, userMessage]);
    setIsLoading(true);

    try {
      // Save user message to database
      if (conversationId) {
        await createMessage(conversationId, text, true);
      }

      // Generate A/B test summaries
      const response = await generateABTestSummaries(
        text,
        mode,
        conversationId || undefined
      );

      if (response.success && response.summary_a && response.summary_b) {
        setAbTestData(response);
        setShowABTestModal(true);
        
        // ✅ NEW: Save original text for context (summary will be set when user chooses)
        setLastSummaryContext({
          originalText: text,
          summary: "", // Will be updated when user selects
          mode: mode
        });

        toast({
          title: "اختبار A/B جاهز",
          description: "تم إنشاء ملخصين. يرجى اختيار المفضل لديك!",
        });
      } else {
        throw new Error(response.error || "A/B test failed");
      }
    } catch (error) {
      console.error("A/B test error:", error);
      
      const errorMessage: Message = {
        id: (Date.now() + 1).toString(),
        role: "assistant",
        content: `❌ عذراً، حدث خطأ أثناء اختبار A/B: ${error instanceof Error ? error.message : "خطأ غير معروف"}`,
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, errorMessage]);

      toast({
        title: "فشل اختبار A/B",
        description: error instanceof Error ? error.message : "يرجى المحاولة مرة أخرى",
        variant: "destructive",
      });
    } finally {
      setIsLoading(false);
    }
  };

  // ✅ UPDATED: Chat function now includes conversation history and context
  const handleChat = async (message: string) => {
    if (!message.trim()) return;

    const userMessage: Message = {
      id: Date.now().toString(),
      role: "user",
      content: message,
      timestamp: new Date(),
    };
    setMessages((prev) => [...prev, userMessage]);
    setIsLoading(true);

    try {
      if (conversationId) {
        await createMessage(conversationId, message, true);
      }

      // ✅ NEW: Build conversation history (last 6 messages = 3 exchanges)
      const conversationHistory = messages
        .slice(-6)
        .map(msg => ({
          role: msg.role,
          content: msg.content
        }));

      const response = await summarizeText({
        text: message,
        mode: "chat",
        conversation_id: conversationId || undefined,
        conversation_history: conversationHistory,           // ✅ NEW: Send history
        focus_on_last_summary: !!lastSummaryContext,        // ✅ NEW: Focus flag
      });

      if (response.success && response.summary) {
        const aiMessage: Message = {
          id: (Date.now() + 1).toString(),
          role: "assistant",
          content: response.summary,
          timestamp: new Date(),
        };
        setMessages((prev) => [...prev, aiMessage]);

        if (conversationId) {
          await createMessage(conversationId, response.summary, false);
        }

        toast({
          title: "تم الرد",
          description: "تم إنشاء الرد بنجاح",
        });
      } else {
        throw new Error(response.error || "Chat failed");
      }
    } catch (error) {
      console.error("Chat error:", error);
      
      const errorMessage: Message = {
        id: (Date.now() + 1).toString(),
        role: "assistant",
        content: `❌ عذراً، حدث خطأ: ${error instanceof Error ? error.message : "خطأ غير معروف"}`,
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, errorMessage]);

      toast({
        title: "فشل الرد",
        description: error instanceof Error ? error.message : "يرجى المحاولة مرة أخرى",
        variant: "destructive",
      });
    } finally {
      setIsLoading(false);
    }
  };

  const handleFeedbackSubmit = async (
    chosenId: number,
    rejectedId: number,
    rating?: number,
    comment?: string
  ) => {
    if (!abTestData?.ab_test_pair_id) return;

    try {
      const response = await submitFeedback({
        ab_test_pair_id: abTestData.ab_test_pair_id,
        chosen_summary_id: chosenId,
        rejected_summary_id: rejectedId,
        rating,
        comment,
      });

      if (response.success) {
        // Find the chosen summary from abTestData
        const chosenSummary = chosenId === abTestData.summary_a?.summary_id
          ? abTestData.summary_a
          : abTestData.summary_b;

        if (chosenSummary) {
          const aiMessage: Message = {
            id: (Date.now() + 1).toString(),
            role: "assistant",
            content: chosenSummary.summary_text,
            timestamp: new Date(),
            metadata: {
              mode: chosenSummary.metadata.mode as SummaryMode,
              processingTime: abTestData.processing_time_ms,
              wordCount: chosenSummary.metadata.output_words,
            },
          };
          setMessages((prev) => [...prev, aiMessage]);

          // ✅ NEW: Update summary context with chosen summary
          if (lastSummaryContext) {
            setLastSummaryContext({
              ...lastSummaryContext,
              summary: chosenSummary.summary_text
            });
          }

          // Save to database
          if (conversationId) {
            await createMessage(conversationId, chosenSummary.summary_text, false);
          }
        }

        toast({
          title: "شكراً لك!",
          description: "ملاحظاتك تساعد في تحسين النموذج. 🎉",
        });

        setShowABTestModal(false);
        setAbTestData(null);
      } else {
        throw new Error("Failed to submit feedback");
      }
    } catch (error) {
      console.error("Feedback submission error:", error);
      toast({
        title: "فشل التقييم",
        description: "تعذر حفظ ملاحظاتك. يرجى المحاولة مرة أخرى.",
        variant: "destructive",
      });
    }
  };

  const handleSendMessage = async (content: string) => {
    await handleChat(content);
  };

  const handleModeSelect = (mode: SummaryMode) => {
    setSummaryMode(mode);
    const modeNames: Record<SummaryMode, string> = {
      detailed: "تفصيلي",
      short: "مختصر",
      bullets: "نقاط",
      chat: "محادثة" // ✅ Added for completeness
    };
    toast({
      title: `الوضع: ${modeNames[mode]}`,
      description: `سيتم إنشاء الملخصات بوضع ${modeNames[mode]}`,
    });
  };

  return (
    <SidebarProvider>
      <div className="flex min-h-screen w-full bg-background">
        <AppSidebar 
          onNewChat={handleNewChat}
          onSelectConversation={handleSelectConversation}
          currentConversationId={conversationId}
          refreshTrigger={refreshTrigger}
        />
        
        <div className="flex flex-col flex-1 min-w-0">
          <ChatHeader onNewChat={handleNewChat} />
          
          <main className="flex-1 flex flex-col overflow-hidden">
            {messages.length === 0 ? (
              <EmptyState 
                  selectedMode={summaryMode} 
                  onPromptSelect={handleModeSelect} 
                />
            ) : (
              <ChatMessages messages={messages} />
            )}
          </main>
          
          <ChatInput
            onSend={handleSendMessage}
            onSummarize={handleSummarize}
            isLoading={isLoading}
            currentMode={summaryMode}
            onModeChange={handleModeSelect}
          />
        </div>
      </div>

      {showABTestModal && abTestData && (
        <ABTestModal
          abTestData={abTestData}
          onFeedbackSubmit={handleFeedbackSubmit}
          onClose={() => {
            setShowABTestModal(false);
            setAbTestData(null);
            // Still add a summary to messages even if user skips
            if (abTestData.summary_a) {
              const aiMessage: Message = {
                id: (Date.now() + 1).toString(),
                role: "assistant",
                content: abTestData.summary_a.summary_text,
                timestamp: new Date(),
              };
              setMessages((prev) => [...prev, aiMessage]);
              
              // ✅ NEW: Update context even if user skips
              if (lastSummaryContext) {
                setLastSummaryContext({
                  ...lastSummaryContext,
                  summary: abTestData.summary_a.summary_text
                });
              }
            }
          }}
        />
      )}
    </SidebarProvider>
  );
};

export default Index;