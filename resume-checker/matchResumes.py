from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.llms import HuggingFacePipeline
from langchain_core.prompts import PromptTemplate
from transformers import AutoModelForCausalLM, AutoTokenizer, pipeline
import torch
from collections import defaultdict
import numpy as np
import re

# Load embeddings and vector store
emb = HuggingFaceEmbeddings(model_name="sentence-transformers/all-mpnet-base-v2")
vectorstore = FAISS.load_local("faiss_resume_index", embeddings=emb, allow_dangerous_deserialization=True)
retriever = vectorstore.as_retriever(search_kwargs={"k": 20})  # Get more chunks for better matching

# Load LLM
print("Loading Qwen2.5-1.5B model (this may take 2-3 minutes on first run)...")
model_name = "Qwen/Qwen2.5-1.5B-Instruct"
tokenizer = AutoTokenizer.from_pretrained(model_name)
model = AutoModelForCausalLM.from_pretrained(
    model_name,
    torch_dtype=torch.float32,
    low_cpu_mem_usage=True
)
model = model.to("cpu")

pipe = pipeline(
    "text-generation",
    model=model,
    tokenizer=tokenizer,
    max_new_tokens=512,
    temperature=0,
    do_sample=False
)

llm = HuggingFacePipeline(pipeline=pipe)
print("Model loaded successfully!")

def match_resumes_to_job(job_description):
    """
    Match resumes to a job description and return ranked results.
    
    Args:
        job_description: The job description text
        
    Returns:
        Dictionary with ranked resumes and matching details
    """
    # Retrieve relevant chunks (use invoke() for newer LangChain versions)
    relevant_docs = retriever.invoke(job_description)
    
    # Group chunks by resume (source)
    resume_scores = defaultdict(lambda: {"chunks": [], "total_score": 0, "content": []})
    
    # Calculate similarity scores for each chunk
    job_embedding = np.array(emb.embed_query(job_description))
    
    for doc in relevant_docs:
        source = doc.metadata.get('source', 'Unknown')
        chunk_embedding = np.array(emb.embed_query(doc.page_content))
        
        # Calculate cosine similarity
        similarity = np.dot(job_embedding, chunk_embedding) / (
            np.linalg.norm(job_embedding) * np.linalg.norm(chunk_embedding)
        )
        
        resume_scores[source]["chunks"].append({
            "content": doc.page_content,
            "similarity": float(similarity)
        })
        resume_scores[source]["total_score"] += float(similarity)
        resume_scores[source]["content"].append(doc.page_content)
    
    # Rank resumes by total similarity score
    ranked_resumes = sorted(
        resume_scores.items(),
        key=lambda x: x[1]["total_score"],
        reverse=True
    )
    
    # Use LLM to generate summary for top matches
    top_resumes = ranked_resumes[:5]  # Top 5 matches
    
    # Calculate normalized scores (0-100%)
    # Use the highest score as 100% (relative normalization)
    if top_resumes:
        max_score = max(data["total_score"] for _, data in top_resumes)
        # Normalize: highest score = 100%, minimum factor of 1.0 to avoid division by zero
        normalization_factor = max(max_score, 1.0)
    else:
        normalization_factor = 1.0  # Default if no matches
    
    results = []
    for resume_name, data in top_resumes:
        # Combine all chunks for this resume
        combined_content = "\n\n".join(data["content"][:3])  # Top 3 chunks
        
        # Create prompt for LLM to explain the match
        prompt_text = f"""<|im_start|>system
You are a resume matching assistant. Analyze why a resume matches a job description and provide a brief summary.<|im_end|>
<|im_start|>user
Job Description:
{job_description[:1000]}

Resume Excerpts:
{combined_content[:1500]}

Explain why this resume matches the job description. Be specific about relevant skills, experience, and qualifications. Keep it concise (2-3 sentences).<|im_end|>
<|im_start|>assistant
"""
        
        try:
            # Use LLM to generate explanation
            llm_response = llm.invoke(prompt_text)
            if isinstance(llm_response, str):
                explanation = llm_response.strip()
            else:
                # Extract text from pipeline output
                explanation = str(llm_response).strip()
            # Clean up - remove prompt if it got included
            if "<|im_start|>" in explanation:
                explanation = explanation.split("<|im_start|>assistant")[-1].strip()
            if len(explanation) > 500:
                explanation = explanation[:500] + "..."
        except Exception as e:
            # Fallback: create simple explanation from score
            explanation = f"Strong match based on similarity score of {data['total_score']:.3f}. Resume contains relevant skills and experience."
        
        # Calculate normalized score (0-100%)
        normalized_score = min(100.0, (data["total_score"] / normalization_factor) * 100.0)
        
        results.append({
            "resume": resume_name,
            "match_score": round(data["total_score"], 3),
            "normalized_score": round(normalized_score, 1),  # Percentage score
            "num_matching_chunks": len(data["chunks"]),
            "explanation": explanation,
            "top_chunks": data["chunks"][:2]  # Top 2 most relevant chunks
        })
    
    return {
        "job_description": job_description,
        "total_resumes_found": len(resume_scores),
        "top_matches": results
    }

