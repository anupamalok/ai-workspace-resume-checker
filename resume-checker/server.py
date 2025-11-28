"""
FastAPI server for Resume Matcher Chrome Extension

Start with: python server.py
"""

from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from matchResumes import match_resumes_to_job, match_single_resume, improve_resume
from ingest import load_resume
from pdf_generator import generate_pdf_bytes
from fastapi.responses import Response
import uvicorn
import tempfile
import os

app = FastAPI(title="Resume Matcher API")

# Enable CORS for Chrome extension
app.add_middleware(
    CORSMiddleware,
    allow_origins=["chrome-extension://*", "http://localhost:*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class JobDescriptionRequest(BaseModel):
    job_description: str

class ResumeMatchRequest(BaseModel):
    job_description: str
    resume_text: str

class ImproveResumeRequest(BaseModel):
    job_description: str
    resume_text: str
    suggestions: list

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "ok", "message": "Resume Matcher API is running"}

@app.post("/api/match")
async def match_resumes(request: JobDescriptionRequest):
    """
    Match resumes to a job description
    
    Args:
        request: JobDescriptionRequest with job_description field
        
    Returns:
        Dictionary with ranked resume matches
    """
    try:
        if not request.job_description or len(request.job_description.strip()) < 50:
            raise HTTPException(
                status_code=400,
                detail="Job description must be at least 50 characters"
            )
        
        results = match_resumes_to_job(request.job_description.strip())
        return results
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error matching resumes: {str(e)}"
        )

@app.post("/api/match-upload")
async def match_uploaded_resume(
    job_description: str = Form(...),
    file: UploadFile = File(...)
):
    """
    Match an uploaded resume file against a job description
    
    Args:
        job_description: The job description text (from form)
        file: Uploaded resume file (PDF, DOCX, or TXT)
        
    Returns:
        Dictionary with match score, normalized score, and explanation
    """
    try:
        if not job_description or len(job_description.strip()) < 50:
            raise HTTPException(
                status_code=400,
                detail="Job description must be at least 50 characters"
            )
        
        # Validate file type
        file_ext = os.path.splitext(file.filename)[1].lower()
        if file_ext not in ['.pdf', '.docx', '.txt']:
            raise HTTPException(
                status_code=400,
                detail="Unsupported file type. Please upload PDF, DOCX, or TXT file."
            )
        
        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix=file_ext) as tmp_file:
            content = await file.read()
            tmp_file.write(content)
            tmp_path = tmp_file.name
        
        try:
            # Extract text from resume
            try:
                resume_text = load_resume(tmp_path)
            except ValueError as e:
                # Provide detailed error message from load_resume
                raise HTTPException(
                    status_code=400,
                    detail=f"Error extracting text from resume: {str(e)}"
                )
            except Exception as e:
                raise HTTPException(
                    status_code=400,
                    detail=f"Unexpected error reading resume file: {str(e)}"
                )
            
            # Validate extracted text
            if not resume_text:
                raise HTTPException(
                    status_code=400,
                    detail="No text was extracted from the resume file. The file might be empty, corrupted, or image-based (PDFs with only images cannot be processed)."
                )
            
            text_length = len(resume_text.strip())
            if text_length < 50:
                raise HTTPException(
                    status_code=400,
                    detail=f"Extracted text is too short ({text_length} characters). Resume must contain at least 50 characters of readable text. The file might be mostly images or corrupted."
                )
            
            # Match resume against job description
            result = match_single_resume(job_description.strip(), resume_text)
            result["filename"] = file.filename
            # Include resume text for improvement feature (only if score < 80%)
            if result.get("normalized_score", 100) < 80:
                result["resume_text"] = resume_text
            return result
            
        finally:
            # Clean up temporary file
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error processing resume: {str(e)}"
        )

@app.post("/api/match-text")
async def match_resume_text(request: ResumeMatchRequest):
    """
    Match resume text (already extracted) against a job description
    
    Args:
        request: ResumeMatchRequest with job_description and resume_text fields
        
    Returns:
        Dictionary with match score, normalized score, and explanation
    """
    try:
        if not request.job_description or len(request.job_description.strip()) < 50:
            raise HTTPException(
                status_code=400,
                detail="Job description must be at least 50 characters"
            )
        
        if not request.resume_text or len(request.resume_text.strip()) < 50:
            raise HTTPException(
                status_code=400,
                detail="Resume text must be at least 50 characters"
            )
        
        result = match_single_resume(request.job_description.strip(), request.resume_text.strip())
        return result
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error matching resume: {str(e)}"
        )

@app.post("/api/improve-resume")
async def improve_resume_endpoint(request: ImproveResumeRequest):
    """
    Generate an improved version of the resume based on suggestions
    
    Args:
        request: ImproveResumeRequest with job_description, resume_text, and suggestions
        
    Returns:
        Dictionary with improved resume text
    """
    try:
        if not request.job_description or len(request.job_description.strip()) < 50:
            raise HTTPException(
                status_code=400,
                detail="Job description must be at least 50 characters"
            )
        
        if not request.resume_text or len(request.resume_text.strip()) < 50:
            raise HTTPException(
                status_code=400,
                detail="Resume text must be at least 50 characters"
            )
        
        if not request.suggestions or len(request.suggestions) == 0:
            raise HTTPException(
                status_code=400,
                detail="Suggestions list cannot be empty"
            )
        
        result = improve_resume(
            request.job_description.strip(),
            request.resume_text.strip(),
            request.suggestions
        )
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error improving resume: {str(e)}"
        )

@app.post("/api/improve-resume-pdf")
async def improve_resume_pdf_endpoint(request: ImproveResumeRequest):
    """
    Generate an improved version of the resume as PDF
    
    Args:
        request: ImproveResumeRequest with job_description, resume_text, and suggestions
        
    Returns:
        PDF file response
    """
    try:
        if not request.job_description or len(request.job_description.strip()) < 50:
            raise HTTPException(
                status_code=400,
                detail="Job description must be at least 50 characters"
            )
        
        if not request.resume_text or len(request.resume_text.strip()) < 50:
            raise HTTPException(
                status_code=400,
                detail="Resume text must be at least 50 characters"
            )
        
        if not request.suggestions or len(request.suggestions) == 0:
            raise HTTPException(
                status_code=400,
                detail="Suggestions list cannot be empty"
            )
        
        # Generate improved resume
        result = improve_resume(
            request.job_description.strip(),
            request.resume_text.strip(),
            request.suggestions
        )
        
        improved_text = result.get("improved_resume", request.resume_text)
        
        # Generate PDF
        pdf_bytes = generate_pdf_bytes(improved_text)
        
        # Return PDF as response
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": "attachment; filename=improved_resume.pdf"
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error generating PDF: {str(e)}"
        )

if __name__ == "__main__":
    print("="*70)
    print("Resume Matcher API Server")
    print("="*70)
    print("\nStarting server on http://localhost:8001")
    print("API endpoint: http://localhost:8001/api/match")
    print("\nPress Ctrl+C to stop")
    print("="*70 + "\n")
    
    uvicorn.run(app, host="0.0.0.0", port=8001, log_level="info")

