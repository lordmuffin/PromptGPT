#!/usr/bin/env python3
"""
Anytype Space to PDF Exporter - AI Enhanced Version
Exports all objects from an Anytype space to a single aggregated PDF.
Uses Claude AI for intelligent summarization.
"""

import requests
import json
import os
import sys
from typing import List, Dict, Optional
from datetime import datetime
from pathlib import Path
import argparse

try:
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER
except ImportError:
    print("Error: reportlab not installed. Install with: pip install reportlab")
    sys.exit(1)

try:
    from markdown import markdown
    from bs4 import BeautifulSoup
except ImportError:
    print("Warning: markdown/beautifulsoup4 not installed.")
    print("Install with: pip install markdown beautifulsoup4")

try:
    from anthropic import Anthropic
    ANTHROPIC_AVAILABLE = True
except ImportError:
    ANTHROPIC_AVAILABLE = False


# Configuration
ANYTYPE_API_BASE_URL = "http://localhost:31009/v1"
ANYTYPE_VERSION = "2025-05-20"


class AIContentProcessor:
    """Process and summarize content using Claude AI"""
    
    def __init__(self, anthropic_api_key: str):
        if not ANTHROPIC_AVAILABLE:
            raise ImportError("anthropic library not installed. Install with: pip install anthropic")
        
        self.client = Anthropic(api_key=anthropic_api_key)
        self.model = "claude-3-5-sonnet-20241022"
    
    def summarize_text(self, text: str, max_length: int = 300) -> str:
        """Summarize text using Claude AI"""
        if len(text) <= max_length:
            return text
        
        try:
            message = self.client.messages.create(
                model=self.model,
                max_tokens=200,
                temperature=0.3,
                messages=[{
                    "role": "user",
                    "content": f"Summarize this content concisely in 2-3 sentences, preserving the key information:\n\n{text[:4000]}"
                }]
            )
            
            summary = message.content[0].text
            return summary
        
        except Exception as e:
            print(f"Warning: AI summarization failed: {e}")
            # Fallback to simple truncation
            return text[:max_length] + "... [truncated]"
    
    def batch_summarize(self, texts: List[str], max_length: int = 300) -> List[str]:
        """Summarize multiple texts efficiently"""
        summaries = []
        
        for i, text in enumerate(texts, 1):
            print(f"  AI summarizing {i}/{len(texts)}...", end='\r')
            summary = self.summarize_text(text, max_length)
            summaries.append(summary)
        
        print()  # New line after progress
        return summaries


class AnytypeClient:
    """Client for interacting with Anytype Local API"""
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "Anytype-Version": ANYTYPE_VERSION
        }
    
    def get_spaces(self) -> List[Dict]:
        """Retrieve all available spaces"""
        response = requests.get(
            f"{ANYTYPE_API_BASE_URL}/spaces",
            headers=self.headers
        )
        response.raise_for_status()
        return response.json().get("data", [])
    
    def search_objects(self, space_id: str, query: str = "", limit: int = 100, offset: int = 0) -> Dict:
        """Search for objects in a specific space"""
        payload = {
            "query": query,
            "sort": {
                "direction": "desc",
                "property": "last_modified_date"
            }
        }
        
        response = requests.post(
            f"{ANYTYPE_API_BASE_URL}/spaces/{space_id}/search?limit={limit}&offset={offset}",
            headers=self.headers,
            json=payload
        )
        response.raise_for_status()
        return response.json()
    
    def get_all_objects(self, space_id: str) -> List[Dict]:
        """Retrieve all objects from a space (with pagination)"""
        all_objects = []
        offset = 0
        limit = 100

        print(f"Fetching objects from space {space_id}...")

        while True:
            result = self.search_objects(space_id, query="", limit=limit, offset=offset)
            objects = result.get("data", [])

            if not objects:
                break

            all_objects.extend(objects)
            print(f"  Retrieved {len(all_objects)} objects so far...")

            # Check if there are more results
            pagination = result.get("pagination", {})
            total = pagination.get("total", len(all_objects))
            if len(all_objects) >= total:
                break

            offset += limit

        print(f"Total objects retrieved: {len(all_objects)}")
        return all_objects


