import { FileText, Hash, List, Sparkles } from "lucide-react";
import type { ExamplePrompt } from "@/types/chat";

interface EmptyStateProps {
  selectedMode: string; // new prop to indicate the active mode
  onPromptSelect: (mode: string) => void;
}

const examplePrompts: ExamplePrompt[] = [
  {
    id: "detailed",
    title: "تفصيلي",
    description: "احصل على ملخص شامل ومفصّل",
    icon: "FileText",
  },
  {
    id: "short",
    title: "مختصر",
    description: "احصل على نظرة عامة سريعة",
    icon: "Hash",
  },
  {
    id: "bullets",
    title: "نقاط",
    description: "لخّص النقاط الرئيسية في شكل نقاط",
    icon: "List",
  },
];

const iconMap = {
  FileText, // Detailed
  Hash,     // Short
  List,     // Bullets
};

export function EmptyState({ selectedMode, onPromptSelect }: EmptyStateProps) {
  return (
    <div className="flex flex-col items-center justify-center min-h-[60vh] px-4 animate-fade-in">
      {/* Logo */}
      <div className="flex items-center justify-center w-16 h-16 mb-6 rounded-2xl bg-primary/10">
        <Sparkles className="w-8 h-8 text-primary" />
      </div>
      
      <h2 className="text-2xl font-semibold text-foreground mb-2">
        مرحباً بك في الملخّص
      </h2>
      <p className="text-muted-foreground text-center mb-10 max-w-md">
        اكتب أو تحدث بالمحتوى الخاص بك واحصل على ملخصات ذكية فورية
      </p>

      {/* Example Prompt Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 w-full max-w-2xl" dir="rtl">
        {examplePrompts.map((prompt) => {
          const Icon = iconMap[prompt.icon as keyof typeof iconMap];
           const isSelected = selectedMode === prompt.id

          return (
  <button
    key={prompt.id}
    onClick={() => onPromptSelect(prompt.id)} // CHANGED: was prompt.title
    className={`
      prompt-card text-left group transition-colors
      rounded-lg p-3
      ${isSelected 
        ? "bg-primary/20 border-2 border-primary shadow-sm" 
        : "bg-background border border-muted hover:bg-primary/10 hover:border-primary"}
    `}
  >
              <div className="flex items-center gap-3 mb-2">
                <div className={`flex items-center justify-center w-9 h-9 rounded-lg transition-colors 
                  ${isSelected ? "bg-primary/30" : "bg-primary/10 group-hover:bg-primary/20"}`}>
                  <Icon className="w-4 h-4 text-primary" />
                </div>
              </div>
              <h3 className="font-medium text-foreground text-sm mb-1">{prompt.title}</h3>
              <p className="text-xs text-muted-foreground leading-relaxed">{prompt.description}</p>
            </button>
          );
        })}
      </div>
    </div>
  );
}