def match_single_resume(job_description, resume_text):
    """
    Match a single uploaded resume against a job description.
    
    Args:
        job_description: The job description text
        resume_text: The resume text content
        
    Returns:
        Dictionary with match score, normalized score, and explanation
    """
    # Create embeddings for job description and resume
    job_embedding = np.array(emb.embed_query(job_description))
    resume_embedding = np.array(emb.embed_query(resume_text))
    
    # Calculate cosine similarity
    similarity = np.dot(job_embedding, resume_embedding) / (
        np.linalg.norm(job_embedding) * np.linalg.norm(resume_embedding)
    )
    
    # Normalize score to 0-100% (using practical max of 1.0 for single resume)
    # Cosine similarity ranges from -1 to 1, but for embeddings it's typically 0.3-0.9
    # We'll normalize assuming max similarity of 1.0 = 100%
    normalized_score = max(0, min(100, similarity * 100))
    
    # Determine if we need to generate suggestions (score < 80%)
    needs_improvement = normalized_score < 80
    
    # Generate explanation using LLM
    if needs_improvement:
        prompt_text = f"""<|im_start|>system
You are a resume matching assistant. Analyze how well a resume matches a job description and provide specific feedback with actionable improvement suggestions.<|im_end|>
<|im_start|>user
Job Description:
{job_description[:1000]}

Resume:
{resume_text[:2000]}

Analyze how well this resume matches the job description. Provide:
1. A brief assessment of the match (2-3 sentences)
2. Specific improvement suggestions (3-5 actionable items) to increase the match score, such as:
   - Missing skills to add
   - Experience gaps to address
   - Keywords to include
   - Sections to enhance

Format your response as:
ASSESSMENT: [your assessment]
SUGGESTIONS:
1. [first suggestion]
2. [second suggestion]
3. [third suggestion]
...<|im_end|>
<|im_start|>assistant
"""
    else:
        prompt_text = f"""<|im_start|>system
You are a resume matching assistant. Analyze how well a resume matches a job description and provide a brief, specific explanation.<|im_end|>
<|im_start|>user
Job Description:
{job_description[:1000]}

Resume:
{resume_text[:2000]}

Analyze how well this resume matches the job description. Be specific about:
1. Relevant skills that match
2. Relevant experience that matches
3. Overall match assessment

Keep it concise (3-4 sentences).<|im_end|>
<|im_start|>assistant
"""
    
    try:
        llm_response = llm.invoke(prompt_text)
        if isinstance(llm_response, str):
            explanation = llm_response.strip()
        else:
            explanation = str(llm_response).strip()
        
        # Clean up - remove prompt if it got included
        if "<|im_start|>" in explanation:
            explanation = explanation.split("<|im_start|>assistant")[-1].strip()
        
        # Parse suggestions if score < 80%
        suggestions = []
        if needs_improvement:
            # Try to extract suggestions from the response
            if "SUGGESTIONS:" in explanation or "Suggestions:" in explanation:
                parts = explanation.split("SUGGESTIONS:") if "SUGGESTIONS:" in explanation else explanation.split("Suggestions:")
                if len(parts) > 1:
                    suggestions_text = parts[1].strip()
                    # Extract numbered list items
                    suggestion_items = re.findall(r'\d+\.\s*(.+?)(?=\d+\.|$)', suggestions_text, re.DOTALL)
                    suggestions = [s.strip() for s in suggestion_items if s.strip()]
            
            # If no structured suggestions found, try to extract from the text
            if not suggestions:
                # Look for bullet points or numbered items
                lines = explanation.split('\n')
                for line in lines:
                    line = line.strip()
                    if line and (line.startswith('-') or line.startswith('•') or 
                                (line[0].isdigit() and '.' in line[:3])):
                        suggestion = line.lstrip('-•0123456789. ').strip()
                        if suggestion and len(suggestion) > 10:
                            suggestions.append(suggestion)
            
            # Limit suggestions to 5
            suggestions = suggestions[:5]
            
            # If still no suggestions, create generic ones based on score
            if not suggestions:
                if normalized_score < 50:
                    suggestions = [
                        "Review the job description and identify key skills mentioned",
                        "Add relevant technical skills and tools to your resume",
                        "Highlight experience that matches the job requirements",
                        "Include specific achievements and quantifiable results",
                        "Use keywords from the job description throughout your resume"
                    ]
                else:
                    suggestions = [
                        "Add more specific skills mentioned in the job description",
                        "Highlight relevant projects or experience more prominently",
                        "Include keywords from the job description naturally in your resume",
                        "Quantify your achievements with specific numbers or metrics"
                    ]
        
        # Limit explanation length
        if len(explanation) > 800:
            explanation = explanation[:800] + "..."
            
    except Exception as e:
        # Fallback explanation
        if similarity >= 0.7:
            explanation = f"Strong match (similarity: {similarity:.3f}). The resume contains relevant skills and experience that align well with the job requirements."
        elif similarity >= 0.5:
            explanation = f"Moderate match (similarity: {similarity:.3f}). The resume has some relevant qualifications but may be missing some key requirements."
        else:
            explanation = f"Weak match (similarity: {similarity:.3f}). The resume may not be a strong fit for this position."
        
        # Add generic suggestions for low scores
        if needs_improvement and not suggestions:
            if normalized_score < 50:
                suggestions = [
                    "Review the job description and identify key skills mentioned",
                    "Add relevant technical skills and tools to your resume",
                    "Highlight experience that matches the job requirements"
                ]
            else:
                suggestions = [
                    "Add more specific skills mentioned in the job description",
                    "Include keywords from the job description naturally in your resume"
                ]
    
    result = {
        "match_score": round(float(similarity), 4),
        "normalized_score": round(normalized_score, 1),
        "explanation": explanation,
        "job_description": job_description[:200] + "..." if len(job_description) > 200 else job_description
    }
    
    # Add suggestions if score < 80%
    if needs_improvement and suggestions:
        result["suggestions"] = suggestions
    
    return result

