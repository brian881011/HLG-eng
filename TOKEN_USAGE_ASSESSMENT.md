# Token Usage Assessment by Mode

## Summary Table

**Pricing**: Claude 3.5 Sonnet (Input: $3/1M tokens, Output: $15/1M tokens, ~$0.007 per 1K tokens average)

| Mode | Token Tracking | Token Display | Estimated Tokens (Typical) | Estimated Cost (USD) |
|------|---------------|---------------|----------------------------|----------------------|
| **Single Paper** | ✅ Yes | ✅ Yes | 5,000-17,000 (2-3 pass) | $0.04 - $0.12 |
| **Multi-Paper** | ✅ Yes | ✅ Yes | 18,000-75,000 (3-5 papers) | $0.13 - $0.53 |
| **Cross-Researcher** | ✅ Yes | ❌ No | 3,000-48,000 (2-4 researchers) | $0.02 - $0.34 |
| **Embedding** | ❌ No* | ❌ No | 0 (local model) | $0.00 |
| **HLG Search** | ❌ No | ❌ No | ~500-1,500 per search | $0.004 - $0.01 |
| **Collaboration Proposals** | ❌ No | ❌ No | ~5,000-20,000 per generation | $0.04 - $0.14 |

\* Embedding uses local model (no tokens), but similarity search uses tokens (not tracked)

## Popular Model Pricing (OpenRouter)

| Model | Input (per 1M tokens) | Output (per 1M tokens) | Avg Cost per 1K tokens* |
|-------|---------------------|------------------------|------------------------|
| **Claude 3.5 Sonnet** | $3.00 | $15.00 | $0.007 |
| **Claude 3 Opus** | $15.00 | $75.00 | $0.033 |
| **Claude 3 Haiku** | $0.25 | $1.25 | $0.0006 |
| **GPT-4o** | $2.50 | $10.00 | $0.005 |
| **GPT-4 Turbo** | $10.00 | $30.00 | $0.016 |
| **GPT-4** | $30.00 | $60.00 | $0.039 |
| **GPT-3.5 Turbo** | $0.50 | $1.50 | $0.0009 |
| **Gemini 2.0 Flash** | $0.075 | $0.30 | $0.0002 |
| **Gemini Pro 1.5** | $1.25 | $5.00 | $0.0026 |
| **Llama 3.1 70B** | $0.59 | $0.79 | $0.0006 |
| **Llama 3.1 8B** | $0.05 | $0.05 | $0.00005 |

\* Average cost assumes 70% input / 30% output token ratio

## Cost Comparison by Mode and Model

Estimated costs for typical usage (mid-range token counts):

| Mode | Claude 3.5 Sonnet | Claude 3 Opus | Claude 3 Haiku | GPT-4o | GPT-4 Turbo | GPT-4 | GPT-3.5 Turbo | Gemini 2.0 Flash | Gemini Pro 1.5 | Llama 3.1 70B | Llama 3.1 8B |
|------|------------------|---------------|----------------|--------|------------|-------|---------------|------------------|----------------|---------------|--------------|
| **Single Paper** (11K tokens) | $0.08 | $0.36 | $0.007 | $0.06 | $0.18 | $0.43 | $0.01 | $0.002 | $0.03 | $0.007 | $0.0006 |
| **Multi-Paper** (47K tokens) | $0.33 | $1.53 | $0.03 | $0.24 | $0.75 | $1.83 | $0.04 | $0.009 | $0.12 | $0.03 | $0.002 |
| **Cross-Researcher** (26K tokens) | $0.18 | $0.86 | $0.02 | $0.13 | $0.42 | $1.01 | $0.02 | $0.005 | $0.07 | $0.02 | $0.001 |
| **Embedding** (0 tokens) | $0.00 | $0.00 | $0.00 | $0.00 | $0.00 | $0.00 | $0.00 | $0.00 | $0.00 | $0.00 | $0.00 |
| **HLG Search** (1K tokens) | $0.007 | $0.03 | $0.0006 | $0.005 | $0.02 | $0.04 | $0.0009 | $0.0002 | $0.003 | $0.0006 | $0.00005 |
| **Collaboration Proposals** (13K tokens) | $0.09 | $0.43 | $0.008 | $0.07 | $0.21 | $0.51 | $0.01 | $0.003 | $0.03 | $0.008 | $0.0007 |
