"""
Modes package for Research Logic Graph Extractor.
Each module contains the rendering logic for a specific mode.
"""

from .single_paper import render_single_paper_mode
from .embedding import render_embedding_mode
from .collaboration_proposals import render_collaboration_proposals_mode
from .assessment import render_assessment_mode
from .baseline import render_baseline_mode
from .multi_upload import render_multi_upload_mode
from .cross_idea_mode import render_cross_idea_mode

__all__ = [
    'render_single_paper_mode',
    'render_embedding_mode',
    'render_collaboration_proposals_mode',
    'render_assessment_mode',
    'render_baseline_mode',
    'render_multi_upload_mode',
    'render_cross_idea_mode',
]