def improve_resume(job_description, resume_text, suggestions):
    """
    Generate an improved version of the resume based on suggestions.
    Ensures the improved version maintains or increases the match score.
    
    Args:
        job_description: The job description text
        resume_text: The original resume text
        suggestions: List of improvement suggestions
        
    Returns:
        Dictionary with improved resume text and validation
    """
    # Extract key keywords from job description for better matching
    import re
    # Find important technical terms, skills, and requirements
    job_keywords = []
    # Look for common skill patterns
    skill_patterns = [
        r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\s+(?:experience|skills?|proficiency|knowledge|expertise)',
        r'(?:Python|Java|JavaScript|SQL|AWS|Azure|GCP|Docker|Kubernetes|React|Node|Angular|Spring|Django|Flask|MongoDB|PostgreSQL|MySQL|Redis|Kafka|Spark|Hadoop|TensorFlow|PyTorch|Machine Learning|Data Science|Data Engineering|Software Engineering|DevOps|CI/CD)',
        r'\d+\+?\s*years?\s+(?:of\s+)?(?:experience|in)',
    ]
    for pattern in skill_patterns:
        matches = re.findall(pattern, job_description, re.IGNORECASE)
        job_keywords.extend([m.lower() if isinstance(m, str) else m[0].lower() for m in matches if m])
    
    # Get unique keywords
    job_keywords = list(set(job_keywords))[:20]  # Limit to top 20
    
    # Create prompt to improve the resume
    suggestions_text = "\n".join([f"- {s}" for s in suggestions])
    keywords_text = ", ".join(job_keywords[:10]) if job_keywords else "keywords from the job description"
    
    prompt_text = f"""<|im_start|>system
You are a professional resume writer. Your task is to improve a resume to better match a job description by ADDING keywords and skills while PRESERVING ALL original content.<|im_end|>
<|im_start|>user
Job Description:
{job_description[:1500]}

Original Resume (PRESERVE ALL OF THIS):
{resume_text[:3000]}

Improvement Suggestions:
{suggestions_text}

Important Keywords to Include: {keywords_text}

CRITICAL INSTRUCTIONS:
1. PRESERVE 100% of the original resume content - DO NOT remove or shorten anything
2. ADD missing keywords from the job description naturally into existing sections
3. ENHANCE existing bullet points by adding relevant keywords, not replacing them
4. ADD a skills section or enhance existing skills section with missing keywords
5. DO NOT fabricate experience - only add skills/keywords that can be reasonably inferred
6. Keep the exact same structure, format, and order
7. Make additions natural and contextual - integrate keywords into existing sentences
8. The improved resume should be LONGER than the original (more keywords added)

Return ONLY the improved resume text with all original content plus additions. No explanations.<|im_end|>
<|im_start|>assistant
"""
    
    try:
        llm_response = llm.invoke(prompt_text)
        if isinstance(llm_response, str):
            improved_text = llm_response.strip()
        else:
            improved_text = str(llm_response).strip()
        
        # Clean up - remove prompt if it got included
        if "<|im_start|>" in improved_text:
            improved_text = improved_text.split("<|im_start|>assistant")[-1].strip()
        
        # Remove any explanatory text that might have been added
        # Look for common patterns like "Here is the improved resume:" etc.
        lines = improved_text.split('\n')
        start_idx = 0
        for i, line in enumerate(lines):
            line_lower = line.lower().strip()
            if any(phrase in line_lower for phrase in ['improved resume', 'here is', 'updated resume', 'revised resume']):
                start_idx = i + 1
                break
        
        improved_text = '\n'.join(lines[start_idx:]).strip()
        
        # Ensure we have reasonable length
        if len(improved_text) < len(resume_text) * 0.8:  # If too much was removed
            # Fallback: manually enhance the original
            improved_text = enhance_resume_with_keywords(resume_text, job_description, suggestions)
        
        # Validate improvement by checking if key content is preserved
        original_words = set(resume_text.lower().split())
        improved_words = set(improved_text.lower().split())
        preserved_ratio = len(original_words.intersection(improved_words)) / len(original_words) if original_words else 0
        
        # If less than 70% of original words are preserved, use enhanced version
        if preserved_ratio < 0.7:
            improved_text = enhance_resume_with_keywords(resume_text, job_description, suggestions)
        
        # Calculate match scores for validation
        original_score = match_single_resume(job_description, resume_text).get("normalized_score", 0)
        improved_score = match_single_resume(job_description, improved_text).get("normalized_score", 0)
        
        # If improved score is lower, use a more conservative enhancement
        if improved_score < original_score:
            improved_text = enhance_resume_with_keywords(resume_text, job_description, suggestions)
            improved_score = match_single_resume(job_description, improved_text).get("normalized_score", 0)
        
        return {
            "improved_resume": improved_text,
            "original_length": len(resume_text),
            "improved_length": len(improved_text),
            "original_score": round(original_score, 1),
            "improved_score": round(improved_score, 1),
            "score_improvement": round(improved_score - original_score, 1)
        }
        
    except Exception as e:
        # Fallback: return original resume with note
        return {
            "improved_resume": resume_text + "\n\n[Note: Could not generate improved version automatically. Please manually incorporate the suggestions provided above.]",
            "original_length": len(resume_text),
            "improved_length": len(resume_text),
            "error": str(e)
        }

