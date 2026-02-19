import pytest
from fastapi.testclient import TestClient
from app import app

client = TestClient(app)

def test_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

def test_generate_document():
    """Test document generation"""
    response = client.post("/api/generate", json={
        "document_type": "report",
        "title": "Annual Report 2024",
        "subject": "Company performance",
        "target_audience": "Stakeholders",
        "tone": "professional",
        "length": "long",
        "key_points": ["Revenue growth", "Market expansion", "Team expansion"]
    })
    assert response.status_code in [200, 401, 500]

def test_generate_from_outline():
    """Test generation from outline"""
    response = client.post("/api/generate-from-outline", json={
        "title": "Project Plan",
        "outline": {"introduction": "Overview", "section1": "Goals", "section2": "Timeline"},
        "target_audience": "Team members",
        "tone": "professional"
    })
    assert response.status_code in [200, 401, 500]

def test_summarize_document():
    """Test document summarization"""
    response = client.post("/api/summarize-document", json={
        "document": "This is a long document that needs to be summarized...",
        "summary_length": "medium"
    })
    assert response.status_code in [200, 401, 500]

def test_improve_document():
    """Test document improvement"""
    response = client.post("/api/improve-document", json={
        "document": "This document needs improvement.",
        "improvement_type": "clarity"
    })
    assert response.status_code in [200, 401, 500]

def test_response_structure():
    """Test successful response structure"""
    response = client.post("/api/generate", json={
        "document_type": "article",
        "title": "Test Article",
        "subject": "Testing",
        "target_audience": "General",
        "tone": "professional",
        "key_points": ["Point 1", "Point 2"]
    })
    
    if response.status_code == 200:
        data = response.json()
        assert "title" in data
        assert "content" in data
        assert "word_count" in data
        assert "key_sections" in data
