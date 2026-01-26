"""
Simple API connectivity test script
Run this to quickly test if your OpenRouter API is working.
"""

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def test_api_connection():
    """Simple test of API connectivity."""
    print("=" * 70)
    print("OpenRouter API Connection Test")
    print("=" * 70)
    print()
    
    # Check if API key exists
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        print("❌ ERROR: OPENROUTER_API_KEY not found!")
        print("\nTo fix this:")
        print("1. Create a .env file in the project root")
        print("2. Add this line: OPENROUTER_API_KEY=your_api_key_here")
        print("3. Get your API key from: https://openrouter.ai/keys")
        return False
    
    print(f"✅ API Key found (first 10 chars): {api_key[:10]}...")
    print(f"   Key length: {len(api_key)} characters")
    print()
    
    # Test with LLMParser
    try:
        from llm_parser import LLMParser
        
        print("Testing API connection...")
        print("-" * 70)
        
        # Try default model
        model = os.getenv("OPENROUTER_MODEL", "anthropic/claude-3.5-sonnet")
        print(f"Model: {model}")
        
        parser = LLMParser(model=model)
        success = parser.test_api_connection()
        
        if success:
            print("\n" + "=" * 70)
            print("✅ SUCCESS! API connection is working!")
            print("=" * 70)
            return True
        else:
            print("\n" + "=" * 70)
            print("❌ FAILED! API connection test failed.")
            print("=" * 70)
            print("\nPossible issues:")
            print("1. Network connectivity - check your internet connection")
            print("2. Proxy settings - if behind a proxy, configure HTTP_PROXY/HTTPS_PROXY")
            print("3. Firewall - ensure openrouter.ai is not blocked")
            print("4. API key validity - verify your key at https://openrouter.ai/keys")
            print("5. SSL/TLS issues - try updating Python or certificates")
            return False
            
    except ImportError as e:
        print(f"❌ ERROR: Could not import llm_parser: {e}")
        print("Make sure you're in the correct directory and dependencies are installed.")
        return False
    except ValueError as e:
        print(f"❌ ERROR: {e}")
        return False
    except Exception as e:
        print(f"❌ ERROR: {type(e).__name__}: {e}")
        print("\nThis might be a network/SSL issue. Try:")
        print("1. Check your internet connection")
        print("2. If behind a proxy, set environment variables:")
        print("   set HTTP_PROXY=http://proxy:port")
        print("   set HTTPS_PROXY=http://proxy:port")
        print("3. Check firewall settings")
        return False

if __name__ == "__main__":
    test_api_connection()
