"""
Baseline Mode - Generate Research Proposal from Source Document
Takes a source document, passes it to an LLM, and generates a research proposal.
"""

import streamlit as st
import fitz  # PyMuPDF
import io
from pdf_extractor import extract_text_from_pdf_bytes
from llm_parser import LLMParser


def text_to_pdf(text: str, title: str = "Research Proposal") -> bytes:
    """
    Convert text content to PDF format using PyMuPDF.
    
    Args:
        text: Text content to convert
        title: Title for the PDF document
        
    Returns:
        PDF file as bytes
    """
    # Create a new PDF document
    doc = fitz.open()
    
    # A4 size in points (595 x 842 points = 210 x 297 mm)
    page_width = 595
    page_height = 842
    margin = 50
    
    # Add first page
    page = doc.new_page(width=page_width, height=page_height)
    
    # Set up formatting
    title_fontsize = 16
    body_fontsize = 11
    line_height = 14
    y_position = margin
    
    # Add title
    try:
        page.insert_text(
            fitz.Point(margin, y_position),
            title,
            fontsize=title_fontsize,
            fontname="helv-B",  # Helvetica Bold
            color=(0, 0, 0)
        )
    except:
        # Fallback if bold font not available
        page.insert_text(
            fitz.Point(margin, y_position),
            title,
            fontsize=title_fontsize,
            fontname="helv",
            color=(0, 0, 0)
        )
    
    y_position += 30
    
    # Process text line by line
    lines = text.split('\n')
    max_line_width = page_width - 2 * margin
    chars_per_line = int(max_line_width / (body_fontsize * 0.6))  # Approximate chars per line
    
    for line in lines:
        # Check if we need a new page
        if y_position > page_height - margin - line_height:
            page = doc.new_page(width=page_width, height=page_height)
            y_position = margin
        
        if not line.strip():
            # Empty line - add spacing
            y_position += line_height
        else:
            # Wrap long lines
            if len(line) > chars_per_line:
                # Split line into chunks
                words = line.split(' ')
                current_line = ""
                
                for word in words:
                    test_line = current_line + (" " if current_line else "") + word
                    if len(test_line) > chars_per_line and current_line:
                        # Insert current line
                        if y_position > page_height - margin - line_height:
                            page = doc.new_page(width=page_width, height=page_height)
                            y_position = margin
                        
                        page.insert_text(
                            fitz.Point(margin, y_position),
                            current_line,
                            fontsize=body_fontsize,
                            fontname="helv",
                            color=(0, 0, 0)
                        )
                        y_position += line_height
                        current_line = word
                    else:
                        current_line = test_line
                
                # Insert remaining part of line
                if current_line:
                    if y_position > page_height - margin - line_height:
                        page = doc.new_page(width=page_width, height=page_height)
                        y_position = margin
                    
                    page.insert_text(
                        fitz.Point(margin, y_position),
                        current_line,
                        fontsize=body_fontsize,
                        fontname="helv",
                        color=(0, 0, 0)
                    )
                    y_position += line_height
            else:
                # Line fits on one line
                page.insert_text(
                    fitz.Point(margin, y_position),
                    line,
                    fontsize=body_fontsize,
                    fontname="helv",
                    color=(0, 0, 0)
                )
                y_position += line_height
    
    # Convert to bytes
    pdf_bytes = doc.tobytes()
    doc.close()
    
    return pdf_bytes


