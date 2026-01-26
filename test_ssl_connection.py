"""
Quick SSL diagnostic script
Run this to diagnose SSL connection issues
"""

import os
import ssl
import urllib.request
from dotenv import load_dotenv

load_dotenv()

print("=" * 70)
print("SSL Connection Diagnostic")
print("=" * 70)
print()

# Test 1: Basic HTTPS connection
print("Test 1: Basic HTTPS connection to OpenRouter...")
try:
    context = ssl.create_default_context()
    # Add User-Agent header to avoid 403
    req = urllib.request.Request('https://openrouter.ai')
    req.add_header('User-Agent', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
    
    with urllib.request.urlopen(req, context=context, timeout=10) as response:
        print(f"✅ SUCCESS! Status: {response.status}")
        print(f"   Can reach OpenRouter via HTTPS")
        print(f"   SSL/TLS connection is working!")
except urllib.error.HTTPError as e:
    if e.code == 403:
        print(f"⚠️  Got 403 Forbidden (this is actually OK!)")
        print(f"   OpenRouter blocks simple HTTP requests, but SSL is working!")
        print(f"   The API client will work fine - this is just a website protection.")
    else:
        print(f"❌ HTTP Error {e.code}: {e.reason}")
except Exception as e:
    error_str = str(e)
    if "EOF" in error_str or "protocol" in error_str:
        print(f"❌ SSL Protocol Error: {e}")
        print("   This indicates SSL/TLS handshake failure")
        print("   Check proxy, firewall, or network settings")
    else:
        print(f"❌ FAILED: {e}")
print()

# Test 2: Check proxy settings
print("Test 2: Checking proxy settings...")
http_proxy = os.getenv("HTTP_PROXY") or os.getenv("http_proxy")
https_proxy = os.getenv("HTTPS_PROXY") or os.getenv("https_proxy")

if http_proxy or https_proxy:
    print(f"⚠️  Proxy detected:")
    if http_proxy:
        print(f"   HTTP_PROXY: {http_proxy}")
    if https_proxy:
        print(f"   HTTPS_PROXY: {https_proxy}")
    print("   Proxy might be interfering with SSL")
else:
    print("✅ No proxy configured")
print()

# Test 3: Check certificates
print("Test 3: Checking SSL certificates...")
try:
    import certifi
    cert_path = certifi.where()
    if os.path.exists(cert_path):
        print(f"✅ Certificates found: {cert_path}")
        print(f"   File size: {os.path.getsize(cert_path)} bytes")
    else:
        print(f"❌ Certificate file not found: {cert_path}")
except ImportError:
    print("⚠️  certifi not installed. Install with: pip install certifi")
except Exception as e:
    print(f"❌ Error checking certificates: {e}")
print()

# Test 4: Test with OpenAI client
print("Test 4: Testing OpenAI client connection...")
try:
    from openai import OpenAI
    
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        print("❌ OPENROUTER_API_KEY not found in environment")
    else:
        print(f"✅ API Key found (first 10 chars): {api_key[:10]}...")
        
        # Try to create client
        client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=api_key,
        )
        
        # Try a minimal request
        print("   Attempting minimal API call...")
        response = client.chat.completions.create(
            model="anthropic/claude-3-haiku",
            messages=[{"role": "user", "content": "Say OK"}],
            max_tokens=10,
            timeout=30.0  # Increased timeout
        )
        print("✅ SUCCESS! API client can connect and make requests!")
        print(f"   Response: {response.choices[0].message.content}")
        print(f"   ✅ Your API is fully working!")
        
except Exception as e:
    error_str = str(e)
    print(f"❌ FAILED: {error_str}")
    
    if "EOF" in error_str or ("SSL" in error_str and "protocol" in error_str):
        print("\n   This is an SSL/TLS handshake error.")
        print("   Common causes:")
        print("   1. Proxy intercepting SSL connections")
        print("   2. Firewall/antivirus SSL inspection")
        print("   3. Corporate network SSL inspection")
        print("   4. Outdated SSL certificates")
        print("\n   Solutions:")
        print("   - Try: python -m pip install --upgrade certifi")
        print("   - Clear proxy: $env:HTTP_PROXY=''; $env:HTTPS_PROXY=''")
        print("   - Try from different network (mobile hotspot)")
        print("   - Check firewall/antivirus settings")
    elif "403" in error_str or "Forbidden" in error_str:
        print("\n   ⚠️  403 Forbidden - This is NORMAL for simple HTTP requests!")
        print("   OpenRouter blocks direct HTTP requests but allows API requests.")
        print("   If you see this, SSL is working! The API client should work fine.")
    elif "timeout" in error_str.lower():
        print("\n   Connection timeout. Check:")
        print("   - Internet connection")
        print("   - Firewall blocking port 443")
        print("   - Network restrictions")
    elif "401" in error_str or "unauthorized" in error_str.lower():
        print("\n   Authentication error. Check:")
        print("   - API key is correct")
        print("   - API key has credits/quota")
    else:
        print(f"\n   Unexpected error type: {type(e).__name__}")

print()
print("=" * 70)
print("Diagnostic Complete")
print("=" * 70)
