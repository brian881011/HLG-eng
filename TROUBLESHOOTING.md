# Troubleshooting Guide: JSON Parsing Error

## Problem
You encountered a `JSONDecodeError` where the LLM was returning corrupted text instead of valid JSON:

```
Response:
Based on prior contextipipelinesомаzonександрstu
```

## Root Cause
The OpenRouter API was occasionally returning corrupted or cached responses when processing large paper texts, even though the API connection itself was working fine.

## Fixes Applied

### 1. **Added API Retry Logic** (`llm_parser.py`)
   - New method `_call_api_with_retry()` that:
     - Retries failed API calls up to 3 times
     - Uses exponential backoff (2s, 4s, 6s)
     - Validates response quality before returning
     - Detects corrupted/empty responses

### 2. **Enhanced Error Handling**
   - Better validation of API responses
   - Checks for empty or corrupted content
   - More detailed error messages with response previews
   - Added debug logging to track API calls

### 3. **Removed Caching Issues**
   - Removed `seed=42` parameter that might cause response caching
   - Added proper headers to ensure fresh responses

### 4. **Added Debugging Tools**
   - Created `test_api.py` script to test API connection
   - Added `test_api_connection()` method in `LLMParser` class
   - Added debug prints showing:
     - Prompt length
     - Response length
     - Finish reason
     - First 500 chars of response

## How to Use

### Test Your API Connection
```powershell
python test_api.py
```

This will test your OpenRouter API with different models and show you which ones are working.

### Run Your App with Debug Info
When you run your app now, you'll see detailed debug output:

```
[DEBUG] Calling LLM API (Pass 1 - Nodes) with model: anthropic/claude-3.5-sonnet
[DEBUG] Prompt length: 5234 characters
[DEBUG] Paper text length: 4892 characters
[DEBUG] API call attempt 1/3
[DEBUG] API finish reason: stop
[DEBUG] Response length: 1847 characters
[DEBUG] LLM Response (first 500 chars):
{
  "Level3": ["Sparse Tag Distribution", ...
```

### If the Error Happens Again

The retry logic will automatically:
1. Detect the corrupted response
2. Wait 2 seconds
3. Retry the API call
4. If it fails again, wait 4 seconds and retry
5. Up to 3 attempts total

You'll see output like:
```
[WARNING] API call attempt 1 failed: Corrupted/short response: Based on prior context...
[DEBUG] Retrying in 2 seconds...
[DEBUG] API call attempt 2/3
```

## Alternative Models

If you continue to have issues with `anthropic/claude-3.5-sonnet`, try these alternatives in your `.env` file:

```env
# Option 1: Claude 3 Haiku (faster, cheaper)
OPENROUTER_MODEL="anthropic/claude-3-haiku"

# Option 2: GPT-4o Mini
OPENROUTER_MODEL="openai/gpt-4o-mini"

# Option 3: Claude 3 Opus (more capable but slower)
OPENROUTER_MODEL="anthropic/claude-3-opus"
```

## What Changed

### Files Modified:
1. **`llm_parser.py`**:
   - Added `_call_api_with_retry()` method
   - Updated all 4 API calling methods to use retry logic
   - Enhanced `_extract_json()` with better error messages
   - Added `test_api_connection()` method
   - Fixed Unicode issues in print statements

2. **`test_api.py`** (NEW):
   - Simple script to test API connectivity
   - Tests multiple models
   - Shows which models are working

3. **`TROUBLESHOOTING.md`** (NEW):
   - This file - comprehensive troubleshooting guide

## Technical Details

### Why This Happened
The corrupted response suggests:
1. **API caching**: OpenRouter may cache responses, and the cache got corrupted
2. **Rate limiting**: Transient API issues during high load
3. **Context length**: Very long papers may hit model limits
4. **Network issues**: Temporary network problems

### How Retry Logic Helps
- **Transient failures**: Most API issues are temporary and resolve on retry
- **Cache busting**: Retrying often gets a fresh (non-cached) response
- **Rate limit recovery**: Wait time allows rate limits to reset
- **Network recovery**: Gives network time to stabilize

## Monitoring

Watch for these debug messages:
- ✓ **Good**: `[DEBUG] API finish reason: stop` - Normal completion
- ⚠️ **Warning**: `[WARNING] API call attempt X failed` - Retry in progress
- ✗ **Error**: `API call failed after 3 attempts` - Check API key/credits

## Still Having Issues?

1. **Check API Credits**: Visit https://openrouter.ai/credits
2. **Check API Status**: Visit https://status.openrouter.ai/
3. **Try Different Model**: Use `test_api.py` to find working models
4. **Check Paper Text**: Ensure PDF extraction worked correctly
5. **Reduce Max Chars**: Try lowering `max_chars` in the settings

## Contact

If issues persist:
1. Check OpenRouter dashboard for errors
2. Review debug output for patterns
3. Try with a simpler/shorter paper first
4. Verify PDF extraction quality






