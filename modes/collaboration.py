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
        "goals": hlg.get('Level3', [])[:10],       # Level 3: Problems/Goals
        "frameworks": hlg.get('Level2', [])[:10],  # Level 2: Frameworks
        "techniques": hlg.get('Level1', [])[:10]    # Level 1: Techniques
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
    
    【写作模板（请严格参考其结构、章节组织、措辞风格与细节粒度）】
    {trimmed}
    
    要求：你生成的合作议题在表达和组织方式上应尽可能贴近该模板，但仍必须严格满足下述 JSON 输出格式要求。
    """
    
    prompt = f"""
    作为一位资深的交叉学科研究顾问，请分析以下两位学者（{r1_name} 和 {r2_name}）的研究画像及他们之间潜在的关联。
    
    【学者 {r1_name} 档案】
    - 核心关注问题 (Level 3): {', '.join(r1_profile['goals'])}
    - 主要技术框架 (Level 2): {', '.join(r1_profile['frameworks'])}
    - 具体技术手段 (Level 1): {', '.join(r1_profile['techniques'])}
    
    【学者 {r2_name} 档案】
    - 核心关注问题 (Level 3): {', '.join(r2_profile['goals'])}
    - 主要技术框架 (Level 2): {', '.join(r2_profile['frameworks'])}
    - 具体技术手段 (Level 1): {', '.join(r2_profile['techniques'])}
    
    【已识别的潜在关联 (Cross-Researcher Relations)】
    {json.dumps(cross_relations, indent=2, ensure_ascii=False)}
    {template_block}
    
    请基于上述关联提出 2-3 个合作研究议题。
    
    **重要：请务必以严格的 JSON 格式输出，不要包含 Markdown 代码块标记（如 ```json），直接输出 JSON 字符串。**
    
    JSON 格式要求如下：
    [
      {{
        "title": "议题名称（尽量简短，适合做文件夹名）",
        "description": "议题的详细描述，包括研究背景、必要性和预期创新点。",
        "sub_concepts": ["子概念1", "子概念2"], 
        "r1_nodes": [
          {{"name": "{r1_name}相关节点1", "level": "Level3"}},
          {{"name": "{r1_name}相关节点2", "level": "Level1"}}
        ],
        "r2_nodes": [
          {{"name": "{r2_name}相关节点1", "level": "Level2"}},
          {{"name": "{r2_name}相关节点2", "level": "Level1"}}
        ],
        "connections": [
          {{"source": "{r1_name}相关节点1", "target": "子概念1"}},
          {{"source": "{r2_name}相关节点1", "target": "子概念1"}},
          {{"source": "子概念1", "target": "议题名称"}},
          {{"source": "{r1_name}相关节点2", "target": "议题名称"}} 
        ]
      }}
    ]
    
    要求：
    1. "sub_concepts" 必须严格选自提供的【已识别的潜在关联 (Cross-Researcher Relations)】列表。
    2. **关键规则（必须严格遵守）：**
       - 列表中的**每一个** "sub_concept" 都必须充当连接桥梁。
       - 对于每个子概念，**必须**找出至少一个 {r1_name} 节点和一个 {r2_name} 节点与其相连。
       - 连接方向必须体现为：`{r1_name}_Node -> Sub_concept` 和 `{r2_name}_Node -> Sub_concept`，最终汇聚到 `Sub_concept -> Title`。
       - **禁止**出现悬空的子概念（即只连接了一方或者都没有连接）。
    3. **增加直接支持节点：** 除了上述连接子概念的节点外，请为 {r1_name} 和 {r2_name} 各自额外找出 **4-6 个** 重要的支持节点（Level1/2/3均可）。
       - 这些节点不通过子概念，而是**直接连接**到主议题：Researcher Node -> Title。
       - 目的是展示双方在该议题上广泛的技术储备和多维度的贡献。
    4. "r1_nodes" 和 "r2_nodes" 必须是上述档案中存在的真实节点，"level" 必须是 Level1, Level2 或 Level3。
    """
    
    from utils import get_default_llm_model

    model = model or get_default_llm_model()

    try:
        resolved_api_key = _resolve_api_key(api_key)
        if not resolved_api_key:
            st.error("❌ API key not found. Set LLM_API_KEY (or ANTHROPIC_API_KEY / OPENROUTER_API_KEY).")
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
                        {"role": "system", "content": "你是一位专业的交叉学科研究顾问。请只输出 JSON 数据，不要输出任何其他文本。"},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.7,
                    timeout=120.0,
                )
                break  # Success, exit retry loop
                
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
                proposals = [proposals]  # Handle single proposal case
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
    
    【写作模板（请参考其语气、组织方式与表达风格）】
    {trimmed}
    """
    
    prompt = f"""
    基于以下合作研究提案：
    
    **标题**: {proposal['title']}
    **描述**: {proposal['description']}
    {template_block}
    
    请为学者 {target_name} 写一份个性化的备忘录。
    
    【{target_name} 的背景】
    - 关注: {', '.join(target_profile['goals'])}
    - 擅长: {', '.join(target_profile['frameworks'])}
    
    【合作伙伴 {partner_name} 的优势】
    - 擅长: {', '.join(partner_profile['frameworks'])}
    
    请包含以下内容：
    1. **核心价值**：为什么这个特定的议题对 {target_name} 如此重要？
    2. **合作优势**：重点介绍 {partner_name} 的技术优势如何在这个议题中弥补 {target_name} 的短板。
    3. **行动建议**：建议下一步的具体技术对接点。
    
    语气要专业、鼓舞人心且具有洞察力。
    """
    
    try:
        resolved_api_key = _resolve_api_key(api_key)
        if not resolved_api_key:
            st.error("❌ API key not found. Set LLM_API_KEY (or ANTHROPIC_API_KEY / OPENROUTER_API_KEY).")
            return None

        client = OpenAI(
            api_key=resolved_api_key,
            base_url=_resolve_base_url(),
        )
        
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": "你是一位专业的学术合作经纪人，擅长向学者推销跨学科合作机会。"},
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

【写作模板（请严格参考其结构、章节组织与写作风格；允许根据本议题适度调整章节标题，但整体风格应一致）】
{trimmed}
"""
    
    prompt = f"""
作为一位资深的跨学科研究合作规划专家，请基于以下合作研究提案，撰写一份研究合作提案，重点阐述两位学者如何通过各自的研究专长形成互补，共同创造研究价值。

【合作研究提案】
**标题**: {proposal['title']}
**描述**: {proposal['description']}
{template_block}

【学者 {r1_name} 的研究专长】
- 核心关注问题 (Level 3): {', '.join(r1_profile['goals'])}
- 主要技术框架 (Level 2): {', '.join(r1_profile['frameworks'])}
- 具体技术手段 (Level 1): {', '.join(r1_profile['techniques'])}

在本提案中，{r1_name} 相关的关键节点包括：
{chr(10).join(f"- {node}" for node in r1_nodes[:15])}

【学者 {r2_name} 的研究专长】
- 核心关注问题 (Level 3): {', '.join(r2_profile['goals'])}
- 主要技术框架 (Level 2): {', '.join(r2_profile['frameworks'])}
- 具体技术手段 (Level 1): {', '.join(r2_profile['techniques'])}

在本提案中，{r2_name} 相关的关键节点包括：
{chr(10).join(f"- {node}" for node in r2_nodes[:15])}

【核心连接概念】
{', '.join(sub_concepts)}

请撰写一份研究合作提案，包含以下部分：

**标题**: {proposal['title']}
**描述**: {proposal['description']}

## 1. 合作价值与互补性
阐述为什么 {r1_name} 和 {r2_name} 的合作是必要且有效的：
- 双方的核心优势如何相互补充，形成协同效应
- 通过哪些连接概念（{', '.join(sub_concepts[:3]) if len(sub_concepts) >= 3 else ', '.join(sub_concepts)}）实现知识融合
- 这种跨学科合作能解决哪些单一学科无法解决的研究问题
- 合作的独特价值和创新潜力

## 2. {r1_name} 的研究优势与贡献
基于 {r1_name} 的研究专长，详细说明：
- {r1_name} 在 {', '.join(r1_profile['frameworks'][:2]) if len(r1_profile['frameworks']) >= 2 else ', '.join(r1_profile['frameworks'])} 等方面的核心优势
- 基于其专长节点（如：{', '.join(r1_nodes[:3]) if len(r1_nodes) >= 3 else ', '.join(r1_nodes)}），{r1_name} 能为合作项目带来哪些独特的理论、方法或技术
- 这些优势如何为合作研究提供基础支撑

## 3. {r2_name} 的研究优势与贡献
基于 {r2_name} 的研究专长，详细说明：
- {r2_name} 在 {', '.join(r2_profile['frameworks'][:2]) if len(r2_profile['frameworks']) >= 2 else ', '.join(r2_profile['frameworks'])} 等方面的核心优势
- 基于其专长节点（如：{', '.join(r2_nodes[:3]) if len(r2_nodes) >= 3 else ', '.join(r2_nodes)}），{r2_name} 能为合作项目带来哪些独特的理论、方法或技术
- 这些优势如何为合作研究提供创新动力

## 4. 技术融合与协同创新
详细说明双方技术专长如何融合产生协同效应：
- 对于核心连接概念（{', '.join(sub_concepts)}），说明双方如何通过各自的技术节点实现对接和融合
- 举例说明 2-3 个具体的技术融合场景，展示如何产生 1+1>2 的协同效应
- 这种融合预期能产生哪些新的研究视角、方法或理论突破

## 5. 预期研究价值与影响
阐述合作研究的预期价值和影响：
- 学术价值：可能产生的理论创新、方法创新或概念突破
- 应用价值：对相关研究领域或实际应用的潜在贡献
- 学科发展：对推动跨学科研究发展的意义

请确保提案：
1. 重点突出双方专长的互补性和协同价值
2. 具体说明如何通过技术融合创造研究价值
3. 语言专业且具有说服力
4. 避免空泛描述，要有具体的例子和说明
"""
    
    try:
        resolved_api_key = _resolve_api_key(api_key)
        if not resolved_api_key:
            st.error("❌ API key not found. Set LLM_API_KEY (or ANTHROPIC_API_KEY / OPENROUTER_API_KEY).")
            return None

        client = OpenAI(
            api_key=resolved_api_key,
            base_url=_resolve_base_url(),
        )
        
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": "你是一位专业的跨学科研究合作规划专家，擅长撰写研究合作提案。请输出结构化的 Markdown 格式文档。"},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            timeout=180.0,  # Longer timeout for detailed generation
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
