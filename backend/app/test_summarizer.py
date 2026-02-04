"""
Quick test script for the summarizer integration
Run this after setting up to verify everything works
"""

import requests
import json
from typing import Dict, Any

# Configuration
BASE_URL = "http://localhost:8000"
API_PREFIX = "/api"

# Test Arabic text
TEST_TEXT = """
الذكاء الاصطناعي هو فرع من علوم الحاسوب يهدف إلى إنشاء أنظمة قادرة على أداء مهام تتطلب 
ذكاءً بشريًا. يشمل ذلك التعلم والاستدلال وحل المشكلات. شهد الذكاء الاصطناعي تطورًا كبيرًا 
في السنوات الأخيرة بفضل التقدم في التعلم العميق وتوفر البيانات الضخمة. تطبيقات الذكاء 
الاصطناعي متنوعة وتشمل معالجة اللغة الطبيعية والرؤية الحاسوبية والروبوتات. يستخدم الذكاء 
الاصطناعي اليوم في مجالات مثل الرعاية الصحية والتمويل والنقل والتعليم. مع ذلك، يثير 
الذكاء الاصطناعي أيضًا تساؤلات أخلاقية حول الخصوصية والتحيز والتأثير على سوق العمل.
"""


def print_section(title: str):
    """Print a formatted section header"""
    print("\n" + "="*80)
    print(f"  {title}")
    print("="*80 + "\n")


def test_service_status():
    """Test 1: Check if service is running"""
    print_section("TEST 1: Service Status")
    
    try:
        response = requests.get(f"{BASE_URL}{API_PREFIX}/summarize/status")
        data = response.json()
        
        print(f"✅ Service is running")
        print(f"   Device: {data.get('device')}")
        print(f"   CUDA Available: {data.get('cuda_available')}")
        print(f"   Model Loaded: {data.get('model_loaded')}")
        print(f"   Available Modes: {data.get('available_modes')}")
        
        if data.get('cuda_available'):
            print(f"   GPU: {data.get('cuda_device_name')}")
            print(f"   Memory: {data.get('cuda_memory_allocated')}")
        
        return True
    except Exception as e:
        print(f"❌ Service check failed: {e}")
        return False


def test_load_model():
    """Test 2: Load the model"""
    print_section("TEST 2: Load Model")
    
    try:
        response = requests.post(f"{BASE_URL}{API_PREFIX}/summarize/load-model")
        data = response.json()
        
        if data.get('success'):
            print(f"✅ Model loaded successfully")
            print(f"   Model Path: {data.get('model_path')}")
            print(f"   Base Model: {data.get('base_model')}")
        else:
            print(f"❌ Model loading failed")
        
        return data.get('success')
    except Exception as e:
        print(f"❌ Model loading test failed: {e}")
        return False


def test_basic_summarization():
    """Test 3: Basic summarization"""
    print_section("TEST 3: Basic Summarization")
    
    for mode in ["detailed", "short", "bullets"]:
        print(f"\n--- Testing mode: {mode} ---")
        
        try:
            response = requests.post(
                f"{BASE_URL}{API_PREFIX}/summarize/",
                json={
                    "conversation_id":1,
                    "text": TEST_TEXT,
                    "mode": mode
                }
            )
            data = response.json()
            
            if data.get('success'):
                print(f"✅ {mode.upper()} summary generated")
                print(f"   Processing time: {data['processing_time_ms']}ms")
                print(f"   Input words: {data['metainfo']['input_words']}")
                print(f"   Output words: {data['metainfo']['output_words']}")
                print(f"   Compression ratio: {data['metainfo']['input_words'] / data['metainfo']['output_words']:.2f}x")
                print(f"   Summary ID: {data.get('summary_id')}")
                print(f"\n   Summary preview:")
                print(f"   {data['summary'][:150]}...")
            else:
                print(f"❌ {mode.upper()} summary failed: {data.get('error')}")
        
        except Exception as e:
            print(f"❌ {mode.upper()} test failed: {e}")


def test_ab_testing():
    """Test 4: A/B testing"""
    print_section("TEST 4: A/B Testing")
    
    try:
        response = requests.post(
            f"{BASE_URL}{API_PREFIX}/summarize/ab-test",
            json={
                "conversation_id":1,
                "text": TEST_TEXT,
                "mode": "detailed"
            }
        )
        data = response.json()
        
        if data.get('success'):
            print(f"✅ A/B test completed")
            print(f"   Processing time: {data['processing_time_ms']}ms")
            print(f"   AB Test Pair ID: {data['ab_test_pair_id']}")
            
            print(f"\n   Summary A:")
            print(f"   - ID: {data['summary_a']['summary_id']}")
            print(f"   - Temperature: {data['summary_a']['metainfo']['temperature']}")
            print(f"   - Words: {data['summary_a']['metainfo']['output_words']}")
            print(f"   - Preview: {data['summary_a']['summary_text'][:100]}...")
            
            print(f"\n   Summary B:")
            print(f"   - ID: {data['summary_b']['summary_id']}")
            print(f"   - Temperature: {data['summary_b']['metainfo']['temperature']}")
            print(f"   - Words: {data['summary_b']['metainfo']['output_words']}")
            print(f"   - Preview: {data['summary_b']['summary_text'][:100]}...")
            
            # Return data for feedback test
            return {
                'pair_id': data['ab_test_pair_id'],
                'summary_a_id': data['summary_a']['summary_id'],
                'summary_b_id': data['summary_b']['summary_id']
            }
        else:
            print(f"❌ A/B test failed: {data.get('error')}")
            return None
    
    except Exception as e:
        print(f"❌ A/B test failed: {e}")
        return None


