from ragresume import qa
import sys

query = "Find candidates with Python + Data Engineering experience"
try:
    # RetrievalQA can take either a string or dict with 'query' key
    result = qa.invoke(query)
    
    print("\n" + "="*70)
    print("QUERY:", query)
    print("="*70)
    
    # Extract answer
    answer = result.get('result', result) if isinstance(result, dict) else result
    print("\nANSWER:\n")
    print(answer)
    
    # Show source documents if available
    if isinstance(result, dict) and 'source_documents' in result:
        print("\n" + "-"*70)
        print("SOURCES (Resumes used):")
        print("-"*70)
        for i, doc in enumerate(result['source_documents'][:3], 1):
            source = doc.metadata.get('source', 'Unknown')
            print(f"\n[{i}] {source}")
            print(f"    Excerpt: {doc.page_content[:200]}...")
    
    print("\n" + "="*70)
except Exception as e:
    print(f"\nError: {e}")
    print("\nNote: The model loads directly without a server.")
    print("If this is the first run, it may take 2-3 minutes to download the model.")
    sys.exit(1)
