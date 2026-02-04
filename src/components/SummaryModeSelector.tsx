import { FileText, Hash, List } from "lucide-react";
import type { SummaryMode } from "@/lib/api";

interface SummaryModeSelectorProps {
  selectedMode: SummaryMode;
  onModeChange: (mode: SummaryMode) => void;
}

const modes: Array<{
  value: SummaryMode;
  label: string;
  icon: typeof FileText;
  description: string;
}> = [
  {
    value: "detailed",
    label: "تفصيلي",
    icon: FileText,
    description: "ملخص شامل",
  },
  {
    value: "short",
    label: "مختصر",
    icon: Hash,
    description: "نظرة عامة سريعة",
  },
  {
    value: "bullets",
    label: "نقاط",
    icon: List,
    description: "النقاط الرئيسية",
  },
];

export function SummaryModeSelector({ selectedMode, onModeChange }: SummaryModeSelectorProps) {
  return (
    <div className="flex items-center gap-2 p-2 bg-muted/50 rounded-xl">
      {modes.map((mode) => {
        const Icon = mode.icon;
        const isSelected = selectedMode === mode.value;
        
        return (
          <button
            key={mode.value}
            onClick={() => onModeChange(mode.value)}
            className={`flex items-center gap-2 px-4 py-2.5 rounded-lg transition-all ${
              isSelected
                ? "bg-primary text-primary-foreground shadow-sm"
                : "hover:bg-muted text-muted-foreground hover:text-foreground"
            }`}
            title={mode.description}
          >
            <Icon className="w-4 h-4" />
            <span className="text-sm font-medium">{mode.label}</span>
          </button>
        );
      })}
    </div>
  );
}