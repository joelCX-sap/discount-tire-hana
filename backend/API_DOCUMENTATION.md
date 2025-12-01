# Tire Discounts RAG API Documentation

REST API for document processing and intelligent Q&A using RAG (Retrieval-Augmented Generation).

## Base URL
```
http://localhost:8000
```

## Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Start the API Server
```bash
python api.py
```

The server will start at `http://localhost:8000`

### 3. Access Interactive Documentation
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

---

## API Endpoints

### Health Check

#### GET `/`
Check if API is running

**Response:**
```json
{
  "status": "healthy",
  "message": "Tire Discounts RAG API is running"
}
```

**cURL Example:**
```bash
curl http://localhost:8000/
```

---

### Document Upload & Processing

#### POST `/api/documents/upload`
Upload and process a document. The document will be:
1. Text extracted
2. Split into chunks
3. Vectorized using embeddings
4. Stored in HANA vector database (RAG_TIRES table)
5. Saved to storage (DMS or local)

**Supported formats:** PDF, DOCX, XLSX, XLS, CSV, PPTX, PPT

**Request:**
- Content-Type: `multipart/form-data`
- Body: `file` (file upload)

**Response:**
```json
{
  "success": true,
  "message": "Document processed successfully: 6 chunks stored in RAG_TIRES (File saved to Local storage)",
  "filename": "SHOP FAQ.pdf"
}
```

**cURL Example:**
```bash
curl -X POST "http://localhost:8000/api/documents/upload" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@/path/to/document.pdf"
```

**Python Example:**
```python
import requests

url = "http://localhost:8000/api/documents/upload"
files = {"file": open("document.pdf", "rb")}
response = requests.post(url, files=files)
print(response.json())
```

---

### Chat / Q&A

#### POST `/api/chat/ask`
Ask a question using RAG. The system will:
1. Search for similar chunks in the vector database
2. Generate an answer using LLM with context
3. Return answer and source documents

**Request:**
```json
{
  "question": "What is BOPIS and how does it work?"
}
```

**Response:**
```json
{
  "answer": "BOPIS (Buy Online, Pick Up In Store) is a service that allows customers to purchase tires online and pick them up at a physical store location. According to the documentation, BOPIS orders follow a specific workflow...",
  "sources": [
    {
      "filename": "BOPIS and Delivering on Expectations.pdf",
      "similarity": 0.892,
      "text_preview": "BOPIS stands for Buy Online, Pick Up In Store. This service allows customers to...",
      "download_path": "documents/BOPIS and Delivering on Expectations.pdf",
      "download_url": null
    }
  ]
}
```

**cURL Example:**
```bash
curl -X POST "http://localhost:8000/api/chat/ask" \
  -H "Content-Type: application/json" \
  -d '{"question": "What is BOPIS?"}'
```

**Python Example:**
```python
import requests

url = "http://localhost:8000/api/chat/ask"
data = {"question": "What is BOPIS and how does it work?"}
response = requests.post(url, json=data)
result = response.json()

print("Answer:", result["answer"])
print("\nSources:")
for source in result["sources"]:
    print(f"- {source['filename']} (similarity: {source['similarity']})")
```

---

### Database Statistics

#### GET `/api/stats`
Get statistics about the vector database

**Response:**
```json
{
  "total_chunks": 52,
  "unique_files": 6,
  "files_info": [
    {
      "filename": "SHOP FAQ.pdf",
      "chunks": 6,
      "last_updated": "2024-11-24 19:40:32.123456"
    },
    {
      "filename": "BOPIS and Delivering on Expectations.pdf",
      "chunks": 7,
      "last_updated": "2024-11-24 19:40:45.654321"
    }
  ]
}
```

**cURL Example:**
```bash
curl http://localhost:8000/api/stats
```

---

### Document Management

#### GET `/api/documents/list`
List all available documents for download

**Response:**
```json
{
  "documents": [
    {
      "filename": "SHOP FAQ.pdf",
      "size": 245632,
      "size_kb": 239.88,
      "download_url": "/api/documents/download/SHOP FAQ.pdf"
    },
    {
      "filename": "BOPIS and Delivering on Expectations.pdf",
      "size": 312445,
      "size_kb": 305.12,
      "download_url": "/api/documents/download/BOPIS and Delivering on Expectations.pdf"
    }
  ]
}
```

**cURL Example:**
```bash
curl http://localhost:8000/api/documents/list
```

#### GET `/api/documents/download/{filename}`
Download a specific document

**Response:** File download

**cURL Example:**
```bash
curl -O http://localhost:8000/api/documents/download/SHOP%20FAQ.pdf
```

**Python Example:**
```python
import requests

url = "http://localhost:8000/api/documents/download/SHOP FAQ.pdf"
response = requests.get(url)

with open("downloaded_file.pdf", "wb") as f:
    f.write(response.content)
```

---

### Database Operations

#### DELETE `/api/database/clear`
Clear all documents from the vector database

⚠️ **WARNING:** This operation is irreversible!

**Response:**
```json
{
  "success": true,
  "message": "All documents have been deleted successfully"
}
```

**cURL Example:**
```bash
curl -X DELETE http://localhost:8000/api/database/clear
```

---

## Complete Usage Example

### Python Script
```python
import requests
import json

BASE_URL = "http://localhost:8000"

# 1. Check API health
response = requests.get(f"{BASE_URL}/health")
print("Health:", response.json())

# 2. Upload a document
with open("document.pdf", "rb") as f:
    files = {"file": f}
    response = requests.post(f"{BASE_URL}/api/documents/upload", files=files)
    print("Upload:", response.json())

# 3. Get statistics
response = requests.get(f"{BASE_URL}/api/stats")
stats = response.json()
print(f"\nTotal chunks: {stats['total_chunks']}")
print(f"Unique files: {stats['unique_files']}")

# 4. Ask a question
question = {"question": "What is the return policy for tires?"}
response = requests.post(f"{BASE_URL}/api/chat/ask", json=question)
result = response.json()

print(f"\nQuestion: {question['question']}")
print(f"Answer: {result['answer']}")
print(f"\nSources used: {len(result['sources'])}")
for source in result['sources']:
    print(f"  - {source['filename']} (similarity: {source['similarity']})")

# 5. List available documents
response = requests.get(f"{BASE_URL}/api/documents/list")
documents = response.json()
print(f"\nAvailable documents: {len(documents['documents'])}")
for doc in documents['documents']:
    print(f"  - {doc['filename']} ({doc['size_kb']} KB)")
```

---

## Error Handling

All endpoints return standard HTTP status codes:

- **200**: Success
- **400**: Bad Request (invalid input)
- **404**: Not Found
- **500**: Internal Server Error

Error responses have the format:
```json
{
  "detail": "Error message description"
}
```

---

## Running in Production

### Using Gunicorn
```bash
pip install gunicorn
gunicorn api:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

### Using Docker
```dockerfile
FROM python:3.9

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

CMD ["uvicorn", "api:app", "--host", "0.0.0.0", "--port", "8000"]
```

---

## Configuration

The API uses the same configuration as the Streamlit app:
- `.env` file for environment variables (HANA credentials, SAP AI Hub, etc.)
- `dms.json` for SAP DMS configuration (optional)

Make sure these files are properly configured before starting the API.

---

## Support

For issues or questions, please check:
- Interactive API documentation at http://localhost:8000/docs
- Project README.md
- Streamlit app at http://localhost:8501