class EnhancedPDFGenerator:
    """Generate PDF from Anytype objects with AI enhancement"""
    
    def __init__(self, output_path: str, ai_processor: Optional[AIContentProcessor] = None):
        self.output_path = output_path
        self.ai_processor = ai_processor
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()
    
    def _setup_custom_styles(self):
        """Setup custom paragraph styles"""
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#2C3E50'),
            spaceAfter=30,
            alignment=TA_CENTER
        ))
        
        self.styles.add(ParagraphStyle(
            name='ObjectName',
            parent=self.styles['Heading2'],
            fontSize=16,
            textColor=colors.HexColor('#34495E'),
            spaceAfter=12,
            spaceBefore=12
        ))
        
        self.styles.add(ParagraphStyle(
            name='Metadata',
            parent=self.styles['Normal'],
            fontSize=9,
            textColor=colors.HexColor('#7F8C8D'),
            spaceAfter=6
        ))
        
        self.styles.add(ParagraphStyle(
            name='Summary',
            parent=self.styles['Normal'],
            fontSize=10,
            textColor=colors.HexColor('#3498DB'),
            italic=True,
            spaceAfter=6
        ))
    
    def _clean_text(self, text: str) -> str:
        """Clean and prepare text for PDF"""
        if not text:
            return ""
        
        text = text.replace('&', '&amp;')
        text = text.replace('<', '&lt;')
        text = text.replace('>', '&gt;')
        
        return text
    
    def _markdown_to_text(self, markdown_text: str) -> str:
        """Convert markdown to plain text"""
        try:
            html = markdown(markdown_text)
            soup = BeautifulSoup(html, 'html.parser')
            return soup.get_text()
        except:
            return markdown_text
    
    def generate_pdf(self, space_name: str, objects: List[Dict], 
                     summarize: bool = False, summary_length: int = 300):
        """Generate PDF from objects"""
        doc = SimpleDocTemplate(
            self.output_path,
            pagesize=letter,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=72
        )
        
        story = []
        
        # Title page
        story.append(Paragraph(f"Anytype Space Export", self.styles['CustomTitle']))
        story.append(Spacer(1, 0.2 * inch))
        story.append(Paragraph(f"<b>Space:</b> {space_name}", self.styles['Normal']))
        story.append(Paragraph(
            f"<b>Exported:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            self.styles['Normal']
        ))
        story.append(Paragraph(f"<b>Total Objects:</b> {len(objects)}", self.styles['Normal']))
        
        if summarize:
            mode = "AI-Powered" if self.ai_processor else "Simple"
            story.append(Paragraph(f"<b>Mode:</b> {mode} Summarization", self.styles['Normal']))
        
        story.append(PageBreak())
        
        # Table of contents
        story.append(Paragraph("Table of Contents", self.styles['Heading1']))
        story.append(Spacer(1, 0.2 * inch))
        
        for i, obj in enumerate(objects, 1):
            name = obj.get('name', 'Untitled')
            obj_type = obj.get('type', {}).get('name', 'Unknown')
            story.append(Paragraph(
                f"{i}. {self._clean_text(name)} ({obj_type})",
                self.styles['Normal']
            ))
        
        story.append(PageBreak())
        
        # Prepare content for AI summarization if needed
        if summarize and self.ai_processor:
            print("\nPreparing content for AI summarization...")
            contents_to_summarize = []
            indices_to_summarize = []
            
            for i, obj in enumerate(objects):
                body = obj.get('body', '')
                if body:
                    body_text = self._markdown_to_text(body)
                    if len(body_text) > summary_length:
                        contents_to_summarize.append(body_text)
                        indices_to_summarize.append(i)
            
            if contents_to_summarize:
                print(f"Summarizing {len(contents_to_summarize)} objects with AI...")
                summaries = self.ai_processor.batch_summarize(
                    contents_to_summarize,
                    max_length=summary_length
                )
                
                # Map summaries back to objects
                summary_map = dict(zip(indices_to_summarize, summaries))
            else:
                summary_map = {}
        else:
            summary_map = {}
        
        # Add each object
        for i, obj in enumerate(objects, 1):
            # Handle emoji/unicode in console output
            try:
                print(f"Processing object {i}/{len(objects)}: {obj.get('name', 'Untitled')}")
            except UnicodeEncodeError:
                print(f"Processing object {i}/{len(objects)}: {obj.get('name', 'Untitled').encode('ascii', 'replace').decode('ascii')}")
            
            # Object title
            name = obj.get('name', 'Untitled')
            story.append(Paragraph(f"{i}. {self._clean_text(name)}", self.styles['ObjectName']))
            
            # Metadata
            obj_type = obj.get('type', {}).get('name', 'Unknown')
            created = obj.get('created_date', 'Unknown')
            modified = obj.get('last_modified_date', 'Unknown')
            
            metadata_text = f"Type: {obj_type} | Created: {created} | Modified: {modified}"
            story.append(Paragraph(metadata_text, self.styles['Metadata']))
            story.append(Spacer(1, 0.1 * inch))
            
            # Icon
            icon = obj.get('icon', {})
            if icon and icon.get('emoji'):
                story.append(Paragraph(f"Icon: {icon.get('emoji')}", self.styles['Normal']))
            
            # Description
            description = obj.get('description', '')
            if description:
                story.append(Paragraph("<b>Description:</b>", self.styles['Normal']))
                story.append(Paragraph(self._clean_text(description), self.styles['Normal']))
                story.append(Spacer(1, 0.1 * inch))
            
            # Body content
            body = obj.get('body', '')
            if body:
                story.append(Paragraph("<b>Content:</b>", self.styles['Normal']))
                
                body_text = self._markdown_to_text(body)
                
                # Use AI summary if available
                if i - 1 in summary_map:
                    summary_text = summary_map[i - 1]
                    story.append(Paragraph(
                        f"<i>[AI Summary]</i> {self._clean_text(summary_text)}",
                        self.styles['Summary']
                    ))
                elif summarize and len(body_text) > summary_length:
                    # Simple truncation fallback
                    truncated = body_text[:summary_length] + "... [truncated]"
                    story.append(Paragraph(self._clean_text(truncated), self.styles['Normal']))
                else:
                    # Full content
                    for para in body_text.split('\n\n'):
                        if para.strip():
                            story.append(Paragraph(self._clean_text(para), self.styles['Normal']))
                            story.append(Spacer(1, 0.05 * inch))
            
            # Properties
            properties = obj.get('properties', [])
            if properties:
                story.append(Spacer(1, 0.1 * inch))
                story.append(Paragraph("<b>Properties:</b>", self.styles['Normal']))
                
                for prop in properties:
                    key = prop.get('name', prop.get('key', 'Unknown'))
                    value = None
                    
                    if 'text' in prop:
                        value = prop['text']
                    elif 'checkbox' in prop:
                        value = "✓" if prop['checkbox'] else "✗"
                    elif 'number' in prop:
                        value = str(prop['number'])
                    elif 'date' in prop:
                        value = prop['date']
                    
                    if value:
                        prop_text = f"• {key}: {value}"
                        story.append(Paragraph(self._clean_text(prop_text), self.styles['Normal']))
            
            if i < len(objects):
                story.append(PageBreak())
        
        # Build PDF
        print(f"\nBuilding PDF: {self.output_path}")
        doc.build(story)
        print(f"PDF generated successfully!")


