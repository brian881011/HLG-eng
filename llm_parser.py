"""
LLM Parser Module
Formats text into structured prompts and calls LLM API
Supports OpenRouter API
"""

import os
import json
import re
from typing import Dict, Optional
from openai import OpenAI
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class LLMParser:
    """Parser that uses LLM to extract hierarchical logic graphs from research papers."""
    
    def __init__(self, api_key: Optional[str] = None, model: str = "anthropic/claude-3.5-sonnet"):
        """
        Initialize the LLM parser.
        
        Args:
            api_key: OpenRouter API key (if None, reads from environment)
            model: Model to use for parsing
        """
        self.api_key = api_key or os.getenv("OPENROUTER_API_KEY")
        if not self.api_key:
            raise ValueError("OPENROUTER_API_KEY not found in environment or provided")
        
        self.model = model
        self.client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=self.api_key,
        )
        
        # Load prompt template
        self.prompt_template = self._load_prompt_template()
    
    def _load_prompt_template(self) -> str:
        """Load the prompt template from file."""
        try:
            with open("prompts/paper_to_logicgraph.txt", "r", encoding="utf-8") as f:
                return f.read()
        except FileNotFoundError:
            # Fallback to embedded template
            return """You are a research reasoning analyzer.

Given the following research paper text, deconstruct it into a 
three-level Hierarchical Logic Graph (HLG) that reveals the core 
problem–method–theory structure.

Output in valid JSON with the schema:

{
  "Level3": [ list of abstract theoretical concepts ],
  "Level2": {
    "Problem": [ list of mid-level problem concepts ],
    "Method": [ list of mid-level solution concepts ],
    "Relations": [
      {"source": "", "target": "", "relation": "causes/mitigates/enables/correlates/conflicts/is-part-of"}
    ]
  },
  "Level1": [ list of concrete techniques, equations, or algorithms ]
}

Rules:
- Keep all node labels short (≤4 words).
- Use clear, human-readable concept names.
- Avoid direct text from the paper; rewrite as conceptual terms.
- Relation verbs must come from the following set:
  ["causes", "mitigates", "enables", "correlates", "conflicts", "is-part-of"].
- Ensure logical consistency (Problems should be mitigated by Methods).

Return only the JSON output."""
    
    def parse_paper(self, paper_text: str, max_chars: int = 15000) -> Dict:
        """
        Parse a research paper and extract hierarchical logic graph.
        
        Args:
            paper_text: Raw text from the research paper
            max_chars: Maximum characters to send to LLM (to avoid token limits)
            
        Returns:
            Dictionary containing the hierarchical logic graph
        """
        # Truncate if too long
        if len(paper_text) > max_chars:
            paper_text = paper_text[:max_chars] + "\n\n[...truncated...]"
        
        # Construct the full prompt
        full_prompt = f"{self.prompt_template}\n\n---\n\nPaper Text:\n\n{paper_text}"
        
        try:
            # Call the LLM API
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "user", "content": full_prompt}
                ],
                temperature=0.3,
                max_tokens=2000
            )
            
            # Extract the response
            content = response.choices[0].message.content
            
            # Parse JSON from the response
            parsed_json = self._extract_json(content)
            
            # Validate the structure
            self._validate_hlg(parsed_json)
            
            return parsed_json
        
        except Exception as e:
            raise Exception(f"Error parsing paper with LLM: {str(e)}")
    
    def _extract_json(self, text: str) -> Dict:
        """
        Extract JSON from LLM response.
        
        Args:
            text: Response text that may contain JSON
            
        Returns:
            Parsed JSON dictionary
        """
        # Try to find JSON in code blocks
        json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', text, re.DOTALL)
        if json_match:
            json_str = json_match.group(1)
        else:
            # Try to find JSON directly
            json_match = re.search(r'\{.*\}', text, re.DOTALL)
            if json_match:
                json_str = json_match.group(0)
            else:
                json_str = text
        
        try:
            return json.loads(json_str)
        except json.JSONDecodeError as e:
            raise ValueError(f"Failed to parse JSON from LLM response: {str(e)}\n\nResponse:\n{text}")
    
    def _validate_hlg(self, hlg: Dict) -> None:
        """
        Validate the hierarchical logic graph structure.
        
        Args:
            hlg: Dictionary to validate
            
        Raises:
            ValueError if structure is invalid
        """
        required_keys = ["Level3", "Level2", "Level1"]
        for key in required_keys:
            if key not in hlg:
                raise ValueError(f"Missing required key: {key}")
        
        if not isinstance(hlg["Level3"], list):
            raise ValueError("Level3 must be a list")
        
        if not isinstance(hlg["Level1"], list):
            raise ValueError("Level1 must be a list")
        
        if not isinstance(hlg["Level2"], dict):
            raise ValueError("Level2 must be a dictionary")
        
        level2_keys = ["Problem", "Method", "Relations"]
        for key in level2_keys:
            if key not in hlg["Level2"]:
                raise ValueError(f"Level2 missing required key: {key}")
        
        if not isinstance(hlg["Level2"]["Relations"], list):
            raise ValueError("Level2 Relations must be a list")
        
        # Validate relation structure
        for relation in hlg["Level2"]["Relations"]:
            if not all(k in relation for k in ["source", "target", "relation"]):
                raise ValueError("Each relation must have source, target, and relation fields")


if __name__ == "__main__":
    # Test the parser
    parser = LLMParser()
    
    test_text = """
    This paper introduces BETag, a novel approach for item tagging using behavior-enhanced 
    finetuning of large language models. We address the problem of sparse tag distribution 
    and unbalanced user behavior by employing low-rank parameter adaptation (LoRA) and 
    behavior-conditioned finetuning. Our method demonstrates significant improvements in 
    tag generation quality and diversity.
    """
    
    try:
        result = parser.parse_paper(test_text)
        print(json.dumps(result, indent=2))
    except Exception as e:
        print(f"Error: {e}")