def test_feedback_submission(ab_data: Dict[str, Any]):
    """Test 5: Submit feedback"""
    print_section("TEST 5: Feedback Submission")
    
    if not ab_data:
        print("⚠️  Skipping feedback test (no A/B data)")
        return False
    
    try:
        response = requests.post(
            f"{BASE_URL}{API_PREFIX}/summarize/feedback",
            json={
                "ab_test_pair_id": ab_data['pair_id'],
                "chosen_summary_id": ab_data['summary_a_id'],
                "rejected_summary_id": ab_data['summary_b_id'],
                "rating": 5,
                "comment": "اختبار تلقائي - الملخص الأول أفضل"
            }
        )
        data = response.json()
        
        if data.get('success'):
            print(f"✅ Feedback submitted successfully")
            print(f"   Feedback ID: {data.get('feedback_id')}")
            print(f"   Message: {data.get('message')}")
            return True
        else:
            print(f"❌ Feedback submission failed")
            return False
    
    except Exception as e:
        print(f"❌ Feedback test failed: {e}")
        return False


def test_statistics():
    """Test 6: Get statistics"""
    print_section("TEST 6: Statistics")
    
    try:
        response = requests.get(f"{BASE_URL}{API_PREFIX}/summarize/stats")
        data = response.json()
        
        print(f"✅ Statistics retrieved")
        print(f"   Total summaries: {data.get('total_summaries')}")
        print(f"   A/B tests conducted: {data.get('ab_tests_conducted')}")
        print(f"   Feedback collected: {data.get('feedback_collected')}")
        print(f"   Avg processing time: {data.get('avg_processing_time_ms')}ms")
        print(f"   Avg compression ratio: {data.get('avg_compression_ratio', 0):.2f}x")
        print(f"   Mode distribution: {json.dumps(data.get('mode_distribution', {}), indent=6)}")
        
        return True
    except Exception as e:
        print(f"❌ Statistics test failed: {e}")
        return False


def test_history():
    """Test 7: Get history"""
    print_section("TEST 7: Summary History")
    
    try:
        response = requests.get(f"{BASE_URL}{API_PREFIX}/summarize/history?limit=5")
        data = response.json()
        
        print(f"✅ History retrieved")
        print(f"   Total records: {len(data)}")
        
        for i, summary in enumerate(data[:3], 1):
            print(f"\n   Summary {i}:")
            print(f"   - ID: {summary['id']}")
            print(f"   - Mode: {summary['mode']}")
            print(f"   - Input words: {summary['input_word_count']}")
            print(f"   - Output words: {summary['output_word_count']}")
            print(f"   - Is A/B test: {summary['is_ab_test']}")
            print(f"   - Created: {summary['created_at']}")
        
        return True
    except Exception as e:
        print(f"❌ History test failed: {e}")
        return False


def test_export_training_data():
    """Test 8: Export training data"""
    print_section("TEST 8: Export Training Data")
    
    try:
        response = requests.get(f"{BASE_URL}{API_PREFIX}/summarize/feedback/export?limit=10")
        data = response.json()
        
        print(f"✅ Training data exported")
        print(f"   Total records: {data.get('total_records')}")
        
        if data.get('total_records') > 0:
            sample = data['data'][0]
            print(f"\n   Sample record:")
            print(f"   - Mode: {sample['prompt']['mode']}")
            print(f"   - Chosen temp: {sample['chosen']['temperature']}")
            print(f"   - Rejected temp: {sample['rejected']['temperature']}")
            print(f"   - Rating: {sample.get('rating')}")
        
        return True
    except Exception as e:
        print(f"❌ Export test failed: {e}")
        return False


def main():
    """Run all tests"""
    print("\n" + "🚀 " * 40)
    print("  ARABIC SUMMARIZER INTEGRATION TEST SUITE")
    print("🚀 " * 40)
    
    results = {}
    
    # Run tests in sequence
    results['service_status'] = test_service_status()
    
    if results['service_status']:
        results['load_model'] = test_load_model()
        
        if results['load_model']:
            results['basic_summarization'] = test_basic_summarization()
            ab_data = test_ab_testing()
            results['ab_testing'] = ab_data is not None
            
            if ab_data:
                results['feedback'] = test_feedback_submission(ab_data)
            
            results['statistics'] = test_statistics()
            results['history'] = test_history()
            results['export'] = test_export_training_data()
    
    # Print summary
    print_section("TEST SUMMARY")
    
    total_tests = len(results)
    passed_tests = sum(1 for v in results.values() if v)
    
    for test_name, passed in results.items():
        status = "✅ PASSED" if passed else "❌ FAILED"
        print(f"{status} - {test_name.replace('_', ' ').title()}")
    
    print(f"\n{'='*80}")
    print(f"  Results: {passed_tests}/{total_tests} tests passed")
    print(f"{'='*80}\n")
    
    if passed_tests == total_tests:
        print("🎉 All tests passed! Your summarizer integration is working perfectly!")
    elif passed_tests > 0:
        print("⚠️  Some tests failed. Check the logs above for details.")
    else:
        print("❌ All tests failed. Please check your setup and try again.")
    
    return passed_tests == total_tests


if __name__ == "__main__":
    try:
        success = main()
        exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\n⚠️  Tests interrupted by user")
        exit(1)
    except Exception as e:
        print(f"\n\n❌ Unexpected error: {e}")
        exit(1)