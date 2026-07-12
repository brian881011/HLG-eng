"""
Render Cross-Idea Mode

End-to-end workflow:
1) Upload multiple papers
2) Build per-paper HLGs (single-paper style)
3) Find cross-paper relations (cross-researcher style via pairwise analysis)
4) Generate research idea proposal + feasibility assessment
"""

import json
import tempfile
from typing import Dict, List

import streamlit as st
import streamlit.components.v1 as components

from graph_builder import GraphBuilder
from llm_parser import LLMParser
from pdf_extractor import extract_text_from_pdf_bytes
from utils import generate_paper_color


PAPER_COLORS = [
    {"name": "Blue", "hex": "#4A90E2", "l3": "#4A90E2", "l2p": "#9B59B6", "l2m": "#50C878", "l1": "#9B9B9B"},
    {"name": "Red", "hex": "#E74C3C", "l3": "#E74C3C", "l2p": "#E67E22", "l2m": "#F39C12", "l1": "#BDC3C7"},
    {"name": "Green", "hex": "#27AE60", "l3": "#27AE60", "l2p": "#16A085", "l2m": "#1ABC9C", "l1": "#95A5A6"},
    {"name": "Purple", "hex": "#8E44AD", "l3": "#8E44AD", "l2p": "#9B59B6", "l2m": "#BB79C6", "l1": "#A9AEAF"},
    {"name": "Orange", "hex": "#D35400", "l3": "#D35400", "l2p": "#E67E22", "l2m": "#F39C12", "l1": "#BDC3C7"},
]


def _paper_hlg_summary(paper: Dict) -> Dict:
    hlg = paper.get("hlg_data", {}) or {}
    return {
        "paper_id": paper.get("id"),
        "paper_name": paper.get("name"),
        "level3": hlg.get("Level3", [])[:12],
        "level2": hlg.get("Level2", [])[:12],
        "level1": hlg.get("Level1", [])[:12],
    }


def _build_cross_researcher_graph_data(papers: List[Dict], relations_data: Dict) -> Dict:
    """Convert cross-idea session data into GraphBuilder cross-researcher format."""
    researchers = {}
    for paper in papers:
        name = paper.get("name", paper.get("id", "unknown"))
        researchers[name] = {
            "name": name,
            "hlg_data": paper.get("hlg_data", {}),
        }
    return {
        "researchers": researchers,
        "cross_researcher_relations": relations_data.get("cross_relations", []),
    }


def _render_cross_relations_graph(papers: List[Dict], relations_data: Dict):
    """Render interactive multi-paper graph with cross-relation edges."""
    graph_data = _build_cross_researcher_graph_data(papers, relations_data)

    layout_option = st.radio(
        "Layout Style:",
        ["Linear (Horizontal Lines)", "Circular (Concentric Circles)"],
        horizontal=True,
        key="cross_idea_relations_layout",
    )
    layout = "circular" if layout_option == "Circular (Concentric Circles)" else "linear"

    try:
        builder = GraphBuilder(layout=layout)
        builder.build_cross_researcher_graph(graph_data)
        stats = builder.get_statistics()

        c1, c2, c3 = st.columns(3)
        c1.metric("Total Nodes", stats.get("total_nodes", 0))
        c2.metric("Total Edges", stats.get("total_edges", 0))
        c3.metric("Cross Relations", len(relations_data.get("cross_relations", [])))

        with st.spinner("Generating interactive graph..."):
            net = builder.to_pyvis(height="700px", width="100%")
            html_content = builder.get_pyvis_html(net)
            st.session_state.cross_idea_relations_graph_html = html_content
            components.html(html_content, height=750, scrolling=True)
    except Exception as e:
        st.error(f"Error creating visualization: {e}")


def _render_single_paper_graph(paper: Dict):
    hlg = paper.get("hlg_data")
    if not hlg:
        st.warning("No HLG data for this paper.")
        return

    layout_option = st.radio(
        "Layout Style:",
        ["Linear (Horizontal Lines)", "Circular (Concentric Circles)"],
        horizontal=True,
        key=f"cross_idea_layout_{paper['id']}",
    )
    layout = "circular" if layout_option == "Circular (Concentric Circles)" else "linear"

    builder = GraphBuilder(layout=layout)
    builder.build_graph(hlg)
    stats = builder.get_statistics()
    c1, c2 = st.columns(2)
    c1.metric("Nodes", stats.get("total_nodes", 0))
    c2.metric("Edges", stats.get("total_edges", 0))

    net = builder.to_pyvis(height="620px", width="100%")
    with tempfile.NamedTemporaryFile(delete=False, suffix=".html", mode="w", encoding="utf-8") as f:
        net.save_graph(f.name)
        with open(f.name, "r", encoding="utf-8") as html_file:
            html_content = html_file.read()
            components.html(html_content, height=650, scrolling=True)