def enhance_resume_with_keywords(resume_text, job_description, suggestions):
    """
    Conservative enhancement: Add keywords to resume without removing content.
    This is a fallback method that ensures content preservation.
    """
    import re
    
    # Extract key terms from job description
    # Look for technical skills, tools, and requirements
    keywords = []
    
    # Common technical terms
    tech_terms = re.findall(r'\b(?:Python|Java|JavaScript|TypeScript|SQL|NoSQL|AWS|Azure|GCP|Docker|Kubernetes|React|Vue|Angular|Node|Express|Django|Flask|Spring|MongoDB|PostgreSQL|MySQL|Redis|Kafka|Spark|Hadoop|TensorFlow|PyTorch|Scikit-learn|Pandas|NumPy|Git|Jenkins|CI/CD|Agile|Scrum)\b', job_description, re.IGNORECASE)
    keywords.extend([t.lower() for t in tech_terms])
    
    # Years of experience patterns
    exp_patterns = re.findall(r'(\d+)\+?\s*years?', job_description, re.IGNORECASE)
    if exp_patterns:
        keywords.append(f"{max(exp_patterns)}+ years experience")
    
    # Get unique keywords not already in resume
    resume_lower = resume_text.lower()
    new_keywords = [kw for kw in set(keywords) if kw not in resume_lower][:10]
    
    if not new_keywords:
        return resume_text
    
    # Try to add keywords to skills section or create one
    enhanced = resume_text
    
    # Check if there's a skills section
    skills_section_pattern = r'(?i)(skills?[:\s]*\n)'
    if re.search(skills_section_pattern, enhanced):
        # Add to existing skills section
        enhanced = re.sub(
            skills_section_pattern,
            lambda m: m.group(1) + ', '.join(new_keywords[:5]) + '\n',
            enhanced,
            count=1
        )
    else:
        # Add a skills section before the end
        enhanced = enhanced + f"\n\nSkills: {', '.join(new_keywords)}"
    
    return enhanced

