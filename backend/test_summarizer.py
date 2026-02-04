# test_summarizer.py
# Place this file in your backend folder next to summarizer_service.py

import sys
import logging
import os
from datetime import datetime
from app.services.summarizer_service import summarizer_service

# Setup logging to see all debug messages
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

def save_output_to_file(summary: str, metadata: dict, test_text: str):
    """Save the summary output to a UTF-8 text file"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"summary_output_{timestamp}.txt"
    
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            f.write("=" * 80 + "\n")
            f.write("ARABIC SUMMARIZATION TEST OUTPUT\n")
            f.write("=" * 80 + "\n\n")
            
            f.write("INPUT TEXT:\n")
            f.write("-" * 80 + "\n")
            f.write(test_text + "\n")
            f.write("-" * 80 + "\n\n")
            
            f.write("SUMMARY OUTPUT:\n")
            f.write("-" * 80 + "\n")
            f.write(summary + "\n")
            f.write("-" * 80 + "\n\n")
            
            f.write("METADATA:\n")
            for key, value in metadata.items():
                f.write(f"  {key}: {value}\n")
        
        print(f"\n💾 Output saved to: {filename}")
        print(f"   You can open this file in Notepad or any text editor to see the Arabic properly!")
        return filename
    except Exception as e:
        print(f"❌ Failed to save file: {str(e)}")
        return None


def test_arabic_summarization():
    """Test the summarizer with hardcoded Arabic text"""
    
    print("=" * 80)
    print("🧪 TESTING ARABIC SUMMARIZATION SERVICE")
    print("=" * 80)
    
    # Test with longer, more complex Arabic text to force Arabic response
    test_text = """
    الذكاء الاصطناعي هو فرع من علوم الحاسوب يهتم بإنشاء أنظمة قادرة على أداء مهام تتطلب ذكاءً بشرياً.
    يشمل ذلك التعلم والاستدلال وحل المشكلات والإدراك وفهم اللغة الطبيعية.
    تطبيقات الذكاء الاصطناعي موجودة في كل مكان، من المساعدات الصوتية إلى السيارات ذاتية القيادة.
    التطور السريع في هذا المجال يفتح آفاقاً جديدة ويطرح تحديات أخلاقية مهمة.
    من المتوقع أن يستمر الذكاء الاصطناعي في تحويل مختلف جوانب حياتنا في السنوات القادمة.
    يعتمد الذكاء الاصطناعي على تقنيات متنوعة مثل التعلم الآلي والشبكات العصبية العميقة ومعالجة اللغات الطبيعية.
    هذه التقنيات تتطور بسرعة كبيرة مما يجعل الآلات أكثر قدرة على فهم السياق واتخاذ القرارات المعقدة.
    """
    
    print("\n📝 Test Input:")
    print(f"Text preview: {test_text[:150]}...")
    print(f"Length: {len(test_text)} characters")
    print(f"Word count: {len(test_text.split())} words")
    
    # Check Arabic content
    arabic_chars = sum(1 for c in test_text if '\u0600' <= c <= '\u06FF')
    print(f"Arabic characters: {arabic_chars}")
    
    print("\n" + "=" * 80)
    print("🔥 STARTING SUMMARIZATION...")
    print("=" * 80)
    
    try:
        # Test the summarizer
        summary, error, time_ms, metadata = summarizer_service.summarize(
            text=test_text.strip(),
            mode="detailed",
            temperature=0.15,
            top_p=0.85
        )
        
        print("\n" + "=" * 80)
        print("📊 RESULTS")
        print("=" * 80)
        
        if error:
            print(f"❌ ERROR: {error}")
            return False
        
        print(f"✅ Success!")
        print(f"\n📄 Summary (may look garbled in terminal, check saved file):")
        print("-" * 80)
        print(summary)
        print("-" * 80)
        
        print(f"\n📈 Metadata:")
        print(f"   Processing time: {time_ms}ms")
        print(f"   Input words: {metadata.get('input_words', 0)}")
        print(f"   Output words: {metadata.get('output_words', 0)}")
        print(f"   Chunks processed: {metadata.get('chunks_processed', 0)}")
        print(f"   Temperature: {metadata.get('temperature', 0)}")
        
        # Check if output is Arabic
        arabic_in_output = sum(1 for c in summary if '\u0600' <= c <= '\u06FF')
        total_in_output = len(summary.replace(' ', '').replace('\n', ''))
        
        if total_in_output > 0:
            arabic_ratio = arabic_in_output / total_in_output
            print(f"\n🔍 Output Analysis:")
            print(f"   Arabic characters: {arabic_in_output}/{total_in_output}")
            print(f"   Arabic ratio: {arabic_ratio:.1%}")
            
            if arabic_ratio < 0.5:
                print(f"   ⚠️  WARNING: Less than 50% Arabic characters in output!")
                print(f"   This suggests the model is not responding in Arabic.")
                success = False
            else:
                print(f"   ✅ Output is properly in Arabic!")
                success = True
        else:
            success = False
        
        # Save output to file
        saved_file = save_output_to_file(summary, metadata, test_text.strip())
        
        if saved_file:
            print(f"\n📖 To view the Arabic text properly:")
            print(f"   1. Open {saved_file} in Notepad")
            print(f"   2. Or use Windows Terminal instead of Command Prompt")
            print(f"   3. Or check the web interface when you run the API")
        
        return success
        
    except Exception as e:
        print(f"\n❌ EXCEPTION OCCURRED: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    print("\n🚀 Starting Summarization Service Test\n")
    
    # Skip device info test, go straight to summarization
    test_passed = test_arabic_summarization()
    
    print("\n" + "=" * 80)
    print("📋 TEST SUMMARY")
    print("=" * 80)
    print(f"Summarization Test: {'✅ PASSED' if test_passed else '❌ FAILED'}")
    print("=" * 80)
    
    # Exit with appropriate code
    sys.exit(0 if test_passed else 1)