"""
Collaboration Proposal Generation Module
Adapted from collaboration_workflow.py for Streamlit integration
"""

import json
import os
import re
import time
import tempfile
from typing import Dict, List, Optional
from openai import OpenAI
import streamlit as st
from .proposal_visualization import visualize_proposal_graph


def _resolve_api_key(explicit_api_key: Optional[str] = None) -> Optional[str]:
    """Resolve API key with backward-compatible fallback order."""
    return (
        explicit_api_key
        or os.getenv("LLM_API_KEY")
        or os.getenv("ANTHROPIC_API_KEY")
        or os.getenv("OPENROUTER_API_KEY")
    )


def _resolve_base_url() -> str:
    """Resolve OpenAI-compatible API base URL."""
    return (os.getenv("LLM_API_BASE_URL") or "https://www.highland-api.top/v1").rstrip("/")


def extract_profile(researcher_data: Dict) -> Dict:
    """Extract researcher profile (Level3, Level2, Level1 nodes)."""
    hlg = researcher_data.get('hlg_data', {})
    return {
        "goals": hlg.get('Level3', [])[:10], # Level 3: Problems/Goals
        "frameworks": hlg.get('Level2', [])[:10], # Level 2: Frameworks
        "techniques": hlg.get('Level1', [])[:10] # Level 1: Techniques
    }


