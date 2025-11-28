from langchain_community.llms import HuggingFacePipeline
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_classic.chains import RetrievalQA
from langchain_core.prompts import PromptTemplate
from transformers import AutoModelForCausalLM, AutoTokenizer, pipeline
import torch

emb = HuggingFaceEmbeddings(model_name="sentence-transformers/all-mpnet-base-v2")

vectorstore = FAISS.load_local("faiss_resume_index", embeddings=emb, allow_dangerous_deserialization=True)

retriever = vectorstore.as_retriever(search_kwargs={"k": 4})

# Using HuggingFace transformers directly (CPU-friendly, no server needed)
# This loads the model directly and works much faster on CPU than vLLM
print("Loading Qwen2.5-1.5B model (this may take 2-3 minutes on first run)...")
model_name = "Qwen/Qwen2.5-1.5B-Instruct"
tokenizer = AutoTokenizer.from_pretrained(model_name)
model = AutoModelForCausalLM.from_pretrained(
    model_name,
    torch_dtype=torch.float32,  # Use float32 for CPU
    low_cpu_mem_usage=True
)
model = model.to("cpu")  # Explicitly move to CPU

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

# Custom prompt optimized for Qwen instruction-following format
prompt_template = """<|im_start|>system
You are a helpful assistant that analyzes resumes to find matching candidates. Use ONLY the provided resume excerpts to answer questions. Be specific and mention actual skills, experiences, and candidate names when available.<|im_end|>
<|im_start|>user
Based on the following resume excerpts, answer the question about candidates:

{context}

Question: {question}

Provide a specific answer based ONLY on the resume information above. List which candidates match, their relevant skills, and experiences. If no candidates match, clearly state that.<|im_end|>
<|im_start|>assistant
"""
PROMPT = PromptTemplate(
    template=prompt_template, input_variables=["context", "question"]
)

qa = RetrievalQA.from_chain_type(
    llm=llm, 
    retriever=retriever,
    chain_type_kwargs={"prompt": PROMPT},
    return_source_documents=True
)