def render_baseline_mode():
    """Render the baseline mode for generating research proposals from documents."""
    
    st.header("📝 Baseline Mode - Research Proposal Generator")
    st.markdown("""
    Generate a research proposal directly from a source document.
    
    **How it works:**
    1. Upload a source document (PDF or text file)
    2. Select an LLM model from the dropdown
    3. The system will analyze the document and generate a comprehensive research proposal
    4. Download the proposal as a text file
    
    **Note:** The proposal will be written at a high level, using future-oriented language 
    to describe proposed concepts and approaches without detailed mathematical equations or specific numerical data.
    """)
    
    st.markdown("---")
    
    # Initialize session state
    if 'baseline_document_text' not in st.session_state:
        st.session_state.baseline_document_text = None
    if 'baseline_proposal' not in st.session_state:
        st.session_state.baseline_proposal = None
    if 'baseline_model' not in st.session_state:
        st.session_state.baseline_model = st.session_state.get('model', 'anthropic/claude-3.5-sonnet')
    
    # Sidebar settings
    with st.sidebar:
        st.header("⚙️ Baseline Mode Settings")
        
        # LLM Model selection
        baseline_model = st.selectbox(
            "Select LLM Model:",
            [
                "anthropic/claude-3.5-sonnet",
                "anthropic/claude-3-opus",
                "openai/gpt-4-turbo",
                "openai/gpt-4o",
                "openai/gpt-4",
                "google/gemini-2.0-flash-exp",
                "google/gemini-2.5-pro",
                "meta-llama/llama-3.1-70b-instruct",
                "meta-llama/llama-3.1-8b-instruct",
            ],
            index=0,
            key="baseline_model_select",
            help="Choose the LLM model to use for generating the research proposal"
        )
        st.session_state.baseline_model = baseline_model
        
        # Max characters setting
        baseline_max_chars = st.slider(
            "Max Characters to Process",
            min_value=5000,
            max_value=50000,
            value=20000,
            step=1000,
            key="baseline_max_chars",
            help="Maximum number of characters from the document to process"
        )
        
        # Language selection
        baseline_language = st.selectbox(
            "Output Language:",
            ["English", "Mandarin"],
            index=0,
            key="baseline_language_select",
            help="Choose the language for the generated proposal"
        )
    
    # Main content area
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.subheader("📄 Upload Source Document")
        
        # File uploader
        uploaded_file = st.file_uploader(
            "Choose a PDF or TXT file",
            type=['pdf', 'txt'],
            help="Upload a source document (PDF or text file) to generate a research proposal from"
        )
        
        if uploaded_file is not None:
            st.success(f"✅ File uploaded: {uploaded_file.name}")
            
            # Extract text based on file type
            if st.button("📖 Extract Text from Document", key="extract_baseline"):
                with st.spinner("Extracting text from document..."):
                    try:
                        if uploaded_file.type == "application/pdf":
                            # Extract from PDF
                            pdf_bytes = uploaded_file.read()
                            text, full_length = extract_text_from_pdf_bytes(
                                pdf_bytes,
                                section_aware=True,
                                max_chars=baseline_max_chars
                            )
                            st.session_state.baseline_document_text = text
                            st.session_state.baseline_full_text_length = full_length
                            
                            extracted_len = len(text)
                            if full_length > extracted_len:
                                st.success(f"✅ Extracted {extracted_len:,} characters (from {full_length:,} total)")
                                st.info(f"ℹ️ Text truncated to priority sections (limit: {baseline_max_chars:,} chars). Full document has {full_length:,} characters.")
                            else:
                                st.success(f"✅ Extracted {extracted_len:,} characters (full document)")
                        else:
                            # Read text file
                            text = uploaded_file.read().decode('utf-8')
                            if len(text) > baseline_max_chars:
                                text = text[:baseline_max_chars]
                                text += "\n\n[Note: Document truncated for processing]"
                            st.session_state.baseline_document_text = text
                            st.success(f"✅ Loaded {len(text):,} characters from text file")
                        
                        # Reset proposal when new text is loaded
                        st.session_state.baseline_proposal = None
                        
                        # Show preview
                        with st.expander("📖 Document Preview (first 1000 characters)"):
                            preview_text = st.session_state.baseline_document_text[:1000]
                            if len(st.session_state.baseline_document_text) > 1000:
                                preview_text += "..."
                            st.text(preview_text)
                    
                    except Exception as e:
                        st.error(f"❌ Error extracting text: {str(e)}")
                        import traceback
                        with st.expander("🐛 Error Details"):
                            st.code(traceback.format_exc())
        
        # Show current document status
        if st.session_state.baseline_document_text:
            doc_len = len(st.session_state.baseline_document_text)
            st.info(f"📊 Document loaded: {doc_len:,} characters")
        else:
            st.info("👆 Upload a PDF or TXT file and extract text to begin")
    
    with col2:
        st.subheader("🚀 Generate Research Proposal")
        
        if not st.session_state.baseline_document_text:
            st.warning("⚠️ Please upload and extract text from a document first")
        else:
            st.markdown(f"""
            <div class="info-box">
            <strong>Ready to Generate Proposal</strong><br>
            Document length: {len(st.session_state.baseline_document_text):,} characters<br>
            Model: {baseline_model}<br>
            Output Language: {baseline_language}<br>
            Max Characters: {baseline_max_chars:,}
            </div>
            """, unsafe_allow_html=True)
            
            if st.button("🚀 Generate Research Proposal", key="generate_baseline_proposal"):
                with st.spinner(f"🧠 Generating research proposal with {baseline_model}... This may take 2-3 minutes..."):
                    try:
                        # Initialize parser with selected model
                        parser = LLMParser(model=baseline_model)
                        
                        # Generate proposal
                        proposal = parser.generate_research_proposal_from_document(
                            st.session_state.baseline_document_text,
                            output_language=baseline_language,
                            max_chars=baseline_max_chars
                        )
                        
                        st.session_state.baseline_proposal = proposal
                        st.success("✅ Research proposal generated successfully!")
                        
                    except Exception as e:
                        st.error(f"❌ Error generating proposal: {str(e)}")
                        import traceback
                        with st.expander("🐛 Error Details"):
                            st.code(traceback.format_exc())
    
    # Display generated proposal
    if st.session_state.baseline_proposal:
        st.markdown("---")
        st.subheader("📝 Generated Research Proposal")
        
        proposal_text = st.session_state.baseline_proposal.get("summary_text", "")
        token_usage = st.session_state.baseline_proposal.get("_token_usage", {})
        
        # Display proposal
        st.markdown("### Proposal Content:")
        st.markdown(proposal_text)
        
        # Token usage
        if token_usage:
            with st.expander("🔢 Token Usage"):
                col_t1, col_t2, col_t3 = st.columns(3)
                col_t1.metric("📝 Prompt Tokens", f"{token_usage.get('prompt_tokens', 0):,}")
                col_t2.metric("💬 Completion Tokens", f"{token_usage.get('completion_tokens', 0):,}")
                col_t3.metric("🔢 Total Tokens", f"{token_usage.get('total_tokens', 0):,}")
        
        # Download section
        st.markdown("---")
        st.subheader("💾 Download Proposal")
        
        # Create download buttons in columns
        col_d1, col_d2, col_d3 = st.columns(3)
        
        with col_d1:
            # Download as PDF
            try:
                pdf_bytes = text_to_pdf(proposal_text, title="Research Proposal")
                st.download_button(
                    label="📥 Download as PDF (.pdf)",
                    data=pdf_bytes,
                    file_name="research_proposal.pdf",
                    mime="application/pdf",
                    key="download_baseline_pdf"
                )
            except Exception as e:
                st.error(f"Error generating PDF: {str(e)}")
        
        with col_d2:
            # Download as Text
            st.download_button(
                label="📥 Download as Text (.txt)",
                data=proposal_text,
                file_name="research_proposal.txt",
                mime="text/plain",
                key="download_baseline_txt"
            )
        
        with col_d3:
            # Download as Markdown
            st.download_button(
                label="📥 Download as Markdown (.md)",
                data=proposal_text,
                file_name="research_proposal.md",
                mime="text/markdown",
                key="download_baseline_md"
            )