def generate_proposals(
    r1_profile: Dict,
    r2_profile: Dict,
    cross_relations: List[Dict],
    model: str,
    api_key: str,
    r1_name: str = "R1",
    r2_name: str = "R2",
    template_text: Optional[str] = None,
) -> Optional[List[Dict]]:
    """
    Generate collaboration proposals using LLM.
    
    Args:
        r1_profile: Profile dict with goals, frameworks, techniques
        r2_profile: Profile dict with goals, frameworks, techniques
        cross_relations: List of cross-researcher relations
        model: LLM model to use
        api_key: OpenRouter API key
        r1_name: Display name for researcher 1
        r2_name: Display name for researcher 2
    
    Returns:
        List of proposal dictionaries or None if generation fails
    """
    
    template_block = ""
    if template_text:
        # Keep token usage bounded; templates can be long.
        max_template_chars = 6000
        trimmed = template_text.strip()
        if len(trimmed) > max_template_chars:
            trimmed = trimmed[:max_template_chars] + "\n\n[...TEMPLATE TRUNCATED...]"
        template_block = f"""
    
    [Writing Template (strictly follow its structure, section organization, wording style, and level of detail)]
    {trimmed}
    
    Requirement: The collaboration topics you generate should closely match this template in expression and organization, while still strictly satisfying the JSON output format below.
    """
    
    prompt = f"""
    As a senior interdisciplinary research advisor, analyze the research profiles of the following two scholars ({r1_name} and {r2_name}) and the potential connections between them.
    
    [Scholar {r1_name} Profile]
    - Core research problems (Level 3): {', '.join(r1_profile['goals'])}
    - Main technical frameworks (Level 2): {', '.join(r1_profile['frameworks'])}
    - Specific techniques (Level 1): {', '.join(r1_profile['techniques'])}
    
    [Scholar {r2_name} Profile]
    - Core research problems (Level 3): {', '.join(r2_profile['goals'])}
    - Main technical frameworks (Level 2): {', '.join(r2_profile['frameworks'])}
    - Specific techniques (Level 1): {', '.join(r2_profile['techniques'])}
    
    [Identified Potential Connections (Cross-Researcher Relations)]
    {json.dumps(cross_relations, indent=2, ensure_ascii=False)}
    {template_block}
    
    Based on the connections above, propose 2-3 collaboration research topics.
    
    **Important: Output strict JSON only. Do not include Markdown code fences (such as ```json). Output the JSON string directly.**
    
    Required JSON format:
    [
      {{
        "title": "Topic title (keep it short; suitable as a folder name)",
        "description": "Detailed topic description including research background, necessity, and expected innovation.",
        "sub_concepts": ["sub_concept_1", "sub_concept_2"], 
        "r1_nodes": [
          {{"name": "{r1_name} related node 1", "level": "Level3"}},
          {{"name": "{r1_name} related node 2", "level": "Level1"}}
        ],
        "r2_nodes": [
          {{"name": "{r2_name} related node 1", "level": "Level2"}},
          {{"name": "{r2_name} related node 2", "level": "Level1"}}
        ],
        "connections": [
          {{"source": "{r1_name} related node 1", "target": "sub_concept_1"}},
          {{"source": "{r2_name} related node 1", "target": "sub_concept_1"}},
          {{"source": "sub_concept_1", "target": "Topic title"}},
          {{"source": "{r1_name} related node 2", "target": "Topic title"}} 
        ]
      }}
    ]
    
    Requirements:
    1. "sub_concepts" must be selected strictly from the provided [Identified Potential Connections (Cross-Researcher Relations)] list.
    2. **Connection rules (must be followed strictly):**
       - Every "sub_concept" in the list must act as a bridging concept.
       - For each sub-concept, you **must** find at least one {r1_name} node and one {r2_name} node connected to it.
       - Connection direction must be: `{r1_name}_Node -> Sub_concept` and `{r2_name}_Node -> Sub_concept`, then converge as `Sub_concept -> Title`.
       - **Do not** leave dangling sub-concepts (connected to only one side or to neither side).
    3. **Add direct supporting nodes:** In addition to nodes connected via sub-concepts, select **4-6** important supporting nodes for each of {r1_name} and {r2_name} (Level1/2/3 allowed).
       - These nodes connect **directly** to the main topic: Researcher Node -> Title.
       - The goal is to show each side's broader technical strengths and multi-dimensional contributions on this topic.
    4. "r1_nodes" and "r2_nodes" must be real nodes from the profiles above, and "level" must be Level1, Level2, or Level3.
    """
    
    from utils import get_default_llm_model

    model = model or get_default_llm_model()

    try:
        resolved_api_key = _resolve_api_key(api_key)
        if not resolved_api_key:
            st.error("API key not found. Set LLM_API_KEY (or ANTHROPIC_API_KEY / OPENROUTER_API_KEY).")
            return None

        # Create OpenAI client
        client = OpenAI(
            api_key=resolved_api_key,
            base_url=_resolve_base_url(),
        )
        
        # Retry logic with exponential backoff
        max_retries = 3
        retry_delays = [2, 5, 10]
        response = None
        last_error = None
        
        for attempt in range(max_retries):
            try:
                if attempt > 0:
                    wait_time = retry_delays[attempt - 1]
                    time.sleep(wait_time)
                
                response = client.chat.completions.create(
                    model=model,
                    messages=[
                        {"role": "system", "content": "You are a professional interdisciplinary research advisor. Output JSON data only, with no other text."},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.7,
                    timeout=120.0,
                )
                break # Success, exit retry loop
                
            except Exception as e:
                last_error = e
                if attempt < max_retries - 1:
                    continue
                else:
                    raise
        
        if response is None:
            raise Exception(f"API call failed after {max_retries} attempts. Last error: {last_error}")
        
        content = response.choices[0].message.content.strip()
        
        # Extract JSON from response using regex (similar to LLMParser._extract_json)
        # Try to find JSON array in code blocks first
        json_match = re.search(r'```(?:json)?\s*(\[.*?\])\s*```', content, re.DOTALL)
        if json_match:
            json_str = json_match.group(1)
        else:
            # Try to find JSON array directly (non-greedy, but match balanced brackets)
            # Find the first '[' and try to find matching ']'
            start_idx = content.find('[')
            if start_idx != -1:
                bracket_count = 0
                end_idx = start_idx
                for i in range(start_idx, len(content)):
                    if content[i] == '[':
                        bracket_count += 1
                    elif content[i] == ']':
                        bracket_count -= 1
                        if bracket_count == 0:
                            end_idx = i + 1
                            break
                if bracket_count == 0:
                    json_str = content[start_idx:end_idx]
                else:
                    # Fallback: try simple regex
                    json_match = re.search(r'\[.*\]', content, re.DOTALL)
                    if json_match:
                        json_str = json_match.group(0)
                    else:
                        json_str = content
            else:
                # Try to find JSON object (single proposal case)
                start_idx = content.find('{')
                if start_idx != -1:
                    brace_count = 0
                    end_idx = start_idx
                    for i in range(start_idx, len(content)):
                        if content[i] == '{':
                            brace_count += 1
                        elif content[i] == '}':
                            brace_count -= 1
                            if brace_count == 0:
                                end_idx = i + 1
                                break
                    if brace_count == 0:
                        json_str = content[start_idx:end_idx]
                    else:
                        json_str = content
                else:
                    # Fallback: use entire content
                    json_str = content
            
            # Remove markdown code blocks if still present
            if json_str.startswith("```json"):
                json_str = json_str.replace("```json", "").replace("```", "").strip()
            elif json_str.startswith("```"):
                json_str = json_str.replace("```", "").strip()
        
        try:
            proposals = json.loads(json_str)
            if not isinstance(proposals, list):
                proposals = [proposals] # Handle single proposal case
            return proposals
        except json.JSONDecodeError as e:
            st.error(f"JSON Parse Error: {e}")
            st.error(f"Failed to parse JSON from LLM response.")
            st.markdown("**Response preview (first 1000 chars):**")
            st.code(content[:1000])
            st.markdown("**Extracted JSON string (first 500 chars):**")
            st.code(json_str[:500])
            return None
            
    except Exception as e:
        error_type = type(e).__name__
        error_msg = str(e)
        st.error(f"Error generating proposals: {error_type}: {error_msg}")
        return None


def generate_personalized_intro(
    proposal: Dict,
    target_profile: Dict,
    partner_profile: Dict,
    target_name: str,
    partner_name: str,
    model: str,
    api_key: str,
    template_text: Optional[str] = None,
) -> Optional[str]:
    """
    Generate personalized introduction for a researcher.
    
    Args:
        proposal: Proposal dictionary
        target_profile: Profile of the target researcher
        partner_profile: Profile of the partner researcher
        target_name: Name of target researcher
        partner_name: Name of partner researcher
        model: LLM model to use
        api_key: OpenRouter API key
    
    Returns:
        Introduction text or None if generation fails
    """
    
    template_block = ""
    if template_text:
        max_template_chars = 4000
        trimmed = template_text.strip()
        if len(trimmed) > max_template_chars:
            trimmed = trimmed[:max_template_chars] + "\n\n[...TEMPLATE TRUNCATED...]"
        template_block = f"""
    
    [Writing Template (follow its tone, organization, and style)]
    {trimmed}
    """
    
    prompt = f"""
    Based on the following collaboration research proposal:
    
    **Title**: {proposal['title']}
    **Description**: {proposal['description']}
    {template_block}
    
    Write a personalized memo for scholar {target_name}.
    
    [{target_name}'s Background]
    - Focus: {', '.join(target_profile['goals'])}
    - Strengths: {', '.join(target_profile['frameworks'])}
    
    [Partner {partner_name}'s Strengths]
    - Strengths: {', '.join(partner_profile['frameworks'])}
    
    Include the following:
    1. **Core value**: Why is this specific topic especially important for {target_name}?
    2. **Collaboration advantage**: Emphasize how {partner_name}'s technical strengths complement {target_name}'s gaps on this topic.
    3. **Action suggestions**: Recommend concrete next technical touchpoints.
    
    Tone should be professional, encouraging, and insightful.
    """
    
    try:
        resolved_api_key = _resolve_api_key(api_key)
        if not resolved_api_key:
            st.error("API key not found. Set LLM_API_KEY (or ANTHROPIC_API_KEY / OPENROUTER_API_KEY).")
            return None

        client = OpenAI(
            api_key=resolved_api_key,
            base_url=_resolve_base_url(),
        )
        
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": "You are a professional academic collaboration broker skilled at presenting interdisciplinary collaboration opportunities to scholars."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            timeout=120.0,
        )
        
        return response.choices[0].message.content
        
    except Exception as e:
        st.error(f"Error generating introduction for {target_name}: {type(e).__name__}: {e}")
        return None


