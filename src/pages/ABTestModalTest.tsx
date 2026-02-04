import { useState } from "react";
import { ABTestModal } from "@/components/ABTestModal";
import type { ABTestResponse } from "@/lib/api";

export default function ABTestModalTest() {
  const [showModal, setShowModal] = useState(true);

  // Mock A/B test data
  const mockABTestData: ABTestResponse = {
    success: true,
    ab_test_pair_id: 123,
    processing_time_ms: 4500,
    summary_a: {
      summary_id: 1,
      summary_text: "This is a mock summary A. It is concise and informative.",
      metadata: {
        input_words: 100,
        output_words: 20,
        chunks_processed: 1,
        mode: "detailed",
        temperature: 0.7,
        top_p: 0.9,
      },
    },
    summary_b: {
      summary_id: 2,
      summary_text: "This is a mock summary B. It has a slightly different phrasing.",
      metadata: {
        input_words: 100,
        output_words: 22,
        chunks_processed: 1,
        mode: "detailed",
        temperature: 0.7,
        top_p: 0.9,
      },
    },
  };

  const handleFeedbackSubmit = (
    chosenId: number,
    rejectedId: number,
    rating?: number,
    comment?: string
  ) => {
    console.log("Feedback submitted:", { chosenId, rejectedId, rating, comment });
    setShowModal(false);
  };

  return (
    <>
      {showModal && (
        <ABTestModal
          abTestData={mockABTestData}
          onFeedbackSubmit={handleFeedbackSubmit}
          onClose={() => setShowModal(false)}
        />
      )}
    </>
  );
}
