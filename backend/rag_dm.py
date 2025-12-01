#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import logging
import json
import uuid
from datetime import datetime
from dotenv import load_dotenv
from io import BytesIO
from pathlib import Path

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuration
EMBEDDING_MODEL_NAME = os.getenv('EMBEDDING_MODEL_NAME', 'text-embedding-3-small')
TABLE_NAME = "RAG_TIRES"
DOCUMENT_STORAGE_DIR = "documents"

# SAP AI Hub imports
EMBEDDINGS_AVAILABLE = False
ORCHESTRATION_AVAILABLE = False

try:
    from gen_ai_hub.orchestration.models.message import SystemMessage, UserMessage
    from gen_ai_hub.orchestration.models.template import Template
    from gen_ai_hub.orchestration.models.llm import LLM
    from gen_ai_hub.orchestration.models.config import OrchestrationConfig
    from gen_ai_hub.orchestration.service import OrchestrationService
    ORCHESTRATION_AVAILABLE = True
    logger.info("SAP AI Hub Orchestration loaded successfully")
except Exception as e:
    logger.warning(f"SAP AI Hub Orchestration not available: {e}")

try:
    from gen_ai_hub.proxy.core.proxy_clients import get_proxy_client
    from gen_ai_hub.proxy.native.openai import embeddings
    proxy_client = get_proxy_client("gen-ai-hub")
    EMBEDDINGS_AVAILABLE = True
    logger.info("SAP AI Hub embeddings proxy loaded successfully")
except Exception as e:
    logger.warning(f"SAP AI Hub embeddings proxy not available: {e}")

# HANA connection
HANA_AVAILABLE = False
try:
    from hana_ml import ConnectionContext
    HANA_AVAILABLE = True
    logger.info("HANA ML library loaded successfully")
except Exception as e:
    try:
        import hdbcli
        from hdbcli import dbapi
        HANA_AVAILABLE = True
        logger.info("HANA dbcli loaded successfully")
    except Exception as e2:
        logger.error(f"HANA libraries not available: {e2}")

class DocumentProcessor:
    """Document processor for text extraction"""
    
    @staticmethod
    def extract_text_from_pdf(file_content):
        """Extract text from PDF file"""
        try:
            import PyPDF2
            pdf_reader = PyPDF2.PdfReader(BytesIO(file_content))
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"
            logger.info(f"PDF extracted: {len(text)} characters")
            return text
        except Exception as e:
            logger.error(f"Error extracting PDF: {e}")
            return ""
    
    @staticmethod
    def extract_text_from_docx(file_content):
        """Extract text from Word document"""
        try:
            from docx import Document
            doc = Document(BytesIO(file_content))
            text = ""
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
            logger.info(f"DOCX extracted: {len(text)} characters")
            return text
        except Exception as e:
            logger.error(f"Error extracting DOCX: {e}")
            return ""
    
    @staticmethod
    def extract_text_from_excel(file_content, filename):
        """Extract text from Excel file"""
        try:
            import pandas as pd
            excel_file = pd.ExcelFile(BytesIO(file_content))
            text = f"Excel File: {filename}\n\n"
            
            for sheet_name in excel_file.sheet_names:
                df = pd.read_excel(BytesIO(file_content), sheet_name=sheet_name)
                text += f"=== Sheet: {sheet_name} ===\n"
                text += df.to_string(index=False) + "\n\n"
            
            logger.info(f"Excel extracted: {len(excel_file.sheet_names)} sheets, {len(text)} characters")
            return text
        except Exception as e:
            logger.error(f"Error extracting Excel: {e}")
            return ""
    
    @staticmethod
    def extract_text_from_csv(file_content):
        """Extract text from CSV file"""
        try:
            import pandas as pd
            df = pd.read_csv(BytesIO(file_content))
            text = "CSV Data:\n\n"
            text += df.to_string(index=False)
            logger.info(f"CSV extracted: {len(df)} rows, {len(text)} characters")
            return text
        except Exception as e:
            logger.error(f"Error extracting CSV: {e}")
            return ""
    
    @staticmethod
    def extract_text_from_pptx(file_content):
        """Extract text from PowerPoint file"""
        try:
            from pptx import Presentation
            prs = Presentation(BytesIO(file_content))
            text = ""
            
            for slide_num, slide in enumerate(prs.slides, 1):
                text += f"\n=== SLIDE {slide_num} ===\n"
                
                for shape in slide.shapes:
                    if hasattr(shape, "text") and shape.text.strip():
                        text += shape.text + "\n"
                
                for shape in slide.shapes:
                    if shape.has_table:
                        table = shape.table
                        for row in table.rows:
                            row_text = []
                            for cell in row.cells:
                                if cell.text.strip():
                                    row_text.append(cell.text.strip())
                            if row_text:
                                text += " | ".join(row_text) + "\n"
            
            logger.info(f"PPTX extracted: {len(prs.slides)} slides, {len(text)} characters")
            return text
        except Exception as e:
            logger.error(f"Error extracting PPTX: {e}")
            return ""
    
    @classmethod
    def extract_text(cls, file_content, filename):
        """Extract text from file based on extension"""
        file_extension = filename.rsplit('.', 1)[1].lower()
        
        if file_extension == 'pdf':
            return cls.extract_text_from_pdf(file_content)
        elif file_extension == 'docx':
            return cls.extract_text_from_docx(file_content)
        elif file_extension in ['xlsx', 'xls']:
            return cls.extract_text_from_excel(file_content, filename)
        elif file_extension == 'csv':
            return cls.extract_text_from_csv(file_content)
        elif file_extension in ['pptx', 'ppt']:
            return cls.extract_text_from_pptx(file_content)
        else:
            return ""

