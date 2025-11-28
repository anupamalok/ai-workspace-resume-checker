"""
Job Description to Resume Matcher

Usage:
    python matchJob.py                    # Interactive mode
    python matchJob.py "job description"  # Command line
    python matchJob.py job_desc.txt       # From file
"""

from matchResumes import match_resumes_to_job
import sys
import os

def main():
    print("="*70)
    print("JOB DESCRIPTION TO RESUME MATCHER")
    print("="*70)
    
    # Get job description from command line, file, or stdin
    if len(sys.argv) > 1:
        arg = sys.argv[1]
        # Check if it's a file
        if os.path.isfile(arg):
            print(f"\nReading job description from: {arg}\n")
            with open(arg, 'r') as f:
                job_desc = f.read()
        else:
            # Treat as direct text
            job_desc = arg
    else:
        # Interactive mode
        print("\nEnter the job description below.")
        print("(Press Enter twice or Ctrl+D when finished)\n")
        
        lines = []
        try:
            while True:
                line = input()
                if line.strip() == "" and lines:  # Empty line after content
                    break
                lines.append(line)
        except EOFError:
            pass
        except KeyboardInterrupt:
            print("\n\nCancelled.")
            sys.exit(0)
        
        if not lines:
            print("No job description provided. Using example...")
            job_desc = """
We are looking for a Data Engineer with strong Python skills.
Requirements:
- 3+ years of experience in data engineering
- Proficiency in Python, SQL, and ETL processes
- Experience with cloud platforms (AWS, GCP, or Azure)
- Knowledge of data warehousing and data pipelines
- Strong problem-solving skills
"""
        else:
            job_desc = "\n".join(lines)
    
    print("\n" + "="*70)
    print("JOB DESCRIPTION:")
    print("="*70)
    print(job_desc)
    print("\n" + "="*70)
    print("Finding best matching resumes...")
    print("="*70 + "\n")
    
    try:
        results = match_resumes_to_job(job_desc)
        
        print(f"\n✓ Found {results['total_resumes_found']} resumes with matches")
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
            # Format explanation with proper indentation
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
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()

