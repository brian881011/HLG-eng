"""
Modes package for Research Logic Graph Extractor.
Each module contains the rendering logic for a specific mode.
"""

from .single_paper import render_single_paper_mode
from .multi_paper import render_multi_paper_mode
from .cross_researcher import render_cross_researcher_mode
from .embedding import render_embedding_mode
from .hlg_search import render_hlg_search_mode
from .collaboration_proposals import render_collaboration_proposals_mode
from .hierarchy_discovery import render_hierarchy_discovery_mode
from .assessment import render_assessment_mode
from .baseline import render_baseline_mode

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
]