class EmbeddingService:
    """Embedding service using SAP AI Hub"""
    
    @staticmethod
    def get_embedding(text):
        """Get embedding for text"""
        if EMBEDDINGS_AVAILABLE:
            try:
                response = embeddings.create(model_name=EMBEDDING_MODEL_NAME, input=text)
                return response.data[0].embedding
            except Exception as e:
                logger.error(f"Error with SAP embeddings: {e}")
                return EmbeddingService._create_fallback_embedding(text)
        else:
            return EmbeddingService._create_fallback_embedding(text)
    
    @staticmethod
    def get_embeddings(texts):
        """Generate embeddings for multiple texts"""
        embeddings_list = []
        logger.info(f"Generating embeddings for {len(texts)} chunks")
        
        for i, text in enumerate(texts):
            embedding = EmbeddingService.get_embedding(text[:8000])
            embeddings_list.append(embedding)
            if i % 10 == 0:
                logger.info(f"Generated embedding {i+1}/{len(texts)}")
        
        return embeddings_list
    
    @staticmethod
    def _create_fallback_embedding(text):
        """Create fallback embedding using text analysis"""
        import hashlib
        import re
        from collections import Counter
        
        embedding = [0.0] * 1536
        
        # Text hash for consistency
        text_hash = hashlib.sha256(text.encode()).hexdigest()
        for i in range(min(256, len(text_hash))):
            embedding[i] = int(text_hash[i], 16) / 15.0
        
        # Word features
        words = re.findall(r'\b\w+\b', text.lower())
        word_freq = Counter(words)
        
        for i, (word, freq) in enumerate(word_freq.most_common(256)):
            if i + 256 < 1536:
                embedding[256 + i] = freq / max(len(words), 1)
        
        # Text statistics
        if len(text) > 0:
            embedding[512] = min(len(text) / 1000.0, 1.0)
            embedding[513] = min(len(words) / 100.0, 1.0)
            embedding[514] = text.count('.') / len(text)
            embedding[515] = text.count(',') / len(text)
        
        # Normalize
        norm = sum(x * x for x in embedding) ** 0.5
        if norm > 0:
            embedding = [x / norm for x in embedding]
        
        return embedding

