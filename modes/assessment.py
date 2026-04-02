"""
Render Assessment Mode
Takes assessment criteria and a document, then uses LLM to assess the document.
"""

import os
import json
import tempfile

import streamlit as st

from pdf_extractor import extract_text_from_pdf_bytes
from llm_parser import LLMParser

# Optional DOCX support
try:
    import docx2txt  # type: ignore
    DOCX_SUPPORT = "docx2txt"
except Exception:
    try:
        from docx import Document  # type: ignore
        DOCX_SUPPORT = "python-docx"
    except Exception:
        DOCX_SUPPORT = None


def extract_text_from_docx_bytes(docx_bytes: bytes) -> str:
    """
    Extract text from DOCX file bytes.

    Uses docx2txt if available, otherwise python-docx.
    """
    if not DOCX_SUPPORT:
        raise ImportError(
            "DOCX support not available. Please install 'python-docx' or 'docx2txt'."
        )

    # Write bytes to a temporary file for the libraries to read
    with tempfile.NamedTemporaryFile(delete=False, suffix=".docx") as tmp_file:
        tmp_file.write(docx_bytes)
        tmp_path = tmp_file.name

    try:
        if DOCX_SUPPORT == "docx2txt":
            text = docx2txt.process(tmp_path)
        else:
            doc = Document(tmp_path)
            text = "\n".join(paragraph.text for paragraph in doc.paragraphs)
    finally:
        try:
            os.unlink(tmp_path)
        except Exception:
            pass

    return text


