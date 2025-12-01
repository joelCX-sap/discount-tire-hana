#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import streamlit as st
import logging
import os
from rag_dm import RAGService

# Configure page
st.set_page_config(
    page_title="Tire Discounts - RAG Chatbot",
    page_icon="🚗",
    layout="wide"
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize RAG service
@st.cache_resource
def initialize_rag_service():
    """Initialize RAG service (only once)"""
    return RAGService()

def main():
    """Main application function"""
    
    # Title and description
    st.title("🚗 Tire Discounts - Knowledge Base")
    st.markdown("""
    ### Intelligent Document Query System
    
    **Features:**
    - **Upload documents** (PDF, DOCX, XLSX, CSV, PPTX)
    - **Vectorize and store** in HANA database
    - **Ask questions** using the intelligent chatbot
    - **Table name:** `RAG_TIRES` (created automatically)
    """)
    
    # Initialize service
    rag_service = initialize_rag_service()
    
    # Sidebar for database management
    with st.sidebar:
        st.header("📊 Database Status")
        
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("🔄 Refresh Stats"):
                with st.spinner("Getting statistics..."):
                    stats = rag_service.get_stats()
                    if stats:
                        st.session_state.stats = stats
                    else:
                        st.error("Could not get statistics")
        
        with col2:
            if st.button("🗑️ Clear Files", type="secondary"):
                st.session_state.show_clear_confirmation = True
        
        # Confirmation dialog for clearing files
        if 'show_clear_confirmation' in st.session_state and st.session_state.show_clear_confirmation:
            st.warning("⚠️ **Are you sure you want to delete all documents?**")
            st.markdown("This action will permanently delete all files and data from the database.")
            
            col_confirm1, col_confirm2, col_confirm3 = st.columns([1, 1, 2])
            
            with col_confirm1:
                if st.button("✅ Yes, delete all", type="primary"):
                    with st.spinner("Deleting all documents..."):
                        success, message = rag_service.clear_all_documents()
                        
                        if success:
                            st.success(f"✅ {message}")
                            if 'stats' in st.session_state:
                                del st.session_state.stats
                            if 'chat_history' in st.session_state:
                                st.session_state.chat_history = []
                        else:
                            st.error(f"❌ Error: {message}")
                    
                    st.session_state.show_clear_confirmation = False
                    st.rerun()
            
            with col_confirm2:
                if st.button("❌ Cancel"):
                    st.session_state.show_clear_confirmation = False
                    st.rerun()
        
        # Display statistics if available
        if 'stats' in st.session_state and st.session_state.stats:
            stats = st.session_state.stats
            st.metric("Total Chunks", stats['total_chunks'])
            st.metric("Unique Files", stats['unique_files'])
            
            if stats['files_info']:
                st.subheader("📄 Loaded Files")
                for file_info in stats['files_info'][:5]:
                    st.text(f"• {file_info['filename']}")
                    st.caption(f"{file_info['chunks']} chunks")
        
        # Show available documents for download
        st.markdown("---")
        st.subheader("📥 Available Documents")
        
        documents_dir = "documents"
        if os.path.exists(documents_dir):
            doc_files = [f for f in os.listdir(documents_dir) if f.endswith(('.pdf', '.docx', '.xlsx', '.csv', '.pptx'))]
            
            if doc_files:
                st.caption(f"{len(doc_files)} document(s) available for download")
                
                for doc_file in sorted(doc_files)[:10]:  # Show max 10
                    file_path = os.path.join(documents_dir, doc_file)
                    
                    # Get file size
                    file_size = os.path.getsize(file_path)
                    size_kb = file_size / 1024
                    
                    col_doc1, col_doc2 = st.columns([3, 1])
                    
                    with col_doc1:
                        st.text(f"📄 {doc_file}")
                        st.caption(f"{size_kb:.1f} KB")
                    
                    with col_doc2:
                        with open(file_path, 'rb') as f:
                            file_data = f.read()
                        st.download_button(
                            label="⬇️",
                            data=file_data,
                            file_name=doc_file,
                            mime='application/octet-stream',
                            key=f"sidebar_download_{doc_file}",
                            use_container_width=True
                        )
            else:
                st.caption("No documents available yet")
        else:
            st.caption("No documents folder found")
    
    # Main tabs
    tab1, tab2 = st.tabs(["📄 Upload Documents", "💬 Chatbot"])
    
    # Tab 1: Upload documents
    with tab1:
        st.header("📄 Upload and Process Documents")
        
        # File uploader
        uploaded_file = st.file_uploader(
            "Select a document to process",
            type=['pdf', 'docx', 'xlsx', 'xls', 'csv', 'pptx', 'ppt'],
            help="Supported formats: PDF, Word, Excel, CSV, PowerPoint"
        )
        
        if uploaded_file is not None:
            # Show file information
            st.info(f"**File:** {uploaded_file.name} ({uploaded_file.size:,} bytes)")
            
            # Process button
            if st.button("🚀 Process and Store Document", type="primary"):
                with st.spinner(f"Processing {uploaded_file.name}..."):
                    try:
                        # Read file content
                        file_content = uploaded_file.read()
                        
                        # Process document
                        success, message = rag_service.process_document(uploaded_file.name, file_content)
                        
                        if success:
                            st.success(f"✅ {message}")
                            
                            # Automatically update statistics
                            stats = rag_service.get_stats()
                            if stats:
                                st.session_state.stats = stats
                            
                            # Show progress
                            st.balloons()
                        else:
                            st.error(f"❌ Error: {message}")
                            
                    except Exception as e:
                        st.error(f"❌ Error processing file: {str(e)}")
                        logger.error(f"Error in UI processing file: {e}")
        
        # Additional information
        with st.expander("ℹ️ Processing Information"):
            st.markdown("""
            **What does processing do?**
            
            1. **Text extraction:** All text is extracted from the document
            2. **Split into chunks:** Text is divided into fragments of ~1000 characters
            3. **Generate embeddings:** Each chunk is converted to a vector using SAP AI Hub
            4. **Storage:** Vectors are saved in the `RAG_TIRES` table in HANA
            5. **Indexing:** A vector index is created for fast searches
            
            **Note:** The table is created automatically the first time.
            """)
    
    # Tab 2: Chatbot
    with tab2:
        st.header("💬 Query Chatbot")
        
        # Check if there is data
        if 'stats' not in st.session_state:
            stats = rag_service.get_stats()
            if stats:
                st.session_state.stats = stats
        
        if 'stats' in st.session_state and st.session_state.stats and st.session_state.stats['total_chunks'] > 0:
            # Initialize chat history
            if 'chat_history' not in st.session_state:
                st.session_state.chat_history = []
            
            # Display chat history
            chat_container = st.container()
            with chat_container:
                for i, (question, answer, sources) in enumerate(st.session_state.chat_history):
                    # User question
                    with st.chat_message("user"):
                        st.write(question)
                    
                    # Assistant response
                    with st.chat_message("assistant"):
                        st.write(answer)
                        
                        # Show sources if available
                        if sources:
                            with st.expander(f"📚 Sources used ({len(sources)})"):
                                for j, source in enumerate(sources):
                                    st.markdown(f"""
                                    **Document {j+1}:** `{source['filename']}`
                                    
                                    **Similarity:** {source['similarity']:.3f}
                                    
                                    **Text:**
                                    > {source['text_preview']}
                                    """)
                                    
                                    # Show download link if available
                                    if source.get('download_path'):
                                        file_path = source['download_path']
                                        if os.path.exists(file_path):
                                            with open(file_path, 'rb') as f:
                                                file_data = f.read()
                                            st.download_button(
                                                label=f"📥 Download {source['filename']}",
                                                data=file_data,
                                                file_name=source['filename'],
                                                mime='application/octet-stream',
                                                key=f"download_{i}_{j}"
                                            )
            
            # Input for new question
            st.markdown("---")
            question = st.chat_input("Ask your question about the documents...")
            
            if question:
                # Add user question to history
                with st.chat_message("user"):
                    st.write(question)
                
                # Process question
                with st.chat_message("assistant"):
                    with st.spinner("Searching for relevant information..."):
                        try:
                            answer, sources = rag_service.answer_question(question)
                            
                            # Show answer
                            st.write(answer)
                            
                            # Show sources if available
                            if sources:
                                with st.expander(f"📚 Sources used ({len(sources)})"):
                                    for j, source in enumerate(sources):
                                        st.markdown(f"""
                                        **Document {j+1}:** `{source['filename']}`
                                        
                                        **Similarity:** {source['similarity']:.3f}
                                        
                                        **Text:**
                                        > {source['text_preview']}
                                        """)
                                        
                                        # Show download link if available
                                        if source.get('download_path'):
                                            file_path = source['download_path']
                                            if os.path.exists(file_path):
                                                with open(file_path, 'rb') as f:
                                                    file_data = f.read()
                                                st.download_button(
                                                    label=f"📥 Download {source['filename']}",
                                                    data=file_data,
                                                    file_name=source['filename'],
                                                    mime='application/octet-stream',
                                                    key=f"download_new_{j}"
                                                )
                            
                            # Add to history
                            # Add to history
                            st.session_state.chat_history.append((question, answer, sources))
                            
                        except Exception as e:
                            error_msg = f"Error processing question: {str(e)}"
                            st.error(error_msg)
                            logger.error(f"Error in chatbot: {e}")
            
            # Button to clear history
            if st.session_state.chat_history:
                st.markdown("---")
                if st.button("🗑️ Clear Chat History"):
                    st.session_state.chat_history = []
                    st.rerun()
        
        else:
            # No data loaded
            st.warning("⚠️ No documents processed in the database.")
            st.info("Please go to the **Upload Documents** tab and process some files first.")
            
            # Sample questions
            st.subheader("💡 Example questions you can ask:")
            st.markdown("""
            - What are the tire discount policies?
            - How do I apply for a tire warranty?
            - What are the available tire brands?
            - What is the return policy for tires?
            - How do I schedule a tire installation appointment?
            - What are the tire maintenance recommendations?
            """)

if __name__ == "__main__":
    main()