class HANAVectorDB:
    """HANA vector database"""
    
    def __init__(self):
        self.connection = None
        self.table_name = TABLE_NAME
        
    def connect(self):
        """Connect to HANA database"""
        try:
            if HANA_AVAILABLE:
                try:
                    self.connection = ConnectionContext(
                        address=os.getenv('HANA_ADDRESS'),
                        port=int(os.getenv('HANA_PORT', 443)),
                        user=os.getenv('HANA_USER'),
                        password=os.getenv('HANA_PASSWORD'),
                        encrypt=os.getenv('HANA_ENCRYPT', 'True').lower() == 'true'
                    )
                    logger.info("Connected to HANA using hana_ml")
                    return True
                except:
                    # Fallback to hdbcli
                    from hdbcli import dbapi
                    self.connection = dbapi.connect(
                        address=os.getenv('HANA_ADDRESS'),
                        port=int(os.getenv('HANA_PORT', 443)),
                        user=os.getenv('HANA_USER'),
                        password=os.getenv('HANA_PASSWORD'),
                        encrypt=os.getenv('HANA_ENCRYPT', 'True').lower() == 'true'
                    )
                    logger.info("Connected to HANA using hdbcli")
                    return True
            return False
        except Exception as e:
            logger.error(f"Failed to connect to HANA: {e}")
            return False
    
    def create_table_once(self):
        """Create table only once if it doesn't exist"""
        try:
            if hasattr(self.connection, 'cursor'):
                cursor = self.connection.cursor()
            else:
                cursor = self.connection.connection.cursor()
            
            # Check if table exists
            try:
                cursor.execute(f"SELECT COUNT(*) FROM {self.table_name} WHERE 1=0")
                logger.info(f"Table {self.table_name} already exists")
                cursor.close()
                return True
            except:
                # Table doesn't exist, create it
                logger.info(f"Creating table {self.table_name}")
                cursor.execute(f"""
                    CREATE TABLE {self.table_name} (
                        ID NVARCHAR(36) PRIMARY KEY,
                        TAG NVARCHAR(255),
                        TYPE NVARCHAR(100),
                        FILENAME NVARCHAR(255),
                        CHUNK_TEXT NCLOB,
                        CHUNK_INDEX INTEGER,
                        VECTOR_STR NCLOB,
                        VECTOR REAL_VECTOR(1536),
                        CREATED_AT TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                if hasattr(self.connection, 'commit'):
                    self.connection.commit()
                else:
                    self.connection.connection.commit()
                
                logger.info(f"Table {self.table_name} created successfully")
                cursor.close()
                return True
            
        except Exception as e:
            logger.error(f"Error creating table: {e}")
            return False
    
    def store_document_chunks(self, filename, text_chunks, embeddings_list):
        """Store document chunks with embeddings"""
        try:
            if not self.create_table_once():
                return False
            
            current_date = datetime.now().strftime("%Y%m%d")
            tag = f"TIRE_DISCOUNTS_{current_date}"
            doc_type = "TIRE_DOCUMENT"
            
            if hasattr(self.connection, 'cursor'):
                cursor = self.connection.cursor()
            else:
                cursor = self.connection.connection.cursor()
            
            stored_chunks = 0
            for i, (chunk, embedding) in enumerate(zip(text_chunks, embeddings_list)):
                chunk_id = str(uuid.uuid4())
                
                # Clean chunk text
                cleaned_chunk = chunk.replace('\n', ' ').replace('\r', ' ')
                
                sql = f"""INSERT INTO {self.table_name} 
                         (ID, TAG, TYPE, FILENAME, CHUNK_TEXT, CHUNK_INDEX, VECTOR_STR, VECTOR) 
                         VALUES (?, ?, ?, ?, ?, ?, ?, TO_REAL_VECTOR(?))"""
                
                params = (
                    chunk_id,
                    tag,
                    doc_type,
                    filename,
                    cleaned_chunk,
                    i,
                    str(embedding),
                    str(embedding)
                )
                
                cursor.execute(sql, params)
                stored_chunks += 1
            
            if hasattr(self.connection, 'commit'):
                self.connection.commit()
            else:
                self.connection.connection.commit()
            
            cursor.close()
            logger.info(f"Stored {stored_chunks} chunks for {filename} in {self.table_name}")
            return True
            
        except Exception as e:
            logger.error(f"Error storing document chunks: {e}")
            return False
    
    def search_similar_chunks(self, query, top_k=3):
        """Search similar chunks using vector similarity"""
        try:
            query_embedding = EmbeddingService.get_embedding(query)
            
            if hasattr(self.connection, 'sql'):
                # Using hana_ml
                sql = f"""
                SELECT TOP {top_k} FILENAME, CHUNK_TEXT, 
                       COSINE_SIMILARITY(VECTOR, TO_REAL_VECTOR('{query_embedding}')) as SIMILARITY
                FROM {self.table_name} 
                WHERE COSINE_SIMILARITY(VECTOR, TO_REAL_VECTOR('{query_embedding}')) > 0.1
                ORDER BY SIMILARITY DESC
                """
                try:
                    hdf = self.connection.sql(sql)
                    df_results = hdf.collect()
                    
                    similar_chunks = []
                    for _, row in df_results.iterrows():
                        similar_chunks.append({
                            'filename': row['FILENAME'],
                            'text': row['CHUNK_TEXT'][:1000],
                            'similarity': float(row['SIMILARITY'])
                        })
                except Exception as e:
                    logger.error(f"Error with hana_ml query: {e}")
                    # Fallback to cursor
                    cursor = self.connection.connection.cursor()
                    sql = f"""
                    SELECT TOP {top_k} FILENAME, CHUNK_TEXT, 
                           COSINE_SIMILARITY(VECTOR, TO_REAL_VECTOR(?)) as SIMILARITY
                    FROM {self.table_name} 
                    WHERE COSINE_SIMILARITY(VECTOR, TO_REAL_VECTOR(?)) > 0.1
                    ORDER BY SIMILARITY DESC
                    """
                    cursor.execute(sql, (str(query_embedding), str(query_embedding)))
                    results = cursor.fetchall()
                    
                    similar_chunks = []
                    for row in results:
                        similar_chunks.append({
                            'filename': row[0],
                            'text': row[1][:1000],
                            'similarity': float(row[2])
                        })
                    cursor.close()
            else:
                # Using hdbcli
                cursor = self.connection.cursor()
                sql = f"""
                SELECT TOP {top_k} FILENAME, CHUNK_TEXT, 
                       COSINE_SIMILARITY(VECTOR, TO_REAL_VECTOR(?)) as SIMILARITY
                FROM {self.table_name} 
                WHERE COSINE_SIMILARITY(VECTOR, TO_REAL_VECTOR(?)) > 0.1
                ORDER BY SIMILARITY DESC
                """
                cursor.execute(sql, (str(query_embedding), str(query_embedding)))
                results = cursor.fetchall()
                
                similar_chunks = []
                for row in results:
                    similar_chunks.append({
                        'filename': row[0],
                        'text': row[1][:1000],
                        'similarity': float(row[2])
                    })
                
                cursor.close()
            
            logger.info(f"Found {len(similar_chunks)} similar chunks")
            return similar_chunks
            
        except Exception as e:
            logger.error(f"Error searching similar chunks: {e}")
            return []
    
    def get_database_stats(self):
        """Get database statistics"""
        try:
            if hasattr(self.connection, 'cursor'):
                cursor = self.connection.cursor()
            else:
                cursor = self.connection.connection.cursor()
            
            cursor.execute(f"SELECT COUNT(*) FROM {self.table_name}")
            total_chunks = cursor.fetchone()[0]
            
            cursor.execute(f"SELECT COUNT(DISTINCT FILENAME) FROM {self.table_name}")
            unique_files = cursor.fetchone()[0]
            
            cursor.execute(f"""
                SELECT FILENAME, COUNT(*) as CHUNKS, MAX(CREATED_AT) as LAST_UPDATED
                FROM {self.table_name} 
                GROUP BY FILENAME 
                ORDER BY LAST_UPDATED DESC
            """)
            
            files_info = []
            for row in cursor.fetchall():
                files_info.append({
                    'filename': row[0],
                    'chunks': row[1],
                    'last_updated': str(row[2]) if row[2] else 'Unknown'
                })
            
            cursor.close()
            
            return {
                'total_chunks': total_chunks,
                'unique_files': unique_files,
                'files_info': files_info
            }
            
        except Exception as e:
            logger.error(f"Error getting statistics: {e}")
            return None
    
    def clear_all_data(self):
        """Delete all data from table"""
        try:
            if hasattr(self.connection, 'cursor'):
                cursor = self.connection.cursor()
            else:
                cursor = self.connection.connection.cursor()
            
            # Get number of records before deletion
            cursor.execute(f"SELECT COUNT(*) FROM {self.table_name}")
            count_before = cursor.fetchone()[0]
            
            # Delete all records
            cursor.execute(f"DELETE FROM {self.table_name}")
            
            if hasattr(self.connection, 'commit'):
                self.connection.commit()
            else:
                self.connection.connection.commit()
            
            cursor.close()
            
            logger.info(f"Deleted {count_before} records from table {self.table_name}")
            return True
            
        except Exception as e:
            logger.error(f"Error deleting data: {e}")
            return False
    
    def close(self):
        """Close database connection"""
        if self.connection:
            if hasattr(self.connection, 'close'):
                self.connection.close()
            else:
                self.connection.connection.close()

class RAGService:
    """Main RAG service for Tire Discounts"""
    
    def __init__(self):
        self.vector_db = HANAVectorDB()
    
    @staticmethod
    def chunk_text(text, chunk_size=1000, overlap=100):
        """Split text into chunks with overlap"""
        if not text.strip():
            return []
        
        chunks = []
        start = 0
        while start < len(text):
            end = start + chunk_size
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            start += chunk_size - overlap
            if start >= len(text):
                break
        
        logger.info(f"Text divided into {len(chunks)} chunks")
        return chunks
    
    def process_document(self, filename, file_content):
        """Process document: extract text, split, store embeddings + save file to local storage"""
        try:
            # Extract text
            text = DocumentProcessor.extract_text(file_content, filename)
            if not text.strip():
                return False, "Could not extract text from document"
            
            # Split into chunks
            chunks = self.chunk_text(text)
            if not chunks:
                return False, "Document could not be split into chunks"
            
            # Generate embeddings
            embeddings_list = EmbeddingService.get_embeddings(chunks)
            
            # Connect to database and store
            if not self.vector_db.connect():
                return False, "Failed to connect to HANA database"
            
            success = self.vector_db.store_document_chunks(filename, chunks, embeddings_list)
            
            if success:
                # Save to local storage
                storage_location = None
                try:
                    storage_dir = Path(DOCUMENT_STORAGE_DIR)
                    storage_dir.mkdir(exist_ok=True)
                    file_path = storage_dir / filename
                    
                    with open(file_path, 'wb') as f:
                        f.write(file_content)
                    
                    storage_location = "Local storage"
                    logger.info(f"Document saved to local storage: {file_path}")
                except Exception as e:
                    logger.warning(f"Could not save document: {e}")
                
                message = f"Document processed successfully: {len(chunks)} chunks stored in {TABLE_NAME}"
                if storage_location:
                    message += f" (File saved to {storage_location})"
                
                return True, message
            else:
                return False, "Failed to store document in database"
                
        except Exception as e:
            logger.error(f"Error processing document: {e}")
            return False, f"Error processing document: {str(e)}"
        finally:
            self.vector_db.close()
    
    def answer_question(self, question, history=None):
        """Answer question using RAG with conversation history and include download links from local storage"""
        try:
            # Connect to database
            if not self.vector_db.connect():
                return "Failed to connect to database", []
            
            # Search similar chunks
            similar_chunks = self.vector_db.search_similar_chunks(question, top_k=3)
            
            if not similar_chunks:
                return "I couldn't find relevant information in the loaded documents.", []
            
            # Create context from all similar chunks across all documents
            context = "=== RELEVANT INFORMATION FROM SHOP KNOWLEDGE BASE ===\n\n"
            
            # Group chunks by document for better organization
            docs_dict = {}
            for chunk in similar_chunks:
                filename = chunk['filename']
                if filename not in docs_dict:
                    docs_dict[filename] = []
                docs_dict[filename].append(chunk['text'])
            
            # Build context with all documents
            for filename, texts in docs_dict.items():
                context += f"--- From Document: {filename} ---\n"
                for i, text in enumerate(texts, 1):
                    context += f"\nSection {i}:\n{text}\n"
                context += "\n"
            
            context += "=== END OF KNOWLEDGE BASE INFORMATION ===\n"
            
            # Generate response using LLM
            if ORCHESTRATION_AVAILABLE:
                system_message = SystemMessage(
                    content="""You are an AI assistant specialized in answering "how to" questions about the SHOP application. Your purpose is to provide accurate, detailed guidance to store employees who use SHOP for special orders, returns, and inventory management.

RESPONSE FORMAT:
Structure your responses naturally with these elements:

1. Start with 1-2 sentences mentioning the relevant documents from our knowledge base
2. Present 3-4 concise, actionable bullet points that directly answer the question
3. End with "📚 See the following documents for more details:" followed by the document names

EXAMPLE:
According to our SHOP FAQ and Special Orders guide, here's how to create a special order:

• Navigate to SHOP → Special Orders → Create New Order
• Enter customer information and select the required tires or products
• Verify inventory availability and select the fulfillment method (BOPIS, delivery, etc.)
• Submit the order and provide the customer with the order confirmation number

📚 See the following documents for more details: "Using SHOP for Special Orders", "SHOP FAQ"

IMPORTANT GUIDELINES:
- Base all responses exclusively on the SHOP knowledge base documents provided
- Consider the conversation history when answering - provide context-aware responses
- Keep bullet points concise (1-2 lines each) and action-oriented
- Use natural language - avoid rigid formatting words like "CONTEXT" or "KEY POINTS"
- If you need to reference a previous topic, do so naturally
- When you cannot answer based on the knowledge base, clearly state this and suggest contacting the Help Desk
- Never guess or make up information

QUALITY:
- 100% accurate according to the knowledge base
- 3-4 focused bullet points maximum
- Clear, jargon-free language
- Natural, conversational tone
- Specific, actionable steps"""
                )
                
                # Build messages including history
                messages = [system_message]
                
                # Add conversation history if provided
                if history:
                    for msg in history[-6:]:  # Last 3 exchanges (6 messages)
                        if msg['role'] == 'user':
                            messages.append(UserMessage(content=msg['content']))
                        elif msg['role'] == 'assistant':
                            messages.append(SystemMessage(content=msg['content']))
                
                # Add current question with context
                user_message = UserMessage(
                    content=f"Knowledge base information:\n{context}\n\n"
                           f"Current question: {question}\n\n"
                           f"Please provide an answer based on the knowledge base."
                )
                messages.append(user_message)
                
                llm = LLM(name="gpt-5", version="latest")
                template = Template(messages=messages)
                config = OrchestrationConfig(template=template, llm=llm)
                orchestration_service = OrchestrationService(config=config)
                
                result = orchestration_service.run(template_values=[])
                answer = result.orchestration_result.choices[0].message.content.strip()
            else:
                answer = f"Based on the Tire Discounts information, here's what I found:\n\n{context[:500]}..."
            
            # Prepare sources with download links from local storage
            sources = []
            for chunk in similar_chunks:
                filename = chunk['filename']
                download_path = None
                
                # Check local storage
                local_file = Path(DOCUMENT_STORAGE_DIR) / filename
                if local_file.exists():
                    download_path = f"documents/{filename}"
                
                sources.append({
                    'filename': filename,
                    'similarity': round(chunk['similarity'], 3),
                    'text_preview': chunk['text'][:200] + "..." if len(chunk['text']) > 200 else chunk['text'],
                    'download_path': download_path
                })
            
            return answer, sources
            
        except Exception as e:
            logger.error(f"Error answering question: {e}")
            return f"Error answering question: {str(e)}", []
        finally:
            self.vector_db.close()
    
    def get_stats(self):
        """Get database statistics"""
        try:
            if not self.vector_db.connect():
                return None
            
            stats = self.vector_db.get_database_stats()
            return stats
        except Exception as e:
            logger.error(f"Error getting statistics: {e}")
            return None
        finally:
            self.vector_db.close()
    
    def clear_all_documents(self):
        """Clear all documents from database"""
        try:
            if not self.vector_db.connect():
                return False, "Failed to connect to HANA database"
            
            success = self.vector_db.clear_all_data()
            
            if success:
                return True, "All documents have been deleted successfully"
            else:
                return False, "Error deleting documents"
                
        except Exception as e:
            logger.error(f"Error clearing documents: {e}")
            return False, f"Error clearing documents: {str(e)}"
        finally:
            self.vector_db.close()
