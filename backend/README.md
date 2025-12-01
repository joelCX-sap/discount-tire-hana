# 🚗 Tire Discounts - RAG Knowledge Base

An intelligent document query system for Tire Discounts that allows you to upload documents, vectorize them, and ask questions using natural language.

## 🌟 Features

- **Document Upload**: Upload PDF, DOCX, XLSX, CSV, and PPTX files
- **Automatic Vectorization**: Documents are automatically split into chunks and vectorized using SAP AI Hub
- **Vector Storage**: Embeddings stored in SAP HANA Cloud database (table: `RAG_TIRES`)
- **Intelligent Chat**: Ask questions in natural language and get answers based on your documents
- **Source Attribution**: See which documents were used to answer your questions

## 🏗️ Architecture

- **Frontend**: Streamlit web interface
- **Backend**: Python with RAG (Retrieval-Augmented Generation)
- **Vector Database**: SAP HANA Cloud with vector search capabilities
- **AI Services**: SAP AI Core for embeddings and language model

## 📋 Prerequisites

- Python 3.8+
- SAP HANA Cloud instance
- SAP AI Core access
- Environment variables configured (see below)

## 🚀 Installation

1. Clone the repository:
```bash
cd "Discount Tire"
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Configure environment variables in `.env` file:
```env
# HANA Database Configuration
HANA_ADDRESS=your-hana-host.hanacloud.ondemand.com
HANA_PORT=443
HANA_USER=your-username
HANA_PASSWORD=your-password
HANA_ENCRYPT=True

# SAP AI Core Configuration
AICORE_AUTH_URL=your-auth-url
AICORE_CLIENT_ID=your-client-id
AICORE_CLIENT_SECRET=your-client-secret
AICORE_RESOURCE_GROUP=default
AICORE_BASE_URL=your-aicore-url

# Embedding Model
EMBEDDING_MODEL_NAME=text-embedding-3-small
```

## 🎯 Usage

1. Start the application:
```bash
streamlit run app.py
```

2. Open your browser to `http://localhost:8501`

3. **Upload Documents**:
   - Go to the "Upload Documents" tab
   - Select a file (PDF, Word, Excel, CSV, or PowerPoint)
   - Click "Process and Store Document"
   - Wait for the document to be processed and vectorized

4. **Ask Questions**:
   - Go to the "Chatbot" tab
   - Type your question in natural language
   - Get intelligent answers based on your uploaded documents
   - See which documents were used as sources

## 📊 Database

The application uses the `RAG_TIRES` table in SAP HANA Cloud to store:
- Document chunks
- Vector embeddings (1536 dimensions)
- Metadata (filename, chunk index, timestamp)

The table is created automatically on first use.

## 🔧 Main Components

- **app.py**: Streamlit web interface
- **rag_dm.py**: Core RAG functionality (document processing, embedding generation, vector search)
- **requirements.txt**: Python dependencies
- **.env**: Environment configuration (not included in repository)

## 💡 Example Questions

Once you've uploaded documents about tire discounts, you can ask questions like:

- What are the tire discount policies?
- How do I apply for a tire warranty?
- What are the available tire brands?
- What is the return policy for tires?
- How do I schedule a tire installation appointment?
- What are the tire maintenance recommendations?

## 🛠️ Troubleshooting

### Connection Issues
- Verify your HANA credentials in `.env`
- Check that your HANA instance is running
- Ensure network connectivity to SAP HANA Cloud

### Document Processing Issues
- Verify file format is supported
- Check file size (very large files may take longer)
- Review logs for specific error messages

### AI Service Issues
- Verify SAP AI Core credentials
- Check that the embedding model is available
- Ensure you have sufficient AI Core quota

## 📝 License

This project is for internal use at Tire Discounts.

## 🤝 Support

For questions or issues, please contact the development team.
