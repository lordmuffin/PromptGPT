# Anytype to PDF Exporter

A Python script that exports all objects from your Anytype space to a single aggregated PDF document. Features optional summarization to reduce file size.

## Features

- 📄 Export entire Anytype spaces to PDF
- 🔍 Automatically fetches all objects via pagination
- 📝 Preserves object metadata (type, created/modified dates, properties)
- 📋 Generates table of contents
- 🎨 Clean, professional formatting
- ✂️ Optional content summarization to reduce file size
- 🔄 Converts Markdown content to readable text

## Prerequisites

1. **Anytype Desktop App** (version 0.46.0+)
   - Must be running for the API to work
   - Download from: https://anytype.io/

2. **Python 3.7+**

3. **Anytype API Key**
   - Generate from Anytype desktop app settings
   - See instructions below

## Installation

1. Clone or download these files to a directory

2. Install dependencies:
```bash
pip install -r requirements.txt
```

Or install manually:
```bash
pip install requests reportlab markdown beautifulsoup4
```

## Getting Your API Key

1. Open Anytype desktop app
2. Go to Settings → Advanced Features
3. Enable "Local API" if not already enabled
4. Click "Generate API Key"
5. Complete the 4-digit challenge
6. Copy your API key (save it securely!)

## Usage

### Basic Export

Export all objects from a space (will prompt to choose which space):

```bash
python anytype_to_pdf.py --api-key YOUR_API_KEY
```

### Export with Summarization

Reduce file size by summarizing content (keeps first 500 characters of each object):

```bash
python anytype_to_pdf.py --api-key YOUR_API_KEY --summarize
```

### Export Specific Space

If you know your space ID:

```bash
python anytype_to_pdf.py --api-key YOUR_API_KEY --space-id YOUR_SPACE_ID
```

### Custom Output File

```bash
python anytype_to_pdf.py --api-key YOUR_API_KEY --output my_export.pdf
```

### Combined Options

```bash
python anytype_to_pdf.py \
  --api-key YOUR_API_KEY \
  --space-id abc123 \
  --output company_knowledge_base.pdf \
  --summarize
```

## Command Line Options

| Option | Description | Required |
|--------|-------------|----------|
| `--api-key` | Your Anytype API key | Yes |
| `--space-id` | Specific space ID to export | No (will prompt) |
| `--output` | Output PDF filename | No (default: anytype_export.pdf) |
| `--summarize` | Enable content summarization | No |

## Output Format

The generated PDF includes:

1. **Title Page**
   - Space name
   - Export timestamp
   - Total object count

2. **Table of Contents**
   - Numbered list of all objects with their types

3. **Object Details** (for each object)
   - Object name and number
   - Type, creation date, modification date
   - Icon (if present)
   - Description
   - Full content (Markdown converted to text)
   - Properties and their values

## Troubleshooting

### "Error connecting to Anytype API"

**Solution:**
- Ensure Anytype desktop app is running
- Verify your API key is correct
- Check you're using Anytype version 0.46.0 or newer
- Make sure the API is enabled in Settings → Advanced Features

### "No spaces found!"

**Solution:**
- Create at least one space in Anytype
- Ensure your API key has access to spaces

### "ModuleNotFoundError"

**Solution:**
```bash
pip install -r requirements.txt
```

### Large PDF File Size

**Solutions:**
- Use the `--summarize` flag to truncate content
- Export specific object types instead of everything
- Consider exporting spaces separately

## Advanced Customization

### Adding AI Summarization

To use real AI summarization instead of simple truncation, modify the `generate_pdf` method:

```python
# Install anthropic or openai library
# pip install anthropic

from anthropic import Anthropic

def summarize_with_ai(text: str) -> str:
    client = Anthropic(api_key="your-key")
    message = client.messages.create(
        model="claude-3-5-sonnet-20241022",
        max_tokens=200,
        messages=[{
            "role": "user",
            "content": f"Summarize this in 2-3 sentences:\n\n{text}"
        }]
    )
    return message.content[0].text
```

### Filtering Objects

To export only specific object types, modify the `search_objects` method:

```python
payload = {
    "query": query,
    "types": ["page", "note"],  # Add desired types
    "sort": {
        "direction": "desc",
        "property": "last_modified_date"
    }
}
```

### Custom PDF Styling

Modify the `_setup_custom_styles` method in `PDFGenerator` class to customize:
- Colors
- Font sizes
- Spacing
- Layout

## API Reference

The script uses Anytype's Local API endpoints:

- `GET /v1/spaces` - List all spaces
- `POST /v1/spaces/{space_id}/search` - Search objects in a space
- `GET /v1/spaces/{space_id}/objects/{object_id}` - Get object details

Full API documentation: https://developers.anytype.io/

## Limitations

- Current summarization is simple truncation (not AI-powered by default)
- Images and file attachments are not embedded in PDF
- Complex formatting may be simplified during conversion
- Relations between objects are not visualized

## Contributing

Feel free to enhance this script! Some ideas:
- Add proper AI summarization using Claude/GPT APIs
- Support for exporting images
- Progress bars for large exports
- Export to other formats (HTML, Markdown, DOCX)
- Visual relationship graphs
- Filter by object type, date range, or tags

## Security Notes

- **API Key**: Keep your API key secure and never commit it to version control
- **Local Only**: The API runs on localhost and doesn't send data to external servers
- **Encryption**: All data stays on your machine

## License

This script is provided as-is for personal use. Anytype and its API are owned by Any Association.

## Support

- Anytype Documentation: https://doc.anytype.io/
- Anytype API Docs: https://developers.anytype.io/
- Anytype Community: https://community.anytype.io/

---

**Note:** This is an unofficial tool created to help Anytype users export their data. It's not affiliated with or endorsed by Any Association.