if __name__ == "__main__":
    # Example job description
    job_desc = """
    We are looking for a Data Engineer with strong Python skills.
    Requirements:
    - 3+ years of experience in data engineering
    - Proficiency in Python, SQL, and ETL processes
    - Experience with cloud platforms (AWS, GCP, or Azure)
    - Knowledge of data warehousing and data pipelines
    - Strong problem-solving skills
    """
    
    print("="*70)
    print("RESUME MATCHING SYSTEM")
    print("="*70)
    print("\nJob Description:")
    print(job_desc.strip())
    print("\n" + "="*70)
    print("Finding best matching resumes...")
    print("="*70 + "\n")
    
    results = match_resumes_to_job(job_desc)
    
    print(f"✓ Found {results['total_resumes_found']} resumes with matches")
    print(f"  Showing top {len(results['top_matches'])} matches\n")
    print("="*70)
    print("TOP MATCHING RESUMES")
    print("="*70 + "\n")
    
    for i, match in enumerate(results["top_matches"], 1):
        normalized_score = match.get('normalized_score', min(100.0, (match['match_score'] / 10.0) * 100.0))
        print(f"{'─'*70}")
        print(f"🏆 RANK #{i}: {match['resume']}")
        print(f"   Match Score: {normalized_score:.1f}% (raw: {match['match_score']:.3f}) | Matching Sections: {match['num_matching_chunks']}")
        print(f"\n   Why this match:")
        explanation_lines = match['explanation'].split('\n')
        for line in explanation_lines:
            print(f"   {line.strip()}")
        print(f"\n   Most Relevant Sections:")
        for j, chunk in enumerate(match['top_chunks'], 1):
            preview = chunk['content'][:150].replace('\n', ' ')
            print(f"   [{j}] (Similarity: {chunk['similarity']:.3f})")
            print(f"       {preview}...")
        print()
    
    print("="*70)
    print("✓ Matching complete!")
    print("="*70)