def render_assessment_mode():
    """Render the Assessment Mode UI."""
    st.header("📋 Assessment Mode")
    st.markdown(
        """
        Assess a generated proposal against a source engineering document using AI.

        **Workflow:**
        1. Upload the **SOURCE DOCUMENT** (PDF or DOCX)
        2. Paste the **GENERATED PROPOSAL** (and optionally an alternative proposal)
        3. Optionally edit the evaluation prompt/criteria in the text box
        4. Run the LLM-based assessment
        5. View the structured report and download it as text/markdown/JSON
        """
    )

    # Session state for this mode
    if "assessment_criteria" not in st.session_state:
        # Default criteria/prompt template
        st.session_state.assessment_criteria = (
            "You are given:\n\n"
            "a SOURCE DOCUMENT\n\n"
            "a GENERATED RESEARCH PROPOSAL\n\n"
            "Your task is to evaluate the proposal according to three criteria.\n\n"
            "SOURCE DOCUMENT\n\n"
            "{source_document}\n\n"
            "GENERATED PROPOSAL\n\n"
            "{generated_proposal}\n\n"
            "Evaluation Criteria\n\n"
            "Evaluate the proposal using the following three dimensions.\n\n"
            "For each dimension:\n\n"
            "Give a score from 1–10\n\n"
            "Provide a clear explanation\n\n"
            "Cite specific evidence from the proposal and the source document\n\n"
            "1. Correctness (Grounded Coherence)\n\n"
            "Determine whether the proposal accurately reflects the factual content and technical reasoning of the source document.\n\n"
            "Consider:\n\n"
            "Does the proposal correctly identify the engineering problem?\n\n"
            "Are the methods and models described correctly?\n\n"
            "Are the assumptions and conclusions consistent with the source?\n\n"
            "Score guideline:\n\n"
            "9–10: Fully consistent with the source document\n\n"
            "7–8: Mostly correct with minor inaccuracies\n\n"
            "5–6: Noticeable distortions or misunderstandings\n\n"
            "1–4: Major misinterpretation of the document\n\n"
            "2. Hallucination Risk\n\n"
            "Determine whether the proposal introduces concepts, methods, or claims not supported by the source document.\n\n"
            "Examples of hallucination include:\n\n"
            "introducing methods not mentioned in the document\n\n"
            "adding experimental results not present\n\n"
            "inventing models, datasets, or technologies\n\n"
            "Score guideline:\n\n"
            "9–10: No hallucinated information\n\n"
            "7–8: Minor speculative additions\n\n"
            "5–6: Several unsupported claims\n\n"
            "1–4: Significant hallucinated content\n\n"
            "3. Logic Reconstruction vs Semantic Paraphrasing\n\n"
            "Determine whether the proposal reconstructs the underlying research logic of the document or merely rephrases the text.\n\n"
            "A strong proposal should reconstruct the logical structure such as:\n\n"
            "Problem → Method → Analysis → Result\n\n"
            "Evaluation:\n\n"
            "9–10: Clearly reconstructs the research logic and reasoning\n\n"
            "7–8: Partially reconstructs the logical structure\n\n"
            "5–6: Mostly paraphrasing of the source document\n\n"
            "1–4: Pure semantic rewriting with little structural reasoning\n\n"
            "Output Format\n\n"
            "Provide your evaluation in the following structure:\n\n"
            "Correctness: X/10\n"
            "Explanation:\n\n"
            "Hallucination Risk: X/10\n"
            "Explanation:\n\n"
            "Logic Reconstruction: X/10\n"
            "Explanation:\n\n"
            "Final Assessment\n\n"
            "Overall Score: X/10\n\n"
            "Strengths:\n\n"
            "bullet points\n\n"
            "Weaknesses:\n\n"
            "bullet points\n"
        )
    if "assessment_document_text" not in st.session_state:
        st.session_state.assessment_document_text = None
    if "assessment_result" not in st.session_state:
        st.session_state.assessment_result = None
    if "assessment_document_name" not in st.session_state:
        st.session_state.assessment_document_name = None

    if "assessment_proposal_text" not in st.session_state:
        st.session_state.assessment_proposal_text = None
    if "assessment_proposal_name" not in st.session_state:
        st.session_state.assessment_proposal_name = None
    if "assessment_alt_proposal_text" not in st.session_state:
        st.session_state.assessment_alt_proposal_text = None
    if "assessment_alt_proposal_name" not in st.session_state:
        st.session_state.assessment_alt_proposal_name = None

    tab1, tab2, tab3 = st.tabs(
        ["📄 Upload Document", "✏️ Inputs & Prompt", "💾 Results & Download"]
    )

    # ==================== TAB 1: UPLOAD FILES ====================
    with tab1:
        st.subheader("📄 Upload Source Document")

        st.markdown("#### SOURCE DOCUMENT (PDF / DOCX / MD / TXT)")
        # Document uploader
        with st.container():
            document_file = st.file_uploader(
                "Upload document",
                type=["pdf", "docx", "md", "txt"],
                key="assessment_document_uploader",
                help="Upload the document to be assessed (PDF, DOCX, MD, or TXT).",
            )

            if document_file is not None:
                try:
                    st.session_state.assessment_document_name = document_file.name

                    if document_file.name.lower().endswith(".pdf"):
                        pdf_bytes = document_file.read()
                        text, full_length = extract_text_from_pdf_bytes(
                            pdf_bytes,
                            section_aware=True,
                            max_chars=st.session_state.get("max_chars", 15000),
                        )
                        st.session_state.assessment_document_text = text
                        st.success(f"✅ PDF loaded: {document_file.name}")
                        st.info(
                            f"📊 Extracted {len(text):,} characters "
                            f"(from {full_length:,} total)"
                        )
                    elif document_file.name.lower().endswith((".docx",)):
                        if not DOCX_SUPPORT:
                            st.error(
                                "❌ DOCX support not available. "
                                "Install `python-docx` or `docx2txt` in your environment."
                            )
                        else:
                            docx_bytes = document_file.read()
                            text = extract_text_from_docx_bytes(docx_bytes)
                            st.session_state.assessment_document_text = text
                            st.success(f"✅ DOCX loaded: {document_file.name}")
                            st.info(f"📊 Extracted {len(text):,} characters")
                    else:  # MD or TXT file
                        text = document_file.read().decode("utf-8")
                        st.session_state.assessment_document_text = text
                        file_type = "MD" if document_file.name.lower().endswith(".md") else "TXT"
                        st.success(f"✅ {file_type} loaded: {document_file.name}")
                        st.info(f"📊 Extracted {len(text):,} characters")

                    if st.session_state.assessment_document_text:
                        with st.expander("👁️ Preview Document (first 1000 chars)"):
                            preview = st.session_state.assessment_document_text
                            st.text(
                                preview[:1000] + "..."
                                if len(preview) > 1000
                                else preview
                            )
                except Exception as e:
                    st.error(f"❌ Error reading document: {e}")
            elif st.session_state.assessment_document_text:
                st.info("✅ Document already loaded from previous upload")
                with st.expander("👁️ Preview Document (first 1000 chars)"):
                    preview = st.session_state.assessment_document_text
                    st.text(preview[:1000] + "..." if len(preview) > 1000 else preview)
            else:
                st.info("👆 Upload a PDF, DOCX, MD, or TXT file to be assessed")

        # Status summary
        st.markdown("---")
        st.subheader("📊 Document Status")
        if st.session_state.assessment_document_text:
            st.success("✅ Source document loaded")
        else:
            st.warning("⚠️ Source document not loaded")

    # ==================== TAB 2: INPUTS & PROMPT ====================
    with tab2:
        st.subheader("✏️ Proposal & Evaluation Prompt")

        if not st.session_state.assessment_document_text:
            st.warning("⚠️ Please upload a source document first (Tab: Upload Document)")
        else:
            # Proposal file uploader
            st.markdown("#### GENERATED PROPOSAL")
            proposal_file = st.file_uploader(
                "Upload the generated proposal to be evaluated",
                type=["pdf", "docx", "md", "txt"],
                key="assessment_proposal_uploader",
                help="Upload the proposal file (PDF, DOCX, MD, or TXT) that will be evaluated against the source document.",
            )

            if proposal_file is not None:
                try:
                    st.session_state.assessment_proposal_name = proposal_file.name

                    if proposal_file.name.lower().endswith(".pdf"):
                        pdf_bytes = proposal_file.read()
                        text, full_length = extract_text_from_pdf_bytes(
                            pdf_bytes,
                            section_aware=True,
                            max_chars=st.session_state.get("max_chars", 15000),
                        )
                        st.session_state.assessment_proposal_text = text
                        st.success(f"✅ Proposal PDF loaded: {proposal_file.name}")
                        st.info(
                            f"📊 Extracted {len(text):,} characters "
                            f"(from {full_length:,} total)"
                        )
                    elif proposal_file.name.lower().endswith(".docx"):
                        if not DOCX_SUPPORT:
                            st.error(
                                "❌ DOCX support not available. "
                                "Install `python-docx` or `docx2txt` in your environment."
                            )
                        else:
                            docx_bytes = proposal_file.read()
                            text = extract_text_from_docx_bytes(docx_bytes)
                            st.session_state.assessment_proposal_text = text
                            st.success(f"✅ Proposal DOCX loaded: {proposal_file.name}")
                            st.info(f"📊 Extracted {len(text):,} characters")
                    else:  # MD or TXT file
                        text = proposal_file.read().decode("utf-8")
                        st.session_state.assessment_proposal_text = text
                        file_type = "MD" if proposal_file.name.lower().endswith(".md") else "TXT"
                        st.success(f"✅ Proposal {file_type} loaded: {proposal_file.name}")
                        st.info(f"📊 Extracted {len(text):,} characters")

                    if st.session_state.assessment_proposal_text:
                        with st.expander("👁️ Preview Proposal (first 1000 chars)"):
                            preview = st.session_state.assessment_proposal_text
                            st.text(
                                preview[:1000] + "..."
                                if len(preview) > 1000
                                else preview
                            )
                except Exception as e:
                    st.error(f"❌ Error reading proposal file: {e}")
            elif st.session_state.assessment_proposal_text:
                st.info("✅ Proposal already loaded from previous upload")
                with st.expander("👁️ Preview Proposal (first 1000 chars)"):
                    preview = st.session_state.assessment_proposal_text
                    st.text(preview[:1000] + "..." if len(preview) > 1000 else preview)
            else:
                st.info("👆 Upload a PDF, DOCX, MD, or TXT file containing the generated proposal")

            # Optional alternative proposal
            st.markdown("#### (Optional) ALTERNATIVE PROPOSAL")
            alt_proposal_file = st.file_uploader(
                "Upload an alternative proposal (optional)",
                type=["pdf", "docx", "md", "txt"],
                key="assessment_alt_proposal_uploader",
                help="Optional. Upload an alternative proposal for comparison.",
            )

            if alt_proposal_file is not None:
                try:
                    st.session_state.assessment_alt_proposal_name = alt_proposal_file.name

                    if alt_proposal_file.name.lower().endswith(".pdf"):
                        pdf_bytes = alt_proposal_file.read()
                        text, full_length = extract_text_from_pdf_bytes(
                            pdf_bytes,
                            section_aware=True,
                            max_chars=st.session_state.get("max_chars", 15000),
                        )
                        st.session_state.assessment_alt_proposal_text = text
                        st.success(f"✅ Alternative proposal PDF loaded: {alt_proposal_file.name}")
                    elif alt_proposal_file.name.lower().endswith(".docx"):
                        if not DOCX_SUPPORT:
                            st.error(
                                "❌ DOCX support not available. "
                                "Install `python-docx` or `docx2txt` in your environment."
                            )
                        else:
                            docx_bytes = alt_proposal_file.read()
                            text = extract_text_from_docx_bytes(docx_bytes)
                            st.session_state.assessment_alt_proposal_text = text
                            st.success(f"✅ Alternative proposal DOCX loaded: {alt_proposal_file.name}")
                    else:  # MD or TXT file
                        text = alt_proposal_file.read().decode("utf-8")
                        st.session_state.assessment_alt_proposal_text = text
                        file_type = "MD" if alt_proposal_file.name.lower().endswith(".md") else "TXT"
                        st.success(f"✅ Alternative proposal {file_type} loaded: {alt_proposal_file.name}")
                except Exception as e:
                    st.error(f"❌ Error reading alternative proposal file: {e}")
            elif st.session_state.assessment_alt_proposal_text:
                st.info("✅ Alternative proposal already loaded")
            else:
                st.caption("💡 Optional: Upload an alternative proposal for comparison")

            # Criteria / prompt template
            st.markdown("#### Evaluation Prompt / Criteria (Editable)")
            st.session_state.assessment_criteria = st.text_area(
                "Edit the evaluation prompt if needed",
                value=st.session_state.assessment_criteria,
                height=400,
                help=(
                    "This template will be filled with the source document and proposal text. "
                    "Placeholders: {source_document}, {generated_proposal}"
                ),
            )

            if not st.session_state.assessment_proposal_text:
                st.warning("⚠️ Please upload the GENERATED PROPOSAL file before running assessment.")
            else:
                st.markdown(
                    f"""
                    <div class="info-box">
                    <strong>Ready for Assessment</strong><br>
                    Document length: {len(st.session_state.assessment_document_text)} characters<br>
                    Proposal length: {len(st.session_state.assessment_proposal_text)} characters<br>
                    Model: {st.session_state.get('model', 'anthropic/claude-3.5-sonnet')}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            if st.button("🚀 Run Assessment"):
                with st.spinner(
                    "🧠 Evaluating proposal against source document... This may take a minute..."
                ):
                    try:
                        parser = LLMParser(
                            model=st.session_state.get(
                                "model", "anthropic/claude-3.5-sonnet"
                            )
                        )

                        # Truncate document text according to max_chars
                        max_chars = st.session_state.get("max_chars", 15000)
                        doc_text = st.session_state.assessment_document_text[:max_chars]

                        proposal_text = st.session_state.assessment_proposal_text
                        if not proposal_text:
                            raise ValueError("Proposal text is missing. Please upload a proposal file.")
                        
                        alt_text = st.session_state.assessment_alt_proposal_text or ""

                        # Fill the criteria template with actual content
                        try:
                            filled_prompt = st.session_state.assessment_criteria.format(
                                source_document=doc_text,
                                generated_proposal=proposal_text,
                            )
                        except Exception:
                            # Fallback: append document & proposal if .format fails
                            filled_prompt = (
                                st.session_state.assessment_criteria
                                + "\n\n"
                                + "SOURCE DOCUMENT\n\n"
                                + doc_text
                                + "\n\nGENERATED PROPOSAL\n\n"
                                + proposal_text
                            )

                        response = parser.client.chat.completions.create(
                            model=parser.model,
                            messages=[
                                {
                                    "role": "system",
                                    "content": "You are an expert reviewer in engineering research and technical document analysis.\n\n"
                                    "Your task is to evaluate a generated research proposal based on a source technical document.\n\n"
                                    "You must assess whether the proposal is faithful to the source document, free of hallucinations, and whether it reconstructs the underlying research logic rather than merely paraphrasing the document.\n\n"
                                    "Be objective and critical. Base your evaluation strictly on the information present in the source document.",
                                },
                                {"role": "user", "content": filled_prompt},
                            ],
                            temperature=0.3,
                            max_tokens=4000,
                        )

                        assessment_text = response.choices[0].message.content
                        usage = response.usage

                        token_usage = {
                            "prompt_tokens": usage.prompt_tokens,
                            "completion_tokens": usage.completion_tokens,
                            "total_tokens": usage.total_tokens,
                        }

                        st.session_state.assessment_result = {
                            "assessment_text": assessment_text,
                            "criteria_template": st.session_state.assessment_criteria,
                            "filled_prompt": filled_prompt,
                            "document_name": st.session_state.assessment_document_name,
                            "proposal_name": st.session_state.assessment_proposal_name,
                            "proposal_length": len(proposal_text),
                            "_token_usage": token_usage,
                        }

                        st.success("✅ Assessment complete!")

                        st.markdown("### 🔢 Token Usage")
                        c1, c2, c3 = st.columns(3)
                        c1.metric("Prompt Tokens", f"{token_usage['prompt_tokens']:,}")
                        c2.metric(
                            "Completion Tokens",
                            f"{token_usage['completion_tokens']:,}",
                        )
                        c3.metric("Total Tokens", f"{token_usage['total_tokens']:,}")

                        st.info(
                            "💡 Go to the 'Results & Download' tab to view and download the full report."
                        )
                    except Exception as e:
                        st.error(f"❌ Error during assessment: {e}")
                        import traceback

                        with st.expander("🐛 Error Details"):
                            st.code(traceback.format_exc())

    # ==================== TAB 3: RESULTS & DOWNLOAD ====================
    with tab3:
        st.subheader("💾 Results & Download")

        if not st.session_state.assessment_result:
            st.warning(
                "⚠️ No assessment results yet. Run an assessment in the previous tab."
            )
            return

        result = st.session_state.assessment_result

        st.success("✅ Assessment results are ready")

        st.markdown("### 📋 Assessment Report")
        st.markdown(result["assessment_text"])

        if "_token_usage" in result:
            with st.expander("🔢 Token Usage"):
                usage = result["_token_usage"]
                st.write(f"**Prompt tokens:** {usage.get('prompt_tokens', 0):,}")
                st.write(
                    f"**Completion tokens:** {usage.get('completion_tokens', 0):,}"
                )
                st.write(f"**Total tokens:** {usage.get('total_tokens', 0):,}")

        st.markdown("---")
        st.subheader("📥 Download Assessment")

        col1, col2, col3 = st.columns(3)

        with col1:
            st.download_button(
                label="📥 Download as Markdown",
                data=result["assessment_text"],
                file_name="assessment_result.md",
                mime="text/markdown",
            )

        with col2:
            st.download_button(
                label="📥 Download as Text",
                data=result["assessment_text"],
                file_name="assessment_result.txt",
                mime="text/plain",
            )

        with col3:
            json_data = json.dumps(result, indent=2, ensure_ascii=False)
            st.download_button(
                label="📥 Download as JSON",
                data=json_data,
                file_name="assessment_result.json",
                mime="application/json",
            )

