"""
Render Collaboration Proposals Mode
"""

import streamlit as st
import json
import tempfile
import os
import zipfile
import io
from io import BytesIO
from docx import Document
from pdf_extractor import extract_text_from_pdf_bytes
from .collaboration import (
    extract_profile,
    generate_proposals,
    generate_personalized_intro,
    generate_detailed_collaboration_proposal,
    create_proposal_visualization,
    convert_cross_researcher_data
)

COLLABORATION_MODEL_OPTIONS = [
    "gpt-4o",
    "gpt-4-turbo",
    "gpt-4o-mini",
    "google/gemini-2.5-pro",
    "google/gemini-2.0-flash-exp",
]


def _resolve_api_key() -> str:
    """Resolve API key for OpenAI-compatible endpoints."""
    return (
        os.getenv("LLM_API_KEY")
        or os.getenv("ANTHROPIC_API_KEY")
        or os.getenv("OPENROUTER_API_KEY")
    )


def _extract_template_text(template_file) -> str:
    """
    Extract plain text from an uploaded template file (txt/md/pdf/docx).
    Returns extracted text (may be empty string on failure).
    """
    raw = template_file.getvalue()
    name = (getattr(template_file, "name", "") or "").lower()

    # TXT/MD
    if name.endswith(".txt") or name.endswith(".md"):
        try:
            return raw.decode("utf-8")
        except Exception:
            return raw.decode("utf-8", errors="ignore")

    # PDF
    if name.endswith(".pdf"):
        text, _full_len = extract_text_from_pdf_bytes(raw, section_aware=False, max_chars=12000)
        return text or ""

    # DOCX
    if name.endswith(".docx"):
        doc = Document(BytesIO(raw))
        paragraphs = [p.text for p in doc.paragraphs if p.text and p.text.strip()]
        return "\n".join(paragraphs).strip()

    raise ValueError(f"Unsupported template file type: {template_file.name}")