def render_cross_idea_mode():
    """Render the integrated cross-idea mode."""
    st.header("Cross-Idea Mode")
    st.markdown(
        "Upload multiple papers, build HLG for each paper, discover cross-paper relations, and generate "
        "a research idea with feasibility assessment."
    )

    if "cross_idea_papers" not in st.session_state:
        st.session_state.cross_idea_papers = []
    if "cross_idea_relations_data" not in st.session_state:
        st.session_state.cross_idea_relations_data = None
    if "cross_idea_proposal" not in st.session_state:
        st.session_state.cross_idea_proposal = None

    tab1, tab2, tab3, tab4 = st.tabs(
        ["Upload & Parse", "Cross Relations", "Idea + Feasibility", "Export"]
    )

    with tab1:
        st.subheader("Upload PDFs and Build Per-Paper HLG")
        files = st.file_uploader(
            "Choose PDF files",
            type=["pdf"],
            accept_multiple_files=True,
            key="cross_idea_pdf_upload",
            help="Upload 2-8 papers.",
        )

        if files:
            st.success(f"{len(files)} file(s) selected.")
            if st.button("Build HLG for Each Paper", key="cross_idea_build_hlg"):
                with st.spinner("Extracting text and building per-paper HLGs..."):
                    try:
                        parser = LLMParser(model=st.session_state.model)
                        papers = []
                        for idx, uploaded_file in enumerate(files):
                            color = generate_paper_color(idx, PAPER_COLORS)
                            pdf_bytes = uploaded_file.read()
                            text, full_length = extract_text_from_pdf_bytes(
                                pdf_bytes,
                                section_aware=True,
                                max_chars=st.session_state.max_chars,
                            )
                            hlg_data = parser.parse_paper(
                                text,
                                max_chars=st.session_state.max_chars,
                                enable_inference=st.session_state.get("enable_inference", False),
                            )
                            papers.append(
                                {
                                    "id": f"P{idx + 1}",
                                    "name": uploaded_file.name,
                                    "text_len": len(text),
                                    "full_text_len": full_length,
                                    "color": color,
                                    "hlg_data": hlg_data,
                                }
                            )

                        st.session_state.cross_idea_papers = papers
                        st.session_state.cross_idea_relations_data = None
                        st.session_state.cross_idea_proposal = None
                        st.success(f"Built HLGs for {len(papers)} paper(s).")
                    except Exception as e:
                        st.error(f"Error building HLGs: {e}")

        papers = st.session_state.get("cross_idea_papers", [])
        if papers:
            st.markdown("---")
            st.subheader("Per-Paper HLG Preview")
            table_rows = []
            for p in papers:
                hlg = p.get("hlg_data", {})
                table_rows.append(
                    {
                        "Paper": p.get("name"),
                        "Level3": len(hlg.get("Level3", [])),
                        "Level2": len(hlg.get("Level2", [])),
                        "Level1": len(hlg.get("Level1", [])),
                        "Relations": len(hlg.get("Relations", [])),
                    }
                )
            st.dataframe(table_rows)

            selected = st.selectbox(
                "Inspect HLG graph for paper:",
                options=list(range(len(papers))),
                format_func=lambda i: papers[i]["name"],
                key="cross_idea_selected_paper_graph",
            )
            _render_single_paper_graph(papers[selected])

    with tab2:
        st.subheader("Find Cross-Paper Relations (Pairwise)")
        papers = st.session_state.get("cross_idea_papers", [])
        if len(papers) < 2:
            st.warning("Please build HLGs for at least 2 papers first.")
        else:
            st.info(f"Ready to analyze {len(papers)} papers ({len(papers) * (len(papers) - 1) // 2} pairs).")

            if st.button("Find Cross Relations", key="cross_idea_find_relations"):
                with st.spinner("Running pairwise cross-paper relation analysis..."):
                    try:
                        parser = LLMParser(model=st.session_state.model)
                        all_relations = []
                        pair_stats = []
                        paper_map = {p["id"]: p for p in papers}
                        paper_ids = sorted(paper_map.keys())

                        for i, p1_id in enumerate(paper_ids):
                            for p2_id in paper_ids[i + 1:]:
                                p1 = paper_map[p1_id]
                                p2 = paper_map[p2_id]
                                result = parser.find_cross_researcher_relations(
                                    p1["hlg_data"],
                                    p2["hlg_data"],
                                    researcher_1_id=p1["name"],
                                    researcher_2_id=p2["name"],
                                )
                                relations = result.get("relations", [])
                                all_relations.extend(relations)
                                pair_stats.append(
                                    {
                                        "paper_1": p1["name"],
                                        "paper_2": p2["name"],
                                        "relations_count": len(relations),
                                    }
                                )

                        avg_conf = (
                            sum(r.get("confidence", 5) for r in all_relations) / len(all_relations)
                            if all_relations
                            else 0
                        )
                        st.session_state.cross_idea_relations_data = {
                            "papers": [{"id": p["id"], "name": p["name"]} for p in papers],
                            "paper_hlg_summaries": [_paper_hlg_summary(p) for p in papers],
                            "cross_relations": all_relations,
                            "pair_stats": pair_stats,
                            "avg_confidence": avg_conf,
                        }
                        st.session_state.cross_idea_proposal = None
                        st.success(f"Found {len(all_relations)} cross relations.")
                    except Exception as e:
                        st.error(f"Error finding cross relations: {e}")

            relations_data = st.session_state.get("cross_idea_relations_data")
            if relations_data:
                c1, c2, c3 = st.columns(3)
                c1.metric("Cross Relations", len(relations_data.get("cross_relations", [])))
                c2.metric("Pairs", len(relations_data.get("pair_stats", [])))
                c3.metric("Avg Confidence", f"{relations_data.get('avg_confidence', 0):.1f}/10")

                with st.expander("Relations by Pair"):
                    st.dataframe(relations_data.get("pair_stats", []))

                with st.expander("All Cross Relations"):
                    st.json(relations_data.get("cross_relations", []))

                st.markdown("---")
                st.subheader("Cross-Relation Graph Visualization")
                st.caption(
                    "Each paper is shown as a colored subgraph; cyan dashed edges are cross-paper relations."
                )
                _render_cross_relations_graph(papers, relations_data)

                st.markdown("---")
                st.subheader("Export Cross Relations")
                export_col1, export_col2, export_col3 = st.columns(3)

                with export_col1:
                    st.markdown("**Relations JSON**")
                    st.download_button(
                        label="Download Relations JSON",
                        data=json.dumps(relations_data, ensure_ascii=False, indent=2),
                        file_name="cross_relations.json",
                        mime="application/json",
                        key="cross_idea_download_relations_json",
                    )

                with export_col2:
                    st.markdown("**Interactive Graph HTML**")
                    html_content = st.session_state.get("cross_idea_relations_graph_html")
                    if html_content:
                        st.download_button(
                            label="Download Graph HTML",
                            data=html_content,
                            file_name="cross_relations_graph.html",
                            mime="text/html",
                            key="cross_idea_download_relations_html",
                        )
                    else:
                        st.caption("Generate the visualization above first.")

                with export_col3:
                    st.markdown("**Graph Structure JSON**")
                    try:
                        graph_data = _build_cross_researcher_graph_data(papers, relations_data)
                        layout = st.session_state.get("cross_idea_relations_layout", "")
                        export_layout = "circular" if "Circular" in layout else "linear"
                        builder = GraphBuilder(layout=export_layout)
                        builder.build_cross_researcher_graph(graph_data)
                        st.download_button(
                            label="Download Graph Structure",
                            data=builder.to_json(),
                            file_name="cross_relations_graph_structure.json",
                            mime="application/json",
                            key="cross_idea_download_relations_structure",
                        )
                    except Exception as e:
                        st.caption(f"Unavailable: {e}")

    with tab3:
        st.subheader("Generate Research Idea and Feasibility Assessment")
        relations_data = st.session_state.get("cross_idea_relations_data")
        if not relations_data:
            st.warning("Please run cross-relation analysis first.")
        else:
            if st.button("Generate Idea + Feasibility", key="cross_idea_generate_proposal"):
                with st.spinner("Generating proposal and feasibility assessment..."):
                    try:
                        parser = LLMParser(model=st.session_state.model)
                        relations = relations_data.get("cross_relations", [])
                        sorted_relations = sorted(
                            relations,
                            key=lambda r: r.get("confidence", 0),
                            reverse=True,
                        )[:25]

                        prompt = f"""
You are an expert interdisciplinary research strategist.

Given:
1) Paper HLG summaries
2) Cross-paper relations

Produce ONE integrated research idea and a feasibility assessment.

OUTPUT STRICT JSON only:
{{
  "title": "...",
  "research_gap": "...",
  "core_hypothesis": "...",
  "proposal_markdown": "...",
  "feasibility": {{
    "technical_feasibility_score": 1-10,
    "data_feasibility_score": 1-10,
    "execution_risk_score": 1-10,
    "overall_feasibility_score": 1-10,
    "key_risks": ["..."],
    "mitigations": ["..."],
    "expected_timeline": "...",
    "resource_needs": ["..."],
    "rationale": "..."
  }}
}}

Paper HLG summaries:
{json.dumps(relations_data.get("paper_hlg_summaries", []), ensure_ascii=False, indent=2)}

Top cross-paper relations:
{json.dumps(sorted_relations, ensure_ascii=False, indent=2)}
"""
                        response = parser.client.chat.completions.create(
                            model=parser.model,
                            messages=[
                                {"role": "system", "content": "Return valid JSON only. No markdown fences."},
                                {"role": "user", "content": prompt},
                            ],
                            temperature=0.5,
                            timeout=180.0,
                        )
                        content = (response.choices[0].message.content or "").strip()
                        try:
                            payload = json.loads(content)
                        except json.JSONDecodeError:
                            start = content.find("{")
                            end = content.rfind("}")
                            if start != -1 and end != -1 and end > start:
                                payload = json.loads(content[start : end + 1])
                            else:
                                raise
                        st.session_state.cross_idea_proposal = payload
                        st.success("Proposal and feasibility assessment generated.")
                    except Exception as e:
                        st.error(f"Generation failed: {e}")

            proposal = st.session_state.get("cross_idea_proposal")
            if proposal:
                st.markdown("### Proposal")
                st.markdown(f"**Title:** {proposal.get('title', 'N/A')}")
                st.markdown(f"**Research Gap:** {proposal.get('research_gap', 'N/A')}")
                st.markdown(f"**Core Hypothesis:** {proposal.get('core_hypothesis', 'N/A')}")
                st.markdown(proposal.get("proposal_markdown", ""))

                feas = proposal.get("feasibility", {}) or {}
                st.markdown("### Feasibility Assessment")
                f1, f2, f3, f4 = st.columns(4)
                f1.metric("Technical", feas.get("technical_feasibility_score", "N/A"))
                f2.metric("Data", feas.get("data_feasibility_score", "N/A"))
                f3.metric("Risk", feas.get("execution_risk_score", "N/A"))
                f4.metric("Overall", feas.get("overall_feasibility_score", "N/A"))

                st.markdown(f"**Expected Timeline:** {feas.get('expected_timeline', 'N/A')}")
                st.markdown(f"**Rationale:** {feas.get('rationale', 'N/A')}")
                st.markdown("**Key Risks:**")
                for item in feas.get("key_risks", []):
                    st.markdown(f"- {item}")
                st.markdown("**Mitigations:**")
                for item in feas.get("mitigations", []):
                    st.markdown(f"- {item}")
                st.markdown("**Resource Needs:**")
                for item in feas.get("resource_needs", []):
                    st.markdown(f"- {item}")

    with tab4:
        st.subheader("Export")
        export_data = {
            "papers": st.session_state.get("cross_idea_papers", []),
            "relations_data": st.session_state.get("cross_idea_relations_data"),
            "proposal": st.session_state.get("cross_idea_proposal"),
        }
        st.download_button(
            label="Download Cross-Idea Result JSON",
            data=json.dumps(export_data, ensure_ascii=False, indent=2),
            file_name="cross_idea_result.json",
            mime="application/json",
        )
