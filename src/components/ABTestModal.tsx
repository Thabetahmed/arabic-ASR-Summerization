import { useState } from "react";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Textarea } from "@/components/ui/textarea";
import { Slider } from "@/components/ui/slider";
import { CheckCircle2 } from "lucide-react";
import type { ABTestResponse } from "@/lib/api";

interface ABTestModalProps {
  abTestData: ABTestResponse;
  onFeedbackSubmit: (
    chosenId: number,
    rejectedId: number,
    rating?: number,
    comment?: string
  ) => void;
  onClose: () => void;
}

export function ABTestModal({
  abTestData,
  onFeedbackSubmit,
  onClose,
}: ABTestModalProps) {
  const [rating, setRating] = useState<number[]>([4]);
  const [comment, setComment] = useState("");
  const [selected, setSelected] = useState<"A" | "B" | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  if (!abTestData.summary_a || !abTestData.summary_b) return null;

  const handleSubmit = async () => {
    if (!selected || isSubmitting) return;
    
    setIsSubmitting(true);
    
    const chosen =
      selected === "A"
        ? abTestData.summary_a
        : abTestData.summary_b;
    const rejected =
      selected === "A"
        ? abTestData.summary_b
        : abTestData.summary_a;

    try {
      await onFeedbackSubmit(
        chosen.summary_id,
        rejected.summary_id,
        rating[0],
        comment.trim() || undefined
      );
    } catch (error) {
      setIsSubmitting(false);
      // Error is already handled in parent component
    }
  };

  return (
    <Dialog open onOpenChange={onClose}>
      <DialogContent className="max-w-6xl p-0 overflow-hidden">
        <DialogHeader className="px-6 pt-6">
          <DialogTitle className="text-2xl font-semibold">
            مقارنة الملخصات A/B
          </DialogTitle>
          <DialogDescription className="text-muted-foreground">
            تم إنشاء ملخصين. اختر الملخص الذي تفضله.
          </DialogDescription>
        </DialogHeader>

        {/* Summaries */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 px-6 py-4">
          {/* Summary A */}
          <Card
            className={`relative transition border-2 ${
              selected === "A"
                ? "border-primary"
                : "border-border hover:border-muted-foreground/40"
            }`}
          >
            <CardHeader className="flex flex-row items-center justify-between">
              <Badge variant="secondary">الملخص أ</Badge>
              {selected === "A" && (
                <CheckCircle2 className="text-primary w-5 h-5" />
              )}
            </CardHeader>
            <CardContent className="space-y-4">
              <p className="text-sm leading-relaxed whitespace-pre-wrap">
                {abTestData.summary_a.summary_text}
              </p>

              <Button
                className="w-full"
                variant={selected === "A" ? "default" : "outline"}
                onClick={() => setSelected("A")}
                disabled={isSubmitting}
              >
                {selected === "A" ? "✓ تم الاختيار" : "اختر الملخص أ"}
              </Button>
            </CardContent>
          </Card>

          {/* Summary B */}
          <Card
            className={`relative transition border-2 ${
              selected === "B"
                ? "border-primary"
                : "border-border hover:border-muted-foreground/40"
            }`}
          >
            <CardHeader className="flex flex-row items-center justify-between">
              <Badge variant="secondary">الملخص ب</Badge>
              {selected === "B" && (
                <CheckCircle2 className="text-primary w-5 h-5" />
              )}
            </CardHeader>
            <CardContent className="space-y-4">
              <p className="text-sm leading-relaxed whitespace-pre-wrap">
                {abTestData.summary_b.summary_text}
              </p>

              <Button
                className="w-full"
                variant={selected === "B" ? "default" : "outline"}
                onClick={() => setSelected("B")}
                disabled={isSubmitting}
              >
                {selected === "B" ? "✓ تم الاختيار" : "اختر الملخص ب"}
              </Button>
            </CardContent>
          </Card>
        </div>

        {/* Feedback */}
        <div className="border-t px-6 py-5 space-y-4 bg-muted/30">
          <div>
            <p className="text-sm font-medium mb-2">
              قيّم الملخص المختار (اختياري)
            </p>
            <Slider
              value={rating}
              onValueChange={setRating}
              min={1}
              max={5}
              step={1}
              className="max-w-xs"
              disabled={isSubmitting}
            />
            <p className="text-xs text-muted-foreground mt-1">
              التقييم: {rating[0]} / 5
            </p>
          </div>

          <div>
            <p className="text-sm font-medium mb-2">
              ملاحظات إضافية (اختياري)
            </p>
            <Textarea
              placeholder="ما الذي جعل هذا الملخص أفضل؟"
              value={comment}
              onChange={(e) => setComment(e.target.value)}
              className="resize-none"
              disabled={isSubmitting}
            />
          </div>

          <div className="flex justify-end gap-2">
            <Button 
              variant="ghost" 
              onClick={onClose}
              disabled={isSubmitting}
            >
              تخطي
            </Button>
            <Button 
              onClick={handleSubmit}
              disabled={!selected || isSubmitting}
            >
              {isSubmitting ? "جاري الإرسال..." : "إرسال التقييم"}
            </Button>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
}