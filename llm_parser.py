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
    """
    Parser that uses LLM to extract hierarchical logic graphs from research papers.
    
    The prompt template is loaded from: prompts/paper_to_logicgraph.txt
    Modify that file to customize how the LLM analyzes papers.
    """
    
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
        """
        Load the prompt template from file.
        
        The prompt is stored in prompts/paper_to_logicgraph.txt
        Modify that file to customize the LLM's behavior.
        
        Returns:
            Prompt template as string
            
        Raises:
            FileNotFoundError: If prompt file is not found
        """
        prompt_path = "prompts/paper_to_logicgraph.txt"
        try:
            with open(prompt_path, "r", encoding="utf-8") as f:
                template = f.read()
                if not template.strip():
                    raise ValueError(f"Prompt file {prompt_path} is empty")
                return template
        except FileNotFoundError:
            raise FileNotFoundError(
                f"Prompt template not found at '{prompt_path}'. "
                f"Please ensure the file exists. "
                f"This file contains the instructions for the LLM to parse research papers."
            )
    
    def parse_paper(self, paper_text: str, max_chars: Optional[int] = None) -> Dict:
        """
        Parse a research paper and extract hierarchical logic graph.
        
        Args:
            paper_text: Raw text from the research paper (ideally from section-aware extraction)
            max_chars: Optional max characters to send to LLM (for safety, though pdf_extractor
                      should handle this). If None, no additional truncation is applied.
            
        Returns:
            Dictionary containing the hierarchical logic graph
        """
        # Optional additional truncation (mainly for safety/backward compatibility)
        if max_chars and len(paper_text) > max_chars:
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
                temperature=0.0,
                max_tokens=2000,
                seed=42  # For deterministic generation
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
        # Valid relation types (12-edge research-optimized set)
        valid_relations = {
            # Problem flow
            "causes", "motivates",
            # Solution flow
            "mitigates", "improves", "extends", "conflicts",
            # Structure
            "is-part-of", "implements",
            # Dependencies
            "requires", "enables",
            # Evidence/Validation
            "validates", "supports"
        }
        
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
        
        # Validate relation structure and types
        for i, relation in enumerate(hlg["Level2"]["Relations"]):
            if not all(k in relation for k in ["source", "target", "relation"]):
                raise ValueError(f"Relation {i}: must have source, target, and relation fields")
            
            rel_type = relation.get("relation", "")
            if rel_type not in valid_relations:
                raise ValueError(
                    f"Relation {i}: invalid relation type '{rel_type}'. "
                    f"Must be one of: {', '.join(sorted(valid_relations))}"
                )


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