def render_collaboration_proposals_mode():
    """Render the collaboration proposals generation mode."""
    st.header("🤝 Collaboration Proposal Generation")
    st.markdown("Generate research collaboration proposals based on cross-researcher analysis JSON file")
    
    # Initialize session state
    if 'collaboration_uploaded_data' not in st.session_state:
        st.session_state.collaboration_uploaded_data = None
    if 'collaboration_proposals' not in st.session_state:
        st.session_state.collaboration_proposals = None
    if 'collaboration_r1_profile' not in st.session_state:
        st.session_state.collaboration_r1_profile = None
    if 'collaboration_r2_profile' not in st.session_state:
        st.session_state.collaboration_r2_profile = None
    if 'collaboration_r1_name' not in st.session_state:
        st.session_state.collaboration_r1_name = None
    if 'collaboration_r2_name' not in st.session_state:
        st.session_state.collaboration_r2_name = None
    if 'collaboration_model' not in st.session_state:
        st.session_state.collaboration_model = "gpt-4o"
    if 'collaboration_template_text' not in st.session_state:
        st.session_state.collaboration_template_text = None
    
    # File upload section
    st.markdown("### 📁 Upload Cross-Researcher Analysis JSON")
    st.caption("Upload a JSON file exported from Cross-Researcher Mode's 'Export' tab")
    
    uploaded_file = st.file_uploader(
        "Upload Cross-Researcher Analysis JSON",
        type=['json'],
        key="collaboration_json_upload",
        help="Upload the cross_researcher_analysis.json file exported from Cross-Researcher Mode"
    )
    
    if uploaded_file is not None:
        try:
            data = json.load(uploaded_file)
            
            # Validate the structure
            if 'researchers' in data and 'cross_researcher_relations' in data:
                st.session_state.collaboration_uploaded_data = data
                st.success("✅ Cross-researcher analysis data loaded successfully!")
                
                # Display summary
                researchers = data.get('researchers', {})
                relations = data.get('cross_researcher_relations', [])
                researcher_ids = sorted(list(researchers.keys()))
                
                col1, col2, col3 = st.columns(3)
                col1.metric("Researchers", len(researchers))
                col2.metric("Cross-Researcher Relations", len(relations))
                col3.metric("Researcher Pairs", len(researcher_ids) * (len(researcher_ids) - 1) // 2 if len(researcher_ids) >= 2 else 0)
                
                # Show researcher names
                if len(researcher_ids) >= 2:
                    r1_id = researcher_ids[0]
                    r2_id = researcher_ids[1]
                    r1_data = researchers[r1_id]
                    r2_data = researchers[r2_id]
                    r1_name = r1_data.get('name', r1_id)
                    r2_name = r2_data.get('name', r2_id)
                    st.info(f"📊 Ready to generate proposals for: **{r1_name}** ↔ **{r2_name}**")
                else:
                    st.warning("⚠️ Collaboration proposals require at least 2 researchers in the uploaded data.")
            else:
                st.error("❌ Invalid cross-researcher analysis format. Please upload a JSON file exported from Cross-Researcher Mode.")
        except json.JSONDecodeError:
            st.error("❌ Invalid JSON file. Please check the file format.")
        except Exception as e:
            st.error(f"❌ Error loading file: {str(e)}")
    
    # Proposal generation section
    if st.session_state.collaboration_uploaded_data:
        st.markdown("---")
        st.markdown("### 🚀 Generate Collaboration Proposals")
        
        # Check if we have at least 2 researchers
        researchers = st.session_state.collaboration_uploaded_data.get('researchers', {})
        researcher_ids = sorted(list(researchers.keys()))
        
        if len(researcher_ids) < 2:
            st.warning("⚠️ Collaboration proposals require at least 2 researchers. Please upload a valid cross-researcher analysis file.")
        else:
            # Get researcher names
            r1_id = researcher_ids[0]
            r2_id = researcher_ids[1]
            r1_data = researchers[r1_id]
            r2_data = researchers[r2_id]
            r1_name = r1_data.get('name', r1_id)
            r2_name = r2_data.get('name', r2_id)
            
            # Model selection
            st.markdown("#### Model Selection")
            collaboration_model = st.selectbox(
                "Select LLM Model for Proposal Generation:",
                COLLABORATION_MODEL_OPTIONS,
                index=0,
                key="collaboration_model_select"
            )

            # Optional template upload
            st.markdown("#### Optional Proposal Template")
            st.caption("Upload a TXT/MD/PDF/DOCX template. If provided, the LLM will follow its structure and writing style.")
            template_file = st.file_uploader(
                "Upload Proposal Template (optional)",
                type=["txt", "md", "pdf", "docx"],
                key="collaboration_template_upload",
                help="Optional. Provide a proposal template to guide structure/tone.",
            )
            if template_file is not None:
                try:
                    template_text = _extract_template_text(template_file)
                    st.session_state.collaboration_template_text = template_text
                    st.success("✅ Template loaded. Proposal generation will reference it.")
                    with st.expander("Preview template (first 800 chars)"):
                        st.code((template_text or "")[:800])
                except Exception as e:
                    st.session_state.collaboration_template_text = None
                    st.error(f"❌ Failed to read template: {e}")
            else:
                # Keep existing template in session unless user clears it explicitly.
                if st.button("🧹 Clear template", key="collaboration_clear_template"):
                    st.session_state.collaboration_template_text = None
                    st.success("✅ Cleared template.")
            
            # Generate button
            if st.button("🚀 Generate Collaboration Proposals"):
                with st.spinner("Generating collaboration proposals... This may take a few minutes."):
                    try:
                        # Convert data format
                        converted_data = convert_cross_researcher_data(st.session_state.collaboration_uploaded_data)
                        if not converted_data:
                            st.error("❌ Failed to convert cross-researcher data format.")
                        else:
                            # Extract profiles
                            r1_profile = extract_profile(converted_data['researcher_1'])
                            r2_profile = extract_profile(converted_data['researcher_2'])
                            cross_relations = converted_data['cross_researcher_relations']
                            
                            # Store profiles in session state for later use
                            st.session_state.collaboration_r1_profile = r1_profile
                            st.session_state.collaboration_r2_profile = r2_profile
                            st.session_state.collaboration_r1_name = r1_name
                            st.session_state.collaboration_r2_name = r2_name
                            
                            # Get API key
                            api_key = _resolve_api_key()
                            if not api_key:
                                st.error("❌ API key not found. Set LLM_API_KEY (or ANTHROPIC_API_KEY / OPENROUTER_API_KEY).")
                            else:
                                # Generate proposals
                                proposals = generate_proposals(
                                    r1_profile,
                                    r2_profile,
                                    cross_relations,
                                    collaboration_model,
                                    api_key,
                                    r1_name,
                                    r2_name,
                                    st.session_state.get("collaboration_template_text"),
                                )
                                
                                if proposals:
                                    # Store proposals in session state
                                    st.session_state.collaboration_proposals = proposals
                                    st.session_state.collaboration_model = collaboration_model
                                    st.success(f"✅ Generated {len(proposals)} collaboration proposal(s)!")
                                    st.experimental_rerun()
                                else:
                                    st.error("❌ Failed to generate proposals. Please try again or check the console for errors.")
                                    
                    except Exception as e:
                        st.error(f"❌ Error generating proposals: {str(e)}")
                        import traceback
                        st.code(traceback.format_exc())
            
            # Display proposals if available
            if st.session_state.get('collaboration_proposals'):
                proposals = st.session_state.collaboration_proposals
                # Get profiles and names from session state
                r1_profile = st.session_state.get('collaboration_r1_profile')
                r2_profile = st.session_state.get('collaboration_r2_profile')
                r1_name = st.session_state.get('collaboration_r1_name', 'R1')
                r2_name = st.session_state.get('collaboration_r2_name', 'R2')
                collaboration_model = st.session_state.get(
                    'collaboration_model', "gpt-4o"
                )
                
                st.markdown("---")
                st.markdown(f"### Generated Proposals ({len(proposals)})")
                
                for i, proposal in enumerate(proposals, 1):
                    with st.expander(f"📋 Proposal {i}: {proposal.get('title', 'Untitled')}", expanded=(i == 1)):
                        st.markdown(f"#### {proposal.get('title', 'Untitled')}")
                        st.markdown(f"**Description:** {proposal.get('description', 'N/A')}")
                        
                        # Sub-concepts
                        sub_concepts = proposal.get('sub_concepts', [])
                        if sub_concepts:
                            st.markdown(f"**Sub-concepts:** {', '.join(sub_concepts)}")
                        
                        # Related nodes
                        col_r1, col_r2 = st.columns(2)
                        with col_r1:
                            r1_nodes = proposal.get('r1_nodes', [])
                            if r1_nodes:
                                st.markdown(f"**{r1_name} Nodes:**")
                                for node in r1_nodes[:10]:  # Show first 10
                                    st.markdown(f"- {node.get('name', 'N/A')} ({node.get('level', 'N/A')})")
                                if len(r1_nodes) > 10:
                                    st.caption(f"... and {len(r1_nodes) - 10} more")
                        
                        with col_r2:
                            r2_nodes = proposal.get('r2_nodes', [])
                            if r2_nodes:
                                st.markdown(f"**{r2_name} Nodes:**")
                                for node in r2_nodes[:10]:  # Show first 10
                                    st.markdown(f"- {node.get('name', 'N/A')} ({node.get('level', 'N/A')})")
                                if len(r2_nodes) > 10:
                                    st.caption(f"... and {len(r2_nodes) - 10} more")
                        
                        # Generate visualization
                        st.markdown("#### Visualization")
                        try:
                            with tempfile.NamedTemporaryFile(delete=False, suffix='.png', mode='wb') as tmp_file:
                                img_path = tmp_file.name
                            
                            if create_proposal_visualization(proposal, img_path):
                                st.image(img_path, caption=f"Structure Graph for {proposal.get('title', 'Proposal')}")
                                
                                # Download visualization
                                with open(img_path, 'rb') as f:
                                    img_data = f.read()
                                st.download_button(
                                    label=f"📥 Download Visualization",
                                    data=img_data,
                                    file_name=f"proposal_{i}_visualization.png",
                                    mime="image/png",
                                    key=f"download_viz_{i}"
                                )
                        except Exception as e:
                            st.error(f"Error creating visualization: {e}")
                        
                        # Generate detailed collaboration proposal
                        st.markdown("#### Detailed Collaboration Proposal")
                        if st.button(f"📄 Generate Detailed Proposal", key=f"gen_detailed_{i}"):
                            if r1_profile and r2_profile:
                                with st.spinner(f"Generating detailed collaboration proposal... This may take 2-3 minutes."):
                                    api_key = _resolve_api_key()
                                    if api_key:
                                        detailed_proposal = generate_detailed_collaboration_proposal(
                                            proposal,
                                            r1_profile,
                                            r2_profile,
                                            r1_name,
                                            r2_name,
                                            collaboration_model,
                                            api_key,
                                            st.session_state.get("collaboration_template_text"),
                                        )
                                        if detailed_proposal:
                                            st.session_state[f'detailed_proposal_{i}'] = detailed_proposal
                                            st.success("✅ Detailed proposal generated!")
                                            st.experimental_rerun()
                                    else:
                                        st.error("❌ API key not found.")
                            else:
                                st.error("❌ Researcher profiles not available. Please regenerate proposals.")
                        
                        if st.session_state.get(f'detailed_proposal_{i}'):
                            st.markdown("**Detailed Collaboration Proposal:**")
                            st.markdown(st.session_state[f'detailed_proposal_{i}'])
                            
                            # Download detailed proposal
                            detailed_md = f"# Detailed Collaboration Proposal\n\n## Proposal: {proposal.get('title', 'N/A')}\n\n{st.session_state[f'detailed_proposal_{i}']}"
                            st.download_button(
                                label=f"📥 Download Detailed Proposal",
                                data=detailed_md,
                                file_name=f"proposal_{i}_detailed_{proposal.get('title', 'proposal').replace(' ', '_')}.md",
                                mime="text/markdown",
                                key=f"download_detailed_{i}"
                            )
                        
                        # Generate personalized introductions
                        st.markdown("#### Personalized Introductions")
                        
                        intro_col1, intro_col2 = st.columns(2)
                        
                        with intro_col1:
                            if st.button(f"📝 Generate Intro for {r1_name}", key=f"gen_intro_r1_{i}"):
                                if r1_profile and r2_profile:
                                    with st.spinner(f"Generating introduction for {r1_name}..."):
                                        api_key = _resolve_api_key()
                                        if api_key:
                                            intro_text = generate_personalized_intro(
                                                proposal,
                                                r1_profile,
                                                r2_profile,
                                                r1_name,
                                                r2_name,
                                                collaboration_model,
                                                api_key,
                                                st.session_state.get("collaboration_template_text"),
                                            )
                                            if intro_text:
                                                st.session_state[f'intro_r1_{i}'] = intro_text
                                                st.success("✅ Introduction generated!")
                                                st.experimental_rerun()
                                        else:
                                            st.error("❌ API key not found.")
                                else:
                                    st.error("❌ Researcher profiles not available. Please regenerate proposals.")
                            
                            if st.session_state.get(f'intro_r1_{i}'):
                                st.markdown(f"**Introduction for {r1_name}:**")
                                st.markdown(st.session_state[f'intro_r1_{i}'])
                                
                                # Download intro
                                intro_md = f"# Personalized Introduction for {r1_name}\n\n## Proposal: {proposal.get('title', 'N/A')}\n\n{st.session_state[f'intro_r1_{i}']}"
                                st.download_button(
                                    label=f"📥 Download Intro",
                                    data=intro_md,
                                    file_name=f"proposal_{i}_intro_{r1_name.replace(' ', '_')}.md",
                                    mime="text/markdown",
                                    key=f"download_intro_r1_{i}"
                                )
                        
                        with intro_col2:
                            if st.button(f"📝 Generate Intro for {r2_name}", key=f"gen_intro_r2_{i}"):
                                if r1_profile and r2_profile:
                                    with st.spinner(f"Generating introduction for {r2_name}..."):
                                        api_key = _resolve_api_key()
                                        if api_key:
                                            intro_text = generate_personalized_intro(
                                                proposal,
                                                r2_profile,
                                                r1_profile,
                                                r2_name,
                                                r1_name,
                                                collaboration_model,
                                                api_key,
                                                st.session_state.get("collaboration_template_text"),
                                            )
                                            if intro_text:
                                                st.session_state[f'intro_r2_{i}'] = intro_text
                                                st.success("✅ Introduction generated!")
                                                st.experimental_rerun()
                                        else:
                                            st.error("❌ API key not found.")
                                else:
                                    st.error("❌ Researcher profiles not available. Please regenerate proposals.")
                            
                            if st.session_state.get(f'intro_r2_{i}'):
                                st.markdown(f"**Introduction for {r2_name}:**")
                                st.markdown(st.session_state[f'intro_r2_{i}'])
                                
                                # Download intro
                                intro_md = f"# Personalized Introduction for {r2_name}\n\n## Proposal: {proposal.get('title', 'N/A')}\n\n{st.session_state[f'intro_r2_{i}']}"
                                st.download_button(
                                    label=f"📥 Download Intro",
                                    data=intro_md,
                                    file_name=f"proposal_{i}_intro_{r2_name.replace(' ', '_')}.md",
                                    mime="text/markdown",
                                    key=f"download_intro_r2_{i}"
                                )
                        
                        # Download proposal JSON
                        st.markdown("---")
                        proposal_json = json.dumps(proposal, indent=2, ensure_ascii=False)
                        st.download_button(
                            label=f"📥 Download Proposal {i} (JSON)",
                            data=proposal_json,
                            file_name=f"proposal_{i}_{proposal.get('title', 'proposal').replace(' ', '_')}.json",
                            mime="application/json",
                            key=f"download_proposal_{i}"
                        )
                
                # Export all proposals as ZIP
                st.markdown("---")
                st.markdown("### Export All Proposals")
                if st.button("📦 Download All Proposals as ZIP"):
                    try:
                        zip_buffer = io.BytesIO()
                        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
                            # Add proposal JSONs
                            for i, proposal in enumerate(proposals, 1):
                                proposal_json = json.dumps(proposal, indent=2, ensure_ascii=False)
                                zip_file.writestr(f"proposal_{i}_{proposal.get('title', 'proposal').replace(' ', '_')}.json", proposal_json)
                                
                                # Add visualizations if they exist
                                try:
                                    with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as tmp_file:
                                        img_path = tmp_file.name
                                    if create_proposal_visualization(proposal, img_path):
                                        zip_file.write(img_path, f"proposal_{i}_visualization.png")
                                        os.unlink(img_path)
                                except:
                                    pass
                                
                                # Add introductions if they exist
                                if st.session_state.get(f'intro_r1_{i}'):
                                    intro_md = f"# Personalized Introduction for {r1_name}\n\n## Proposal: {proposal.get('title', 'N/A')}\n\n{st.session_state[f'intro_r1_{i}']}"
                                    zip_file.writestr(f"proposal_{i}_intro_{r1_name.replace(' ', '_')}.md", intro_md)
                                
                                if st.session_state.get(f'intro_r2_{i}'):
                                    intro_md = f"# Personalized Introduction for {r2_name}\n\n## Proposal: {proposal.get('title', 'N/A')}\n\n{st.session_state[f'intro_r2_{i}']}"
                                    zip_file.writestr(f"proposal_{i}_intro_{r2_name.replace(' ', '_')}.md", intro_md)
                                
                                # Add detailed proposal if it exists
                                if st.session_state.get(f'detailed_proposal_{i}'):
                                    detailed_md = f"# Detailed Collaboration Proposal\n\n## Proposal: {proposal.get('title', 'N/A')}\n\n{st.session_state[f'detailed_proposal_{i}']}"
                                    zip_file.writestr(f"proposal_{i}_detailed_{proposal.get('title', 'proposal').replace(' ', '_')}.md", detailed_md)
                        
                        zip_buffer.seek(0)
                        st.download_button(
                            label="📥 Download ZIP File",
                            data=zip_buffer.getvalue(),
                            file_name="collaboration_proposals.zip",
                            mime="application/zip",
                            key="download_all_zip"
                        )
                    except Exception as e:
                        st.error(f"Error creating ZIP: {e}")
