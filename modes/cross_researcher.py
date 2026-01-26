"""
Render Cross Researcher Mode
"""

import streamlit as st
import json
import tempfile
import os
import zipfile
import io
import streamlit.components.v1 as components
from graph_builder import GraphBuilder
from llm_parser import LLMParser
from utils import render_prompt_customization_ui
from .collaboration import (
    extract_profile,
    generate_proposals,
    generate_personalized_intro,
    create_proposal_visualization,
    convert_cross_researcher_data
)

def render_cross_researcher_mode():
    """Render the cross-researcher analysis mode."""
    st.header("👥 Cross-Researcher Analysis Mode")
    st.markdown("Compare multiple researchers' hierarchical logic graphs to find cross-researcher relations.")
    
    # Initialize session state
    if 'cross_researcher_data' not in st.session_state:
        st.session_state.cross_researcher_data = None
    if 'researchers_hlg' not in st.session_state:
        st.session_state.researchers_hlg = {}  # Dictionary: {researcher_id: hlg_data}
    if 'cross_researcher_names' not in st.session_state:
        st.session_state.cross_researcher_names = {}  # Dictionary: {default_id: custom_name}
    
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(["📁 Load HLGs", "🔍 Analysis", "🎨 Visualization", "💾 Export", "🤝 Collaboration Proposals", "✏️ Customize Prompts"])
    
    # Tab 1: Load HLGs
    with tab1:
        st.markdown("### Load Researcher HLGs")
        st.caption("Upload HLG JSON files exported from Multi-Paper Mode (one for each researcher)")
        
        # Manage researchers
        st.markdown("#### Manage Researchers")
        
        # Get current researcher IDs
        current_researchers = list(st.session_state.researchers_hlg.keys())
        num_researchers = len(current_researchers)
        
        col_add, col_remove = st.columns([1, 1])
        
        with col_add:
            if st.button("➕ Add Researcher"):
                # Find next available researcher ID
                next_id = 1
                while f"R{next_id}" in current_researchers:
                    next_id += 1
                new_id = f"R{next_id}"
                st.session_state.researchers_hlg[new_id] = None
                st.experimental_rerun()
        
        with col_remove:
            if num_researchers > 0:
                researcher_to_remove = st.selectbox(
                    "Remove Researcher:",
                    options=current_researchers,
                    key="remove_researcher_select"
                )
                if st.button("➖ Remove Selected Researcher"):
                    if researcher_to_remove in st.session_state.researchers_hlg:
                        del st.session_state.researchers_hlg[researcher_to_remove]
                        # Remove custom name if it exists
                        if researcher_to_remove in st.session_state.cross_researcher_names:
                            del st.session_state.cross_researcher_names[researcher_to_remove]
                        # Clear analysis data if it exists
                        if st.session_state.cross_researcher_data:
                            st.session_state.cross_researcher_data = None
                        st.experimental_rerun()
        
        # Customize researcher names
        if num_researchers > 0:
            st.markdown("---")
            st.markdown("#### ✏️ Customize Researcher Names (Optional)")
            st.caption("You can customize the researcher names. Leave blank to use default names (R1, R2, etc.)")
            
            researchers_list = sorted(st.session_state.researchers_hlg.keys())
            name_cols = st.columns(min(len(researchers_list), 3))
            
            for idx, researcher_id in enumerate(researchers_list):
                col_idx = idx % 3
                with name_cols[col_idx]:
                    # Get existing custom name or default
                    existing_name = st.session_state.cross_researcher_names.get(researcher_id, researcher_id)
                    if existing_name == researcher_id:
                        existing_name = ""  # Show empty for default names
                    
                    custom_name = st.text_input(
                        f"Researcher {idx + 1}",
                        value=existing_name,
                        key=f"cross_researcher_name_{researcher_id}",
                        placeholder=researcher_id,
                        help=f"Custom name for {researcher_id} (default: {researcher_id})"
                    )
                    
                    # Store custom name if provided
                    if custom_name and custom_name.strip():
                        st.session_state.cross_researcher_names[researcher_id] = custom_name.strip()
                    else:
                        # Use default name
                        if researcher_id not in st.session_state.cross_researcher_names:
                            st.session_state.cross_researcher_names[researcher_id] = researcher_id
        
        # Display file uploaders for each researcher
        if num_researchers > 0:
            st.markdown("---")
            st.markdown("### Upload HLG Files")
            
            # Create columns dynamically (max 3 per row)
            researchers_list = sorted(st.session_state.researchers_hlg.keys())
            for i in range(0, len(researchers_list), 3):
                cols = st.columns(3)
                for j, researcher_id in enumerate(researchers_list[i:i+3]):
                    with cols[j]:
                        # Use custom name if available
                        display_name = st.session_state.cross_researcher_names.get(researcher_id, researcher_id)
                        st.markdown(f"#### {display_name}")
                        uploaded_file = st.file_uploader(
                            f"Upload {display_name} HLG JSON",
                            type=['json'],
                            key=f"{researcher_id}_hlg_upload",
                            help=f"Upload the HLG JSON file for {display_name}"
                        )
                        
                        if uploaded_file is not None:
                            try:
                                data = json.load(uploaded_file)
                                # Validate it's a multi-paper HLG structure
                                if 'papers' in data and 'cross_paper_relations' in data:
                                    st.session_state.researchers_hlg[researcher_id] = data
                                    st.success(f"✅ {display_name} HLG loaded: {len(data.get('papers', []))} papers")
                                else:
                                    st.error("❌ Invalid HLG format. Please upload a JSON file exported from Multi-Paper Mode.")
                            except json.JSONDecodeError:
                                st.error("❌ Invalid JSON file. Please check the file format.")
        
        # Show loaded HLG summaries
        loaded_researchers = {rid: hlg for rid, hlg in st.session_state.researchers_hlg.items() if hlg is not None}
        if len(loaded_researchers) > 0:
            st.markdown("---")
            st.markdown("### HLG Summaries")
            
            # Display summaries in a grid
            num_cols = min(3, len(loaded_researchers))
            cols = st.columns(num_cols)
            
            for idx, (researcher_id, hlg_data) in enumerate(loaded_researchers.items()):
                with cols[idx % num_cols]:
                    papers = hlg_data.get('papers', [])
                    total_nodes = sum(
                        len(p.get('hlg_data', {}).get('Level3', [])) +
                        len(p.get('hlg_data', {}).get('Level2', [])) +
                        len(p.get('hlg_data', {}).get('Level1', []))
                        for p in papers
                    )
                    # Use custom name if available
                    display_name = st.session_state.cross_researcher_names.get(researcher_id, researcher_id)
                    st.markdown(f"**{display_name}:**")
                    st.markdown(f"- Papers: {len(papers)}")
                    st.markdown(f"- Total Nodes: {total_nodes}")
                    st.markdown(f"- Cross-Paper Relations: {len(hlg_data.get('cross_paper_relations', []))}")
    
    # Tab 2: Analysis
    with tab2:
        st.markdown("### Cross-Researcher Relation Analysis")
        
        loaded_researchers = {rid: hlg for rid, hlg in st.session_state.researchers_hlg.items() if hlg is not None}
        
        if len(loaded_researchers) < 2:
            st.warning("⚠️ Please load at least 2 HLG files in the 'Load HLGs' tab first.")
        else:
            # Use custom names for display
            display_names = [st.session_state.cross_researcher_names.get(rid, rid) for rid in sorted(loaded_researchers.keys())]
            st.info(f"📊 Analyzing relations between {len(loaded_researchers)} researchers: {', '.join(display_names)}")
            
            if st.button("🔍 Find Cross-Researcher Relations"):
                with st.spinner("Analyzing cross-researcher relations..."):
                    try:
                        parser = LLMParser(model=st.session_state.model)
                        
                        # Combine all papers from each researcher into a single HLG structure
                        def combine_researcher_hlg(multi_paper_data):
                            """Combine multiple papers into a single HLG structure."""
                            combined = {
                                "Level3": [],
                                "Level2": [],
                                "Level1": [],
                                "Relations": []
                            }
                            
                            for paper in multi_paper_data.get('papers', []):
                                hlg = paper.get('hlg_data', {})
                                # Collect unique nodes (avoid duplicates)
                                for level in ["Level3", "Level2", "Level1"]:
                                    for node in hlg.get(level, []):
                                        if node not in combined[level]:
                                            combined[level].append(node)
                                
                                # Collect intra-paper relations
                                for rel in hlg.get("Relations", []):
                                    combined["Relations"].append(rel)
                            
                            return combined
                        
                        # Combine HLGs for all researchers
                        researchers_data = {}
                        for researcher_id, hlg_data in loaded_researchers.items():
                            # Use custom name if available
                            custom_name = st.session_state.cross_researcher_names.get(researcher_id, researcher_id)
                            researchers_data[researcher_id] = {
                                "name": custom_name,  # Use custom name
                                "hlg_data": combine_researcher_hlg(hlg_data),
                                "original_data": hlg_data
                            }
                        
                        # Find cross-researcher relations for all pairs
                        all_relations = []
                        all_token_usage = {}
                        researcher_pairs = []
                        
                        researcher_ids = sorted(researchers_data.keys())
                        progress_bar = st.progress(0)
                        status_text = st.empty()
                        
                        total_pairs = len(researcher_ids) * (len(researcher_ids) - 1) // 2
                        pair_count = 0
                        
                        for i, r1_id in enumerate(researcher_ids):
                            for r2_id in researcher_ids[i+1:]:
                                pair_count += 1
                                # Use custom names for display
                                r1_display = researchers_data[r1_id]["name"]
                                r2_display = researchers_data[r2_id]["name"]
                                status_text.text(f"Analyzing pair {pair_count}/{total_pairs}: {r1_display} ↔ {r2_display}")
                                progress_bar.progress(pair_count / total_pairs)
                                
                                r1_hlg = researchers_data[r1_id]["hlg_data"]
                                r2_hlg = researchers_data[r2_id]["hlg_data"]
                                
                                # Find cross-researcher relations for this pair
                                # Use custom names for the analysis
                                cross_researcher_result = parser.find_cross_researcher_relations(
                                    r1_hlg,
                                    r2_hlg,
                                    researcher_1_id=r1_display,
                                    researcher_2_id=r2_display
                                )
                                
                                # Add relations from this pair
                                relations = cross_researcher_result.get("relations", [])
                                all_relations.extend(relations)
                                
                                # Merge token usage
                                token_usage = cross_researcher_result.get("_token_usage", {})
                                for key, value in token_usage.items():
                                    if key in all_token_usage:
                                        if isinstance(value, dict):
                                            for subkey, subvalue in value.items():
                                                all_token_usage[key][subkey] = all_token_usage[key].get(subkey, 0) + subvalue
                                        else:
                                            all_token_usage[key] = all_token_usage[key] + value
                                    else:
                                        all_token_usage[key] = value
                                
                                researcher_pairs.append({
                                    "researcher_1": r1_display,  # Use custom name
                                    "researcher_2": r2_display,  # Use custom name
                                    "relations_count": len(relations)
                                })
                        
                        progress_bar.empty()
                        status_text.empty()
                        
                        # Calculate overall confidence (average of all relations)
                        if all_relations:
                            overall_confidence = sum(rel.get("confidence", 5) for rel in all_relations) / len(all_relations)
                        else:
                            overall_confidence = 0
                        
                        # Store results
                        st.session_state.cross_researcher_data = {
                            "researchers": researchers_data,
                            "cross_researcher_relations": all_relations,
                            "researcher_pairs": researcher_pairs,
                            "overall_confidence": overall_confidence,
                            "overall_explanation": f"Analyzed {len(researcher_pairs)} researcher pair(s) and found {len(all_relations)} cross-researcher relations.",
                            "_token_usage": all_token_usage
                        }
                        
                        st.success(f"✅ Cross-Researcher Analysis Complete! Found {len(all_relations)} relations across {len(researcher_pairs)} pair(s).")
                        st.experimental_rerun()
                        
                    except Exception as e:
                        st.error(f"❌ Error during analysis: {str(e)}")
                        import traceback
                        st.code(traceback.format_exc())
            
            # Display results if available
            if st.session_state.cross_researcher_data:
                st.markdown("---")
                st.markdown("### Analysis Results")
                
                relations = st.session_state.cross_researcher_data.get("cross_researcher_relations", [])
                overall_confidence = st.session_state.cross_researcher_data.get("overall_confidence", 0)
                overall_explanation = st.session_state.cross_researcher_data.get("overall_explanation", "")
                researcher_pairs = st.session_state.cross_researcher_data.get("researcher_pairs", [])
                
                col1, col2, col3 = st.columns(3)
                col1.metric("Cross-Researcher Relations", len(relations))
                col2.metric("Researcher Pairs", len(researcher_pairs))
                col3.metric("Avg Confidence", f"{overall_confidence:.1f}/10")
                
                if overall_explanation:
                    st.info(f"💡 {overall_explanation}")
                
                # Show pair-wise summary
                if researcher_pairs:
                    st.markdown("#### Relations by Pair")
                    for pair in researcher_pairs:
                        # Custom names are already stored in the pair data
                        st.markdown(f"- **{pair['researcher_1']} ↔ {pair['researcher_2']}**: {pair['relations_count']} relations")
                
                if relations:
                    st.markdown("#### All Cross-Researcher Relations")
                    for i, rel in enumerate(relations, 1):
                        source = rel.get("source", "N/A")
                        source_researcher = rel.get("source_researcher", "N/A")
                        target = rel.get("target", "N/A")
                        target_researcher = rel.get("target_researcher", "N/A")
                        rel_type = rel.get("relation", "N/A")
                        confidence = rel.get("confidence", "N/A")
                        explanation = rel.get("explanation", "")
                        
                        st.markdown(f"**[{i}] [{source_researcher}] {source} → *{rel_type}* → [{target_researcher}] {target}** (Confidence: {confidence}/10)")
                        if explanation:
                            st.caption(f"💡 {explanation}")
                        st.markdown("")
                else:
                    st.info("ℹ️ No cross-researcher relations found.")
    
    # Tab 3: Visualization
    with tab3:
        st.markdown("### Cross-Researcher Graph Visualization")
        
        if not st.session_state.cross_researcher_data:
            st.warning("⚠️ Please run analysis in the 'Analysis' tab first.")
        else:
            # Layout selection
            layout_option = st.radio(
                "📐 Layout Style:",
                ["Linear (Horizontal Lines)", "Circular (Concentric Circles)"],
                horizontal=True,
                help="Choose how nodes are arranged"
            )
            layout = "circular" if layout_option == "Circular (Concentric Circles)" else "linear"
            
            try:
                builder = GraphBuilder(layout=layout)
                G = builder.build_cross_researcher_graph(st.session_state.cross_researcher_data)
                
                # Display statistics
                stats = builder.get_statistics()
                col1, col2, col3 = st.columns(3)
                col1.metric("Total Nodes", stats['total_nodes'])
                col2.metric("Total Edges", stats['total_edges'])
                col3.metric("Cross-Researcher Relations", len(st.session_state.cross_researcher_data.get('cross_researcher_relations', [])))
                
                st.markdown("---")
                
                # Generate visualization
                with st.spinner("Generating interactive graph..."):
                    net = builder.to_pyvis(height="700px", width="100%")
                    
                    # Save to temporary file
                    with tempfile.NamedTemporaryFile(delete=False, suffix='.html', mode='w', encoding='utf-8') as f:
                        net.save_graph(f.name)
                        st.session_state.cross_researcher_graph_html = f.name
                        
                        # Read and display
                        with open(f.name, 'r', encoding='utf-8') as html_file:
                            html_content = html_file.read()
                            components.html(html_content, height=750, scrolling=True)
                
            except Exception as e:
                st.error(f"❌ Error generating visualization: {str(e)}")
                import traceback
                st.code(traceback.format_exc())
    
    # Tab 4: Export
    with tab4:
        st.markdown("### Export Results")
        
        if not st.session_state.cross_researcher_data:
            st.warning("⚠️ No cross-researcher analysis data available to export.")
        else:
            # Export JSON
            json_str = json.dumps(st.session_state.cross_researcher_data, indent=2, ensure_ascii=False)
            st.download_button(
                label="📥 Download Cross-Researcher Analysis (JSON)",
                data=json_str,
                file_name="cross_researcher_analysis.json",
                mime="application/json"
            )
            
            # Export HTML graph if available
            if 'cross_researcher_graph_html' in st.session_state:
                with open(st.session_state.cross_researcher_graph_html, 'r', encoding='utf-8') as f:
                    html_content = f.read()
                    st.download_button(
                        label="📥 Download Interactive Graph (HTML)",
                        data=html_content,
                        file_name="cross_researcher_graph.html",
                        mime="text/html"
                    )
    
    # Tab 5: Collaboration Proposals
    with tab5:
        st.markdown("### 🤝 Collaboration Proposal Generation")
        st.caption("Generate research collaboration proposals based on cross-researcher analysis")
        
        if not st.session_state.cross_researcher_data:
            st.warning("⚠️ Please complete cross-researcher analysis in the 'Analysis' tab first.")
        else:
            # Check if we have exactly 2 researchers (current limitation)
            researchers = st.session_state.cross_researcher_data.get('researchers', {})
            researcher_ids = sorted(list(researchers.keys()))
            
            if len(researcher_ids) < 2:
                st.warning("⚠️ Collaboration proposals require at least 2 researchers. Please load and analyze 2 researchers first.")
            else:
                # Get researcher names
                r1_id = researcher_ids[0]
                r2_id = researcher_ids[1]
                r1_data = researchers[r1_id]
                r2_data = researchers[r2_id]
                r1_name = r1_data.get('name', r1_id)
                r2_name = r2_data.get('name', r2_id)
                
                st.info(f"📊 Generating proposals for: **{r1_name}** ↔ **{r2_name}**")
                
                # Model selection
                st.markdown("#### Model Selection")
                collaboration_model = st.selectbox(
                    "Select LLM Model for Proposal Generation:",
                    [
                        "anthropic/claude-3.5-sonnet",
                        "google/gemini-2.5-pro",
                        "openai/gpt-4-turbo",
                        "openai/gpt-4o",
                        "meta-llama/llama-3.1-70b-instruct"
                    ],
                    index=0,
                    key="collaboration_model_select"
                )
                
                # Generate button
                if st.button("🚀 Generate Collaboration Proposals"):
                    with st.spinner("Generating collaboration proposals... This may take a few minutes."):
                        try:
                            # Convert data format
                            converted_data = convert_cross_researcher_data(st.session_state.cross_researcher_data)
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
                                api_key = os.getenv("OPENROUTER_API_KEY")
                                if not api_key:
                                    st.error("❌ OPENROUTER_API_KEY not found in environment variables.")
                                else:
                                    # Generate proposals
                                    proposals = generate_proposals(
                                        r1_profile,
                                        r2_profile,
                                        cross_relations,
                                        collaboration_model,
                                        api_key,
                                        r1_name,
                                        r2_name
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
                    collaboration_model = st.session_state.get('collaboration_model', 'anthropic/claude-3.5-sonnet')
                    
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
                            
                            # Generate personalized introductions
                            st.markdown("#### Personalized Introductions")
                            
                            intro_col1, intro_col2 = st.columns(2)
                            
                            with intro_col1:
                                if st.button(f"📝 Generate Intro for {r1_name}", key=f"gen_intro_r1_{i}"):
                                    if r1_profile and r2_profile:
                                        with st.spinner(f"Generating introduction for {r1_name}..."):
                                            api_key = os.getenv("OPENROUTER_API_KEY")
                                            if api_key:
                                                intro_text = generate_personalized_intro(
                                                    proposal,
                                                    r1_profile,
                                                    r2_profile,
                                                    r1_name,
                                                    r2_name,
                                                    collaboration_model,
                                                    api_key
                                                )
                                                if intro_text:
                                                    st.session_state[f'intro_r1_{i}'] = intro_text
                                                    st.success("✅ Introduction generated!")
                                                    st.experimental_rerun()
                                            else:
                                                st.error("❌ OPENROUTER_API_KEY not found.")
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
                                            api_key = os.getenv("OPENROUTER_API_KEY")
                                            if api_key:
                                                intro_text = generate_personalized_intro(
                                                    proposal,
                                                    r2_profile,
                                                    r1_profile,
                                                    r2_name,
                                                    r1_name,
                                                    collaboration_model,
                                                    api_key
                                                )
                                                if intro_text:
                                                    st.session_state[f'intro_r2_{i}'] = intro_text
                                                    st.success("✅ Introduction generated!")
                                                    st.experimental_rerun()
                                            else:
                                                st.error("❌ OPENROUTER_API_KEY not found.")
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
    
    # Tab 6: Customize Prompts
    with tab6:
        st.header("✏️ Customize Prompts")
        
        prompts_config = [
            {
                'name': 'Cross-Researcher Relations',
                'key': 'custom_prompt_cross_researcher_relations',
                'file_path': 'prompts/cross_researcher_relations.txt',
                'description': 'Controls how the LLM finds relations between nodes from different researchers. Use {researcher_1_data} and {researcher_2_data} as placeholders.'
            }
        ]
        
        render_prompt_customization_ui(prompts_config)



