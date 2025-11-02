# Quick Start Guide

## Setup (5 minutes)

### 1. Get Your Anytype API Key

1. Open Anytype desktop app
2. Go to **Settings** → **Advanced Features**
3. Enable **"Local API"**
4. Click **"Generate API Key"**
5. Complete the 4-digit challenge
6. **Copy and save your API key** securely

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Run the Script

**Basic usage (interactive, no summarization):**
```bash
python anytype_to_pdf.py --api-key YOUR_API_KEY
```

**With simple summarization (truncates content):**
```bash
python anytype_to_pdf.py --api-key YOUR_API_KEY --summarize
```

**With AI summarization (requires Anthropic API key):**
```bash
python anytype_to_pdf_ai.py \
  --api-key YOUR_ANYTYPE_KEY \
  --anthropic-key YOUR_ANTHROPIC_KEY \
  --summarize
```

## Which Script to Use?

### `anytype_to_pdf.py` - Basic Version
- ✅ No additional API keys needed
- ✅ Simple and fast
- ✅ Good for complete exports
- ❌ Summarization is just truncation

### `anytype_to_pdf_ai.py` - AI Enhanced Version
- ✅ Intelligent summarization with Claude AI
- ✅ Preserves key information
- ✅ Better for large spaces
- ❌ Requires Anthropic API key
- ❌ Takes longer (API calls)

## Common Use Cases

### Export Everything
```bash
python anytype_to_pdf.py --api-key YOUR_KEY
```

### Export Large Space (Reduce Size)
```bash
python anytype_to_pdf_ai.py \
  --api-key YOUR_ANYTYPE_KEY \
  --anthropic-key YOUR_ANTHROPIC_KEY \
  --summarize \
  --summary-length 500
```

### Export to Custom Location
```bash
python anytype_to_pdf.py \
  --api-key YOUR_KEY \
  --output /path/to/my_export.pdf
```

## Troubleshooting

**"Error connecting to Anytype API"**
- ✅ Make sure Anytype app is **running**
- ✅ Check your API key is correct
- ✅ Verify you're on Anytype 0.46.0+

**"No spaces found"**
- ✅ Create a space in Anytype first
- ✅ Refresh your API key

**Large file size**
- ✅ Use `--summarize` flag
- ✅ Try the AI version for better compression
- ✅ Export spaces separately

## Get Anthropic API Key (for AI version)

1. Go to https://console.anthropic.com/
2. Sign up or log in
3. Navigate to API Keys
4. Create a new key
5. Copy and save it securely

**Note:** Anthropic offers free credits for new users!

## Next Steps

- Read the full README.md for detailed documentation
- Customize the PDF styling in the code
- Add filters for specific object types
- Share your improvements!

---

**Need help?** Check the README.md or visit:
- Anytype Docs: https://doc.anytype.io/
- Anytype API: https://developers.anytype.io/
- Anytype Community: https://community.anytype.io/
