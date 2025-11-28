"""
PDF Generator for Resume
Converts resume text to a well-formatted PDF
"""

from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from io import BytesIO
import re

def text_to_pdf(resume_text, output_path=None):
    """
    Convert resume text to a formatted PDF
    
    Args:
        resume_text: The resume text content
        output_path: Optional file path to save PDF. If None, returns BytesIO object
        
    Returns:
        BytesIO object with PDF content if output_path is None, else saves to file
    """
    # Create a BytesIO buffer if no output path
    if output_path is None:
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter,
                                rightMargin=72, leftMargin=72,
                                topMargin=72, bottomMargin=18)
    else:
        doc = SimpleDocTemplate(output_path, pagesize=letter,
                                rightMargin=72, leftMargin=72,
                                topMargin=72, bottomMargin=18)
    
    # Container for the 'Flowable' objects
    story = []
    
    # Define styles
    styles = getSampleStyleSheet()
    
    # Custom styles for resume
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=16,
        textColor='#1a1a1a',
        spaceAfter=12,
        alignment=TA_LEFT,
        fontName='Helvetica-Bold'
    )
    
    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=12,
        textColor='#2c3e50',
        spaceAfter=6,
        spaceBefore=12,
        alignment=TA_LEFT,
        fontName='Helvetica-Bold'
    )
    
    normal_style = ParagraphStyle(
        'CustomNormal',
        parent=styles['Normal'],
        fontSize=10,
        textColor='#333333',
        spaceAfter=6,
        alignment=TA_LEFT,
        leading=14
    )
    
    bullet_style = ParagraphStyle(
        'CustomBullet',
        parent=styles['Normal'],
        fontSize=10,
        textColor='#333333',
        spaceAfter=4,
        leftIndent=20,
        alignment=TA_LEFT,
        leading=14
    )
    
    # Parse and format the resume text
    lines = resume_text.split('\n')
    current_section = None
    
    for line in lines:
        line = line.strip()
        
        if not line:
            story.append(Spacer(1, 6))
            continue
        
        # Detect section headers (all caps, or lines ending with colon, or common resume sections)
        is_header = (
            line.isupper() and len(line) < 50 and not line.endswith('.') and not line.endswith(',') or
            line.endswith(':') and len(line) < 50 or
            any(keyword in line.lower() for keyword in [
                'experience', 'education', 'skills', 'summary', 'objective',
                'projects', 'certifications', 'achievements', 'awards',
                'publications', 'references', 'contact', 'work history'
            ]) and len(line) < 50
        )
        
        if is_header:
            # Format as section header
            story.append(Spacer(1, 12))
            story.append(Paragraph(line.upper(), heading_style))
            story.append(Spacer(1, 6))
        elif line.startswith('•') or line.startswith('-') or line.startswith('*'):
            # Bullet point
            bullet_text = line.lstrip('•-* ').strip()
            if bullet_text:
                story.append(Paragraph(f"• {bullet_text}", bullet_style))
        elif re.match(r'^\d+[\.\)]\s', line):
            # Numbered list
            story.append(Paragraph(line, bullet_style))
        else:
            # Regular paragraph
            # Escape special characters for ReportLab
            escaped_line = line.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            story.append(Paragraph(escaped_line, normal_style))
    
    # Build PDF
    doc.build(story)
    
    # Return buffer if no output path
    if output_path is None:
        buffer.seek(0)
        return buffer
    
    return None

def generate_pdf_bytes(resume_text):
    """
    Generate PDF as bytes for API response
    
    Args:
        resume_text: The resume text content
        
    Returns:
        bytes: PDF file content
    """
    buffer = text_to_pdf(resume_text, output_path=None)
    return buffer.getvalue()