def main():
    parser = argparse.ArgumentParser(
        description='Export Anytype space to aggregated PDF with AI summarization',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic export
  python anytype_to_pdf_ai.py --api-key YOUR_ANYTYPE_KEY
  
  # Export with AI summarization
  python anytype_to_pdf_ai.py --api-key YOUR_ANYTYPE_KEY \\
    --anthropic-key YOUR_ANTHROPIC_KEY --summarize
  
  # Custom summary length
  python anytype_to_pdf_ai.py --api-key YOUR_ANYTYPE_KEY \\
    --anthropic-key YOUR_ANTHROPIC_KEY --summarize --summary-length 500

Note: Make sure Anytype desktop app is running!
        """
    )
    
    parser.add_argument(
        '--api-key',
        required=True,
        help='Anytype API key'
    )
    parser.add_argument(
        '--anthropic-key',
        help='Anthropic API key for AI summarization (optional)'
    )
    parser.add_argument(
        '--space-id',
        help='Specific space ID to export'
    )
    parser.add_argument(
        '--output',
        default='anytype_export_ai.pdf',
        help='Output PDF file path (default: anytype_export_ai.pdf)'
    )
    parser.add_argument(
        '--summarize',
        action='store_true',
        help='Enable content summarization'
    )
    parser.add_argument(
        '--summary-length',
        type=int,
        default=300,
        help='Target length for summaries in characters (default: 300)'
    )
    
    args = parser.parse_args()
    
    # Initialize AI processor if key provided
    ai_processor = None
    if args.anthropic_key:
        if not ANTHROPIC_AVAILABLE:
            print("Warning: anthropic library not installed. Install with: pip install anthropic")
            print("Falling back to simple summarization.")
        else:
            print("Initializing AI summarization with Claude...")
            ai_processor = AIContentProcessor(args.anthropic_key)
    elif args.summarize:
        print("Note: Using simple summarization (no AI). Provide --anthropic-key for AI-powered summaries.")
    
    # Initialize Anytype client
    print("Connecting to Anytype API...")
    client = AnytypeClient(args.api_key)
    
    # Get spaces
    try:
        spaces = client.get_spaces()
        if not spaces:
            print("No spaces found!")
            return
    except Exception as e:
        print(f"Error connecting to Anytype API: {e}")
        print("Make sure Anytype desktop app is running and your API key is correct.")
        return
    
    # Select space
    if args.space_id:
        space = next((s for s in spaces if s['id'] == args.space_id), None)
        if not space:
            print(f"Space with ID {args.space_id} not found!")
            return
    else:
        print("\nAvailable spaces:")
        for i, space in enumerate(spaces, 1):
            print(f"  {i}. {space.get('name', 'Untitled')} (ID: {space['id']})")
        
        choice = input("\nSelect space number: ")
        try:
            space = spaces[int(choice) - 1]
        except (ValueError, IndexError):
            print("Invalid selection!")
            return
    
    space_id = space['id']
    space_name = space.get('name', 'Untitled')
    print(f"\nExporting space: {space_name}")
    
    # Get all objects
    objects = client.get_all_objects(space_id)
    
    if not objects:
        print("No objects found in this space!")
        return
    
    # Generate PDF
    mode = "AI-powered" if (args.summarize and ai_processor) else "Simple" if args.summarize else "Full"
    print(f"\nGenerating PDF ({mode} mode)...")
    
    pdf_gen = EnhancedPDFGenerator(args.output, ai_processor)
    pdf_gen.generate_pdf(
        space_name,
        objects,
        summarize=args.summarize,
        summary_length=args.summary_length
    )
    
    # Show results
    file_size = os.path.getsize(args.output) / (1024 * 1024)
    print(f"\nExport complete!")
    print(f"  File: {args.output}")
    print(f"  Size: {file_size:.2f} MB")
    print(f"  Objects: {len(objects)}")
    print(f"  Mode: {mode}")


if __name__ == "__main__":
    main()
