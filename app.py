import os
import json
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uvicorn
from openai import OpenAI

app = FastAPI(
    title="AI Document Writer",
    description="AI-powered document and content generator"
)

# Configure AI client
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY", os.getenv("DEEPSEEK_API_KEY")))

# Request/Response models
class DocRequest(BaseModel):
    document_type: str  # report, proposal, guide, manual, policy, procedure, newsletter, article, case_study
    title: str
    subject: str
    target_audience: str
    tone: str = "professional"
    length: str = "medium"  # short, medium, long, comprehensive
    key_points: List[str]
    structure: Optional[str] = None  # problem_solution, comparison, chronological, modular
    include_toc: bool = True
    include_executive_summary: bool = False
    options: Optional[dict] = None

class DocResponse(BaseModel):
    title: str
    content: str
    word_count: int
    structure: str
    key_sections: List[str]
    usage: dict

@app.get("/")
async def root():
    return {"status": "healthy", "service": "ai-doc-writer"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "ai-doc-writer"}

@app.post("/api/generate", response_model=DocResponse)
async def generate_document(request: DocRequest):
    """Generate a complete document based on specifications"""
    try:
        length_words = {
            "short": "500-800 words",
            "medium": "1500-2500 words",
            "long": "4000-6000 words",
            "comprehensive": "8000+ words"
        }
        
        structure_guides = {
            "problem_solution": "Structure: Problem Statement → Analysis → Solution → Implementation → Results",
            "comparison": "Structure: Overview → Criteria → Option 1 → Option 2 → Comparison → Recommendation",
            "chronological": "Structure: Background → Timeline → Events → Analysis → Conclusion",
            "modular": "Structure: Introduction → Module 1 → Module 2 → Module 3 → Summary → Next Steps"
        }
        
        tone_guides = {
            "professional": "Formal, authoritative, objective",
            "casual": "Conversational, friendly, accessible",
            "academic": "Scholarly, cited, analytical",
            "technical": "Precise, detailed, jargon-appropriate"
        }
        
        prompt = f"""Generate a {request.document_type} document:

TITLE: {request.title}
SUBJECT: {request.subject}
TARGET AUDIENCE: {request.target_audience}
TONE: {request.tone}
LENGTH: {length_words.get(request.length, length_words['medium'])}
DOCUMENT TYPE: {request.document_type}
KEY POINTS: {", ".join(request.key_points)}
STRUCTURE: {structure_guides.get(request.structure, structure_guides['problem_solution']) if request.structure else 'Auto-determined based on content'}
TONE GUIDE: {tone_guides.get(request.tone, tone_guides['professional'])}

Include: Table of Contents: {"Yes" if request.include_toc else "No"}
Include: Executive Summary: {"Yes" if request.include_executive_summary else "No"}

Requirements:
- Professional formatting with clear headings
- Well-developed paragraphs with supporting details
- Logical flow and transitions
- Audience-appropriate language
- Actionable insights where applicable
- If length permits, include practical examples

Format as JSON with keys: title, content (complete document with markdown), word_count, key_sections (array of section titles)"""

        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": "You are an expert technical writer and document creator. You produce professional, polished documents that communicate effectively."},
                {"role": "user", "content": prompt}
            ],
            response_format={"type": "json_object"},
            max_tokens=4000
        )
        
        result = json.loads(response.choices[0].message.content)
        
        return DocResponse(
            title=result.get("title", request.title),
            content=result.get("content", ""),
            word_count=result.get("word_count", 0),
            structure=request.structure or "auto",
            key_sections=result.get("key_sections", []),
            usage={"tokens": response.usage.total_tokens}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Document generation failed: {str(e)}")

@app.post("/api/generate-from-outline")
async def generate_from_outline(
    title: str,
    outline: dict,
    target_audience: str,
    tone: str = "professional"
):
    """Generate a document from a structured outline"""
    try:
        prompt = f"""Generate a full document from this outline:

TITLE: {title}
AUDIENCE: {target_audience}
TONE: {tone}

OUTLINE:
{json.dumps(outline, indent=2)}

Expand each section with full content. Maintain consistent formatting and style throughout.
Return the complete document as markdown with all sections expanded."""

        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": "You are an expert document writer who transforms outlines into complete, polished documents."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=4000
        )
        
        return {
            "title": title,
            "content": response.choices[0].message.content,
            "usage": {"tokens": response.usage.total_tokens}
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Document generation from outline failed: {str(e)}")

@app.post("/api/summarize-document")
async def summarize_document(
    document: str,
    summary_length: str = "medium",
    focus_points: Optional[List[str]] = None
):
    """Generate a summary of a document"""
    try:
        length_map = {
            "short": "100-150 words",
            "medium": "250-400 words",
            "long": "500-700 words"
        }
        
        prompt = f"""Summarize this document:

DOCUMENT:
{document}

SUMMARY LENGTH: {length_map.get(summary_length, length_map['medium'])}

{"Focus on: " + ", ".join(focus_points) if focus_points else "Capture all key points"}

Requirements:
- Executive summary style
- Include main findings and conclusions
- Preserve key statistics and data
- Action-oriented conclusions

Format as JSON with keys: summary, key_points (array), recommendations (array if applicable)"""

        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": "You are an expert at distilling complex documents into clear, actionable summaries."},
                {"role": "user", "content": prompt}
            ],
            response_format={"type": "json_object"},
            max_tokens=1500
        )
        
        result = json.loads(response.choices[0].message.content)
        
        return {
            "summary": result.get("summary", ""),
            "key_points": result.get("key_points", []),
            "recommendations": result.get("recommendations", [])
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Document summarization failed: {str(e)}")

@app.post("/api/improve-document")
async def improve_document(
    document: str,
    improvement_type: str = "clarity"  # clarity, professionalism, engagement, conciseness, seo
):
    """Improve an existing document"""
    try:
        improvement_contexts = {
            "clarity": "Simplify language, improve readability, clarify complex ideas",
            "professionalism": "Elevate tone, remove casual language, add authority",
            "engagement": "Add hooks, storytelling elements, emotional triggers",
            "conciseness": "Remove redundancy, tighten prose, cut unnecessary words",
            "seo": "Optimize keywords, improve structure, add headers, enhance discoverability"
        }
        
        prompt = f"""Improve this document:

ORIGINAL DOCUMENT:
{document}

IMPROVEMENT FOCUS: {improvement_type}
CONTEXT: {improvement_contexts.get(improvement_type, improvement_contexts['clarity'])}

Return the improved document with explanations for key changes made."""

        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": "You are an expert editor who transforms good documents into exceptional ones."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=4000
        )
        
        return {
            "improved_document": response.choices[0].message.content,
            "improvement_type": improvement_type
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Document improvement failed: {str(e)}")

if __name__ == "__main__":
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