def create_proposal_visualization(proposal: Dict, output_path: str) -> bool:
    """
    Create visualization graph for a proposal.
    
    Args:
        proposal: Proposal dictionary
        output_path: Path to save the visualization
    
    Returns:
        True if successful, False otherwise
    """
    try:
        visualize_proposal_graph(proposal, output_path)
        return True
    except Exception as e:
        st.error(f"Error creating visualization: {type(e).__name__}: {e}")
        return False


def generate_detailed_collaboration_proposal(
    proposal: Dict,
    r1_profile: Dict,
    r2_profile: Dict,
    r1_name: str = "R1",
    r2_name: str = "R2",
    model: str = None,
    api_key: str = None,
    template_text: Optional[str] = None,
) -> Optional[str]:
    """
    Generate a detailed collaboration proposal elaborating on how the two researchers work together.
    
    Args:
        proposal: Proposal dictionary from generate_proposals()
        r1_profile: Profile dict with goals, frameworks, techniques
        r2_profile: Profile dict with goals, frameworks, techniques
        r1_name: Display name for researcher 1
        r2_name: Display name for researcher 2
        model: LLM model to use
        api_key: OpenRouter API key
    
    Returns:
        Detailed proposal text or None if generation fails
    """
    from utils import get_default_llm_model

    model = model or get_default_llm_model()

    # Extract relevant information from proposal
    r1_nodes = [node['name'] for node in proposal.get('r1_nodes', [])]
    r2_nodes = [node['name'] for node in proposal.get('r2_nodes', [])]
    sub_concepts = proposal.get('sub_concepts', [])
    
    template_block = ""
    if template_text:
        max_template_chars = 6000
        trimmed = template_text.strip()
        if len(trimmed) > max_template_chars:
            trimmed = trimmed[:max_template_chars] + "\n\n[...TEMPLATE TRUNCATED...]"
        template_block = f"""

[Writing Template (strictly follow its structure, section organization, and writing style; section titles may be adapted moderately to this topic, but overall style should remain consistent)]
{trimmed}
"""
    
    prompt = f"""
As a senior interdisciplinary research collaboration planner, write a research collaboration proposal based on the following collaboration topic. Focus on how the two scholars complement each other through their research strengths and jointly create research value.

[Collaboration Research Proposal]
**Title**: {proposal['title']}
**Description**: {proposal['description']}
{template_block}

[Scholar {r1_name}'s Research Strengths]
- Core research problems (Level 3): {', '.join(r1_profile['goals'])}
- Main technical frameworks (Level 2): {', '.join(r1_profile['frameworks'])}
- Specific techniques (Level 1): {', '.join(r1_profile['techniques'])}

In this proposal, {r1_name}'s related connecting nodes include:
{chr(10).join(f"- {node}" for node in r1_nodes[:15])}

[Scholar {r2_name}'s Research Strengths]
- Core research problems (Level 3): {', '.join(r2_profile['goals'])}
- Main technical frameworks (Level 2): {', '.join(r2_profile['frameworks'])}
- Specific techniques (Level 1): {', '.join(r2_profile['techniques'])}

In this proposal, {r2_name}'s related connecting nodes include:
{chr(10).join(f"- {node}" for node in r2_nodes[:15])}

[Core Bridging Concepts]
{', '.join(sub_concepts)}

Write a research collaboration proposal that includes the following sections:

**Title**: {proposal['title']}
**Description**: {proposal['description']}

## 1. Collaboration Value and Complementarity
Explain why collaboration between {r1_name} and {r2_name} is necessary and effective:
- How each side's core strengths complement the other and create synergy
- Which bridging concepts ({', '.join(sub_concepts[:3]) if len(sub_concepts) >= 3 else ', '.join(sub_concepts)}) enable knowledge integration
- Which research problems this interdisciplinary collaboration can address that a single discipline cannot
- The unique value and innovation potential of the collaboration

## 2. {r1_name}'s Research Strengths and Contributions
Based on {r1_name}'s research strengths, explain in detail:
- {r1_name}'s core advantages in areas such as {', '.join(r1_profile['frameworks'][:2]) if len(r1_profile['frameworks']) >= 2 else ', '.join(r1_profile['frameworks'])}
- Based on specialty nodes (e.g., {', '.join(r1_nodes[:3]) if len(r1_nodes) >= 3 else ', '.join(r1_nodes)}), what unique theories, methods, or techniques {r1_name} can bring to the collaboration
- How these strengths provide foundational support for the joint research

## 3. {r2_name}'s Research Strengths and Contributions
Based on {r2_name}'s research strengths, explain in detail:
- {r2_name}'s core advantages in areas such as {', '.join(r2_profile['frameworks'][:2]) if len(r2_profile['frameworks']) >= 2 else ', '.join(r2_profile['frameworks'])}
- Based on specialty nodes (e.g., {', '.join(r2_nodes[:3]) if len(r2_nodes) >= 3 else ', '.join(r2_nodes)}), what unique theories, methods, or techniques {r2_name} can bring to the collaboration
- How these strengths provide innovative momentum for the joint research

## 4. Technical Integration and Synergistic Innovation
Explain in detail how both sides' technical strengths combine to create synergy:
- For the core bridging concepts ({', '.join(sub_concepts)}), explain how each side connects and integrates through their technical nodes
- Give 2-3 concrete technical integration scenarios that illustrate how 1+1>2 synergy can emerge
- What new research perspectives, methods, or theoretical breakthroughs this integration is expected to produce

## 5. Expected Research Value and Impact
Describe the expected value and impact of the collaborative research:
- Academic value: possible theoretical, methodological, or conceptual breakthroughs
- Application value: potential contributions to related research fields or practical applications
- Disciplinary development: significance for advancing interdisciplinary research

Ensure the proposal:
1. Emphasizes complementarity and synergistic value of both sides' strengths
2. Concretely explains how technical integration creates research value
3. Uses professional and persuasive language
4. Avoids vague claims and includes concrete examples
    """
    
    try:
        resolved_api_key = _resolve_api_key(api_key)
        if not resolved_api_key:
            st.error("API key not found. Set LLM_API_KEY (or ANTHROPIC_API_KEY / OPENROUTER_API_KEY).")
            return None

        client = OpenAI(
            api_key=resolved_api_key,
            base_url=_resolve_base_url(),
        )
        
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": "You are a professional interdisciplinary research collaboration planner skilled at writing research collaboration proposals. Output a structured Markdown document."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            timeout=180.0, # Longer timeout for detailed generation
        )
        
        return response.choices[0].message.content
        
    except Exception as e:
        st.error(f"Error generating detailed proposal: {type(e).__name__}: {e}")
        return None


def convert_cross_researcher_data(cross_researcher_data: Dict) -> Optional[Dict]:
    """
    Convert cross_researcher_data format to collaboration workflow format.
    
    Args:
        cross_researcher_data: Data from cross-researcher analysis
    
    Returns:
        Converted data dict or None if conversion fails
    """
    try:
        researchers = cross_researcher_data.get('researchers', {})
        cross_relations = cross_researcher_data.get('cross_researcher_relations', [])
        
        # Get first two researchers (for now, support 2 researchers)
        researcher_ids = sorted(list(researchers.keys()))[:2]
        
        if len(researcher_ids) < 2:
            return None
        
        r1_id = researcher_ids[0]
        r2_id = researcher_ids[1]
        
        r1_data = researchers[r1_id]
        r2_data = researchers[r2_id]
        
        return {
            'researcher_1': {
                'name': r1_data.get('name', r1_id),
                'hlg_data': r1_data.get('hlg_data', {})
            },
            'researcher_2': {
                'name': r2_data.get('name', r2_id),
                'hlg_data': r2_data.get('hlg_data', {})
            },
            'cross_researcher_relations': cross_relations
        }
    except Exception as e:
        st.error(f"Error converting data: {type(e).__name__}: {e}")
        return None
