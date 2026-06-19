"""
Modes package for Research Logic Graph Extractor.
Each module contains the rendering logic for a specific mode.
"""

from .single_paper import render_single_paper_mode
from .embedding import render_embedding_mode
from .collaboration_proposals import render_collaboration_proposals_mode
from .assessment import render_assessment_mode
from .baseline import render_baseline_mode
from .hlg_database import render_hlg_database_mode
from .multi_upload import render_multi_upload_mode
from .single_dashboard import render_single_dashboard_mode
from .cross_idea_mode import render_cross_idea_mode


render_multi_paper_mode = render_multi_upload_mode


def _render_missing_mode(mode_name, module_name):
    import streamlit as st

    st.error(
        f"{mode_name} is unavailable because modes/{module_name}.py is missing."
    )


def render_cross_researcher_mode():
    _render_missing_mode("Cross-Researcher Mode", "cross_researcher")


def render_hlg_search_mode():
    _render_missing_mode("HLG Search Mode", "hlg_search")


def render_hierarchy_discovery_mode():
    _render_missing_mode("Hierarchy Discovery", "hierarchy_discovery")

__all__ = [
    'render_single_paper_mode',
    'render_multi_paper_mode',
    'render_cross_researcher_mode',
    'render_embedding_mode',
    'render_hlg_search_mode',
    'render_collaboration_proposals_mode',
    'render_hierarchy_discovery_mode',
    'render_assessment_mode',
    'render_baseline_mode',
    'render_hlg_database_mode',
    'render_multi_upload_mode',
    'render_single_dashboard_mode',
    'render_cross_idea_mode',
]
