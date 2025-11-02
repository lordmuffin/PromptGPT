#!/usr/bin/env python3
"""
Anytype Space to PDF Exporter
Exports all objects from an Anytype space to a single aggregated PDF.
Supports optional AI summarization to reduce file size.
"""

import requests
import os
import sys
from typing import List, Dict, Optional
from datetime import datetime
from pathlib import Path
import argparse

try:
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_LEFT
except ImportError:
    print("Error: reportlab not installed. Install with: pip install reportlab")
    sys.exit(1)

try:
    from markdown import markdown
    from bs4 import BeautifulSoup
except ImportError:
    print("Warning: markdown/beautifulsoup4 not installed. Markdown rendering will be limited.")
    print("Install with: pip install markdown beautifulsoup4")


# Configuration
ANYTYPE_API_BASE_URL = "http://localhost:31009/v1"
ANYTYPE_VERSION = "2025-05-20"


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
    
    def get_object(self, space_id: str, object_id: str) -> Dict:
        """Get detailed information about a specific object"""
        response = requests.get(
            f"{ANYTYPE_API_BASE_URL}/spaces/{space_id}/objects/{object_id}",
            headers=self.headers
        )
        response.raise_for_status()
        return response.json().get("object", {})


class PDFGenerator:
    """Generate PDF from Anytype objects"""
    
    def __init__(self, output_path: str):
        self.output_path = output_path
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()
    
    def _setup_custom_styles(self):
        """Setup custom paragraph styles"""
        # Title style
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#2C3E50'),
            spaceAfter=30,
            alignment=TA_CENTER
        ))
        
        # Object name style
        self.styles.add(ParagraphStyle(
            name='ObjectName',
            parent=self.styles['Heading2'],
            fontSize=16,
            textColor=colors.HexColor('#34495E'),
            spaceAfter=12,
            spaceBefore=12
        ))
        
        # Metadata style
        self.styles.add(ParagraphStyle(
            name='Metadata',
            parent=self.styles['Normal'],
            fontSize=9,
            textColor=colors.HexColor('#7F8C8D'),
            spaceAfter=6
        ))
    
    def _clean_text(self, text: str) -> str:
        """Clean and prepare text for PDF"""
        if not text:
            return ""
        
        # Remove or escape problematic characters
        text = text.replace('&', '&amp;')
        text = text.replace('<', '&lt;')
        text = text.replace('>', '&gt;')
        
        return text
    
    def _markdown_to_text(self, markdown_text: str) -> str:
        """Convert markdown to plain text (if markdown is available)"""
        try:
            html = markdown(markdown_text)
            soup = BeautifulSoup(html, 'html.parser')
            return soup.get_text()
        except:
            return markdown_text
    
    def generate_pdf(self, space_name: str, objects: List[Dict], summarize: bool = False):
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
                
                if summarize:
                    # Simple summarization: take first 500 chars
                    # In production, you'd use an AI API here
                    body_text = self._markdown_to_text(body)
                    if len(body_text) > 500:
                        body_text = body_text[:500] + "... [truncated]"
                    story.append(Paragraph(self._clean_text(body_text), self.styles['Normal']))
                else:
                    # Convert markdown to text and add
                    body_text = self._markdown_to_text(body)
                    # Split into paragraphs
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
                    
                    # Get value based on type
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
            
            # Add page break after each object (except the last one)
            if i < len(objects):
                story.append(PageBreak())
        
        # Build PDF
        print(f"Building PDF: {self.output_path}")
        doc.build(story)
        print(f"PDF generated successfully!")


def main():
    parser = argparse.ArgumentParser(
        description='Export Anytype space to aggregated PDF',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Export all objects to PDF
  python anytype_to_pdf.py --api-key YOUR_API_KEY
  
  # Export with summarization
  python anytype_to_pdf.py --api-key YOUR_API_KEY --summarize
  
  # Export specific space
  python anytype_to_pdf.py --api-key YOUR_API_KEY --space-id SPACE_ID
  
  # Custom output file
  python anytype_to_pdf.py --api-key YOUR_API_KEY --output my_export.pdf

Note: Make sure Anytype desktop app is running for the API to work!
        """
    )
    
    parser.add_argument(
        '--api-key',
        required=True,
        help='Anytype API key (get this from Anytype desktop app settings)'
    )
    parser.add_argument(
        '--space-id',
        help='Specific space ID to export (if not provided, will prompt to choose)'
    )
    parser.add_argument(
        '--output',
        default='anytype_export.pdf',
        help='Output PDF file path (default: anytype_export.pdf)'
    )
    parser.add_argument(
        '--summarize',
        action='store_true',
        help='Summarize content to reduce PDF size (truncates to first 500 chars)'
    )
    
    args = parser.parse_args()
    
    # Initialize client
    print("Connecting to Anytype API...")
    client = AnytypeClient(args.api_key)
    
    # Get spaces
    try:
        spaces = client.get_spaces()
        if not spaces:
            print(spaces)
            print("No spaces found!")
            return
    except Exception as e:
        print(f"Error connecting to Anytype API: {e}")
        print("Make sure:")
        print("  1. Anytype desktop app is running")
        print("  2. Your API key is correct")
        print("  3. You're using the latest version of Anytype")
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
    print(f"\nGenerating PDF{' with summarization' if args.summarize else ''}...")
    pdf_gen = PDFGenerator(args.output)
    pdf_gen.generate_pdf(space_name, objects, summarize=args.summarize)
    
    # Show results
    file_size = os.path.getsize(args.output) / (1024 * 1024)  # MB
    print(f"\nExport complete!")
    print(f"  File: {args.output}")
    print(f"  Size: {file_size:.2f} MB")
    print(f"  Objects: {len(objects)}")


if __name__ == "__main__":
    main()
