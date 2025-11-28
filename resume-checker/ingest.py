import os
from pypdf import PdfReader
import docx

def read_pdf(file_path):
    """Extract text from PDF file with error handling"""
    try:
        reader = PdfReader(file_path)
        text = ""
        if len(reader.pages) == 0:
            raise ValueError("PDF file has no pages")
        
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
        
        if not text.strip():
            raise ValueError("No text could be extracted from PDF. The file might be image-based or corrupted.")
        
        return text
    except Exception as e:
        raise ValueError(f"Error reading PDF file: {str(e)}")

def read_docx(file_path):
    """Extract text from DOCX file with error handling - includes tables, headers, footers"""
    try:
        doc = docx.Document(file_path)
        text_parts = []
        
        # Extract from paragraphs
        for paragraph in doc.paragraphs:
            para_text = paragraph.text.strip()
            if para_text:
                text_parts.append(para_text)
        
        # Extract from tables
        for table in doc.tables:
            for row in table.rows:
                row_text = []
                for cell in row.cells:
                    cell_text = cell.text.strip()
                    if cell_text:
                        row_text.append(cell_text)
                if row_text:
                    text_parts.append(" | ".join(row_text))
        
        # Extract from headers and footers
        for section in doc.sections:
            # Header
            if section.header:
                for paragraph in section.header.paragraphs:
                    header_text = paragraph.text.strip()
                    if header_text:
                        text_parts.append(header_text)
            
            # Footer
            if section.footer:
                for paragraph in section.footer.paragraphs:
                    footer_text = paragraph.text.strip()
                    if footer_text:
                        text_parts.append(footer_text)
        
        # Also try to get text from document body (alternative method)
        if not text_parts:
            # Try getting all text from document
            full_text = []
            for paragraph in doc.paragraphs:
                full_text.append(paragraph.text)
            combined = "\n".join(full_text).strip()
            if combined:
                text_parts.append(combined)
        
        if not text_parts:
            raise ValueError("DOCX file appears to be empty or contains no readable text. The file might be corrupted, password-protected, or contain only images.")
        
        text = "\n".join(text_parts)
        
        if not text.strip():
            raise ValueError("No text could be extracted from DOCX file. The file might contain only images or be in an unsupported format.")
        
        return text
    except docx.exceptions.InvalidZipFile:
        raise ValueError("Invalid DOCX file. The file might be corrupted or not a valid DOCX format. Try saving it again or converting to PDF.")
    except Exception as e:
        error_msg = str(e)
        if "password" in error_msg.lower() or "encrypted" in error_msg.lower():
            raise ValueError("DOCX file is password-protected. Please remove the password and try again.")
        raise ValueError(f"Error reading DOCX file: {error_msg}")

def read_txt(file_path):
    """Extract text from TXT file with error handling"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            text = f.read()
        
        if not text.strip():
            raise ValueError("TXT file is empty")
        
        return text
    except UnicodeDecodeError:
        # Try with different encoding
        try:
            with open(file_path, 'r', encoding='latin-1') as f:
                text = f.read()
            if not text.strip():
                raise ValueError("TXT file is empty")
            return text
        except Exception as e:
            raise ValueError(f"Error reading TXT file with different encoding: {str(e)}")
    except Exception as e:
        raise ValueError(f"Error reading TXT file: {str(e)}")

def load_resume(file_path):
    """Load resume from file with comprehensive error handling"""
    if not os.path.exists(file_path):
        raise ValueError(f"File not found: {file_path}")
    
    file_size = os.path.getsize(file_path)
    if file_size == 0:
        raise ValueError("File is empty (0 bytes)")
    
    ext = os.path.splitext(file_path)[1].lower()
    
    # Check for .doc files (older Word format - not directly supported)
    if ext == ".doc":
        raise ValueError("Old .doc format is not supported. Please convert to .docx, .pdf, or .txt format. You can open the file in Word and 'Save As' .docx format.")
    
    try:
        if ext == ".pdf":
            return read_pdf(file_path)
        elif ext == ".docx":
            return read_docx(file_path)
        elif ext == ".txt":
            return read_txt(file_path)
        else:
            raise ValueError(f"Unsupported file type: {ext}. Supported types: .pdf, .docx, .txt")
    except ValueError:
        # Re-raise ValueError as-is (these are our custom errors)
        raise
    except Exception as e:
        raise ValueError(f"Unexpected error processing file: {str(e)}")
