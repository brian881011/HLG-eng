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
        
        # Load prompt templates
        self.prompt_template = self._load_prompt_template()
        self.relations_prompt_template = self._load_prompt_template("prompts/find_relations.txt")
        self.inference_prompt_template = self._load_prompt_template("prompts/infer_context.txt")
        self.cross_paper_prompt_template = self._load_prompt_template("prompts/cross_paper_relations.txt")
    
    def _load_prompt_template(self, prompt_path: str = "prompts/paper_to_logicgraph.txt") -> str:
        """
        Load a prompt template from file.
        
        Args:
            prompt_path: Path to the prompt template file
        
        Returns:
            Prompt template as string
            
        Raises:
            FileNotFoundError: If prompt file is not found
        """
        try:
            with open(prompt_path, "r", encoding="utf-8") as f:
                template = f.read()
                if not template.strip():
                    raise ValueError(f"Prompt file {prompt_path} is empty")
                return template
        except FileNotFoundError:
            raise FileNotFoundError(
                f"Prompt template not found at '{prompt_path}'. "
                f"Please ensure the file exists."
            )
    
    def parse_paper(self, paper_text: str, max_chars: Optional[int] = None, enable_inference: bool = False) -> Dict:
        """
        Parse a research paper and extract hierarchical logic graph with confidence scores.
        Uses a two-pass (or three-pass) approach:
        1. Extract all nodes (concepts at Level 1, 2, 3)
        2. Find all relations between the nodes with confidence scores
        3. (Optional) Infer additional context nodes and relations
        
        Args:
            paper_text: Raw text from the research paper (ideally from section-aware extraction)
            max_chars: Optional max characters to send to LLM (for safety, though pdf_extractor
                      should handle this). If None, no additional truncation is applied.
            enable_inference: If True, runs Pass 3 to infer additional contextual nodes and relations
            
        Returns:
            Dictionary containing:
                - Hierarchical logic graph with confidence scores
                - Token usage information under '_token_usage' key
                - Inferred nodes and relations (if enable_inference=True)
        """
        # Optional additional truncation (mainly for safety/backward compatibility)
        if max_chars and len(paper_text) > max_chars:
            paper_text = paper_text[:max_chars] + "\n\n[...truncated...]"
        
        # PASS 1: Extract nodes
        nodes_data = self._extract_nodes(paper_text)
        
        # PASS 2: Find all relations between nodes (grounded in paper text)
        relations_data = self._find_relations(nodes_data, paper_text)
        
        # Combine Pass 1 & 2 results
        hlg_data = {
            "Level3": nodes_data.get("Level3", []),
            "Level2": {
                "Problem": nodes_data.get("Level2", {}).get("Problem", []),
                "Method": nodes_data.get("Level2", {}).get("Method", []),
                "Relations": relations_data.get("Relations", [])
            },
            "Level1": nodes_data.get("Level1", []),
            "overall_confidence": relations_data.get("overall_confidence", 0),
            "overall_explanation": relations_data.get("overall_explanation", ""),
            "_token_usage": {
                "pass1_prompt_tokens": nodes_data["_token_usage"]["prompt_tokens"],
                "pass1_completion_tokens": nodes_data["_token_usage"]["completion_tokens"],
                "pass2_prompt_tokens": relations_data["_token_usage"]["prompt_tokens"],
                "pass2_completion_tokens": relations_data["_token_usage"]["completion_tokens"],
                "prompt_tokens": nodes_data["_token_usage"]["prompt_tokens"] + relations_data["_token_usage"]["prompt_tokens"],
                "completion_tokens": nodes_data["_token_usage"]["completion_tokens"] + relations_data["_token_usage"]["completion_tokens"],
                "total_tokens": nodes_data["_token_usage"]["total_tokens"] + relations_data["_token_usage"]["total_tokens"]
            }
        }
        
        # PASS 3 (Optional): Infer contextual nodes and relations
        if enable_inference:
            inference_data = self._infer_context(hlg_data)
            
            # Add inferred elements to the graph
            hlg_data["InferredNodes"] = inference_data.get("InferredNodes", [])
            hlg_data["InferredRelations"] = inference_data.get("InferredRelations", [])
            hlg_data["inference_confidence"] = inference_data.get("overall_confidence", 0)
            hlg_data["inference_explanation"] = inference_data.get("overall_explanation", "")
            
            # Update token usage
            hlg_data["_token_usage"]["pass3_prompt_tokens"] = inference_data["_token_usage"]["prompt_tokens"]
            hlg_data["_token_usage"]["pass3_completion_tokens"] = inference_data["_token_usage"]["completion_tokens"]
            hlg_data["_token_usage"]["prompt_tokens"] += inference_data["_token_usage"]["prompt_tokens"]
            hlg_data["_token_usage"]["completion_tokens"] += inference_data["_token_usage"]["completion_tokens"]
            hlg_data["_token_usage"]["total_tokens"] += inference_data["_token_usage"]["total_tokens"]
        
        return hlg_data
    
    def _call_api_with_retry(self, messages: list, max_tokens: int = 2000, 
                            temperature: float = 0.0, max_retries: int = 3) -> str:
        """
        Call the API with retry logic for handling transient failures.
        
        Args:
            messages: List of message dicts for the API
            max_tokens: Maximum tokens to generate
            temperature: Temperature for generation
            max_retries: Maximum number of retry attempts
            
        Returns:
            Response content string
            
        Raises:
            Exception: If all retries fail
        """
        import time
        
        for attempt in range(max_retries):
            try:
                print(f"[DEBUG] API call attempt {attempt + 1}/{max_retries}")
                
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    extra_headers={
                        "HTTP-Referer": "https://github.com/yourusername/yourrepo",
                        "X-Title": "Paper Analysis Tool"
                    }
                )
                
                # Check if we got a valid response object
                if not response or not response.choices:
                    raise ValueError("Invalid API response: No choices returned")
                
                content = response.choices[0].message.content
                finish_reason = response.choices[0].finish_reason
                
                print(f"[DEBUG] API finish reason: {finish_reason}")
                print(f"[DEBUG] Response length: {len(content) if content else 0} characters")
                
                # Check if content is valid
                if not content or not content.strip():
                    raise ValueError(f"Empty response (finish_reason: {finish_reason})")
                
                # Check for corrupted/short responses
                if len(content) < 50 and not content.strip().startswith('{'):
                    raise ValueError(f"Corrupted/short response: {content[:200]}")
                
                # Return the response object for token usage tracking
                return response
                
            except Exception as e:
                print(f"[WARNING] API call attempt {attempt + 1} failed: {str(e)}")
                
                if attempt < max_retries - 1:
                    wait_time = (attempt + 1) * 2  # Exponential backoff: 2s, 4s, 6s
                    print(f"[DEBUG] Retrying in {wait_time} seconds...")
                    time.sleep(wait_time)
                else:
                    raise Exception(f"API call failed after {max_retries} attempts: {str(e)}")
    
    def _extract_nodes(self, paper_text: str) -> Dict:
        """
        PASS 1: Extract all nodes (concepts) from the paper.
        
        Args:
            paper_text: Raw text from the research paper
            
        Returns:
            Dictionary with Level1, Level2, Level3 nodes and token usage
        """
        # Construct the full prompt
        full_prompt = f"{self.prompt_template}\n\n---\n\nPaper Text:\n\n{paper_text}"
        
        try:
            # Call the LLM API with retry logic
            print(f"[DEBUG] Calling LLM API (Pass 1 - Nodes) with model: {self.model}")
            print(f"[DEBUG] Prompt length: {len(full_prompt)} characters")
            print(f"[DEBUG] Paper text length: {len(paper_text)} characters")
            
            response = self._call_api_with_retry(
                messages=[{"role": "user", "content": full_prompt}],
                max_tokens=2000,
                temperature=0.0,
                max_retries=3
            )
            
            # Extract the response content
            content = response.choices[0].message.content
            
            # Parse JSON from the response
            parsed_json = self._extract_json(content)
            
            # Validate basic structure (without relations)
            required_keys = ["Level3", "Level2", "Level1"]
            for key in required_keys:
                if key not in parsed_json:
                    raise ValueError(f"Missing required key: {key}")
            
            # Add token usage information
            parsed_json["_token_usage"] = {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens
            }
            
            return parsed_json
        
        except Exception as e:
            raise Exception(f"Error extracting nodes with LLM: {str(e)}")
    
    def _find_relations(self, nodes_data: Dict, paper_text: str) -> Dict:
        """
        PASS 2: Find all relations between the extracted nodes, grounded in paper text.
        
        Args:
            nodes_data: Dictionary containing Level1, Level2, Level3 nodes
            paper_text: Original paper text for grounding relations
            
        Returns:
            Dictionary with Relations array (with confidence scores) and token usage
        """
        # Format the nodes for the prompt
        nodes_text = f"""
Level 3 (Abstract Theoretical Concepts):
{chr(10).join(f"  - {node}" for node in nodes_data.get("Level3", []))}

Level 2 - Problems:
{chr(10).join(f"  - {node}" for node in nodes_data.get("Level2", {}).get("Problem", []))}

Level 2 - Methods:
{chr(10).join(f"  - {node}" for node in nodes_data.get("Level2", {}).get("Method", []))}

Level 1 (Concrete Techniques):
{chr(10).join(f"  - {node}" for node in nodes_data.get("Level1", []))}
"""
        
        # Construct the prompt with both nodes and paper text
        full_prompt = self.relations_prompt_template.replace("{nodes}", nodes_text)
        full_prompt = full_prompt.replace("{paper_text}", paper_text)
        
        try:
            # Call the LLM API with retry logic
            print(f"[DEBUG] Calling LLM API (Pass 2 - Relations) with model: {self.model}")
            
            response = self._call_api_with_retry(
                messages=[{"role": "user", "content": full_prompt}],
                max_tokens=3000,
                temperature=0.0,
                max_retries=3
            )
            
            # Extract the response
            content = response.choices[0].message.content
            
            # Parse JSON from the response
            parsed_json = self._extract_json(content)
            
            # Validate relations structure
            if "Relations" not in parsed_json:
                raise ValueError("Missing required key: Relations")
            
            if not isinstance(parsed_json["Relations"], list):
                raise ValueError("Relations must be a list")
            
            # Validate each relation
            for i, relation in enumerate(parsed_json["Relations"]):
                required_fields = ["source", "target", "relation", "confidence", "explanation"]
                if not all(k in relation for k in required_fields):
                    raise ValueError(
                        f"Relation {i}: must have source, target, relation, confidence, and explanation fields"
                    )
                
                # Validate confidence is within range
                confidence = relation.get("confidence")
                if not isinstance(confidence, (int, float)) or not (1 <= confidence <= 10):
                    raise ValueError(f"Relation {i}: confidence must be a number between 1 and 10")
            
            # Add token usage information
            parsed_json["_token_usage"] = {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens
            }
            
            return parsed_json
        
        except Exception as e:
            raise Exception(f"Error finding relations with LLM: {str(e)}")
    
    def _infer_context(self, hlg_data: Dict) -> Dict:
        """
        PASS 3: Infer additional contextual nodes and relations based on the existing graph.
        
        Args:
            hlg_data: Dictionary containing the complete graph from Pass 1 & 2
            
        Returns:
            Dictionary with InferredNodes and InferredRelations arrays (with confidence scores) and token usage
        """
        # Create a summary of the existing graph for the prompt
        graph_summary = f"""
NODES FROM PAPER:

Level 3 (Abstract Theoretical Concepts):
{chr(10).join(f"  - {node}" for node in hlg_data.get("Level3", []))}

Level 2 - Problems:
{chr(10).join(f"  - {node}" for node in hlg_data.get("Level2", {}).get("Problem", []))}

Level 2 - Methods:
{chr(10).join(f"  - {node}" for node in hlg_data.get("Level2", {}).get("Method", []))}

Level 1 (Concrete Techniques):
{chr(10).join(f"  - {node}" for node in hlg_data.get("Level1", []))}

RELATIONS FROM PAPER:

{chr(10).join(f"  - {rel.get('source')} --[{rel.get('relation')}]--> {rel.get('target')}" for rel in hlg_data.get("Level2", {}).get("Relations", []))}
"""
        
        # Construct the prompt
        full_prompt = self.inference_prompt_template.replace("{graph_summary}", graph_summary)
        
        try:
            # Call the LLM API with retry logic
            print(f"[DEBUG] Calling LLM API (Pass 3 - Inference) with model: {self.model}")
            
            response = self._call_api_with_retry(
                messages=[{"role": "user", "content": full_prompt}],
                max_tokens=3000,
                temperature=0.2,
                max_retries=3
            )
            
            # Extract the response
            content = response.choices[0].message.content
            
            # Parse JSON from the response
            parsed_json = self._extract_json(content)
            
            # Validate structure
            if "InferredNodes" not in parsed_json:
                raise ValueError("Missing required key: InferredNodes")
            
            if "InferredRelations" not in parsed_json:
                raise ValueError("Missing required key: InferredRelations")
            
            # Validate inferred nodes
            for i, node in enumerate(parsed_json["InferredNodes"]):
                required_fields = ["node", "level", "confidence", "explanation"]
                if not all(k in node for k in required_fields):
                    raise ValueError(
                        f"InferredNode {i}: must have node, level, confidence, and explanation fields"
                    )
                
                # Validate confidence
                confidence = node.get("confidence")
                if not isinstance(confidence, (int, float)) or not (1 <= confidence <= 10):
                    raise ValueError(f"InferredNode {i}: confidence must be a number between 1 and 10")
            
            # Validate inferred relations
            for i, relation in enumerate(parsed_json["InferredRelations"]):
                required_fields = ["source", "target", "relation", "confidence", "explanation"]
                if not all(k in relation for k in required_fields):
                    raise ValueError(
                        f"InferredRelation {i}: must have source, target, relation, confidence, and explanation fields"
                    )
                
                # Validate confidence
                confidence = relation.get("confidence")
                if not isinstance(confidence, (int, float)) or not (1 <= confidence <= 10):
                    raise ValueError(f"InferredRelation {i}: confidence must be a number between 1 and 10")
            
            # Add token usage information
            parsed_json["_token_usage"] = {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens
            }
            
            return parsed_json
        
        except Exception as e:
            raise Exception(f"Error inferring context with LLM: {str(e)}")
    
    def find_cross_paper_relations(self, papers: list) -> Dict:
        """
        PASS 4 (Multi-Paper Mode): Find relations between concepts from different papers.
        
        Args:
            papers: List of paper dictionaries, each containing:
                - id: paper identifier
                - name: paper filename
                - text: extracted paper text (for context)
                - hlg_data: HLG data from individual analysis
                
        Returns:
            Dictionary with cross-paper relations array (with confidence scores) and token usage
        """
        # Format papers data for the prompt
        papers_text = ""
        for paper in papers:
            hlg = paper['hlg_data']
            
            # Get paper abstract/intro (first 2000 chars for context)
            paper_excerpt = paper['text'][:2000] if len(paper['text']) > 2000 else paper['text']
            
            papers_text += f"""
========================================
PAPER ID: {paper['id']}
PAPER NAME: {paper['name']}
========================================

PAPER EXCERPT (for context):
{paper_excerpt}

EXTRACTED CONCEPTS:

Level 3 (Problems & Challenges):
{chr(10).join(f"  - {node}" for node in hlg.get("Level3", []))}

Level 2 - Problem Formulations:
{chr(10).join(f"  - {node}" for node in hlg.get("Level2", {}).get("Problem", []))}

Level 2 - Solution Approaches:
{chr(10).join(f"  - {node}" for node in hlg.get("Level2", {}).get("Method", []))}

Level 1 (Techniques & Implementations):
{chr(10).join(f"  - {node}" for node in hlg.get("Level1", []))}

"""
        
        # Construct the prompt
        full_prompt = self.cross_paper_prompt_template.replace("{papers_data}", papers_text.strip())
        
        try:
            # Call the LLM API with retry logic
            num_papers = len(papers)
            num_pairs = num_papers * (num_papers - 1) // 2
            print(f"[DEBUG] Calling LLM API (Pass 4 - Cross-Paper) with model: {self.model}")
            print(f"[DEBUG] Analyzing {num_papers} papers ({num_pairs} possible paper pairs)")
            
            response = self._call_api_with_retry(
                messages=[{"role": "user", "content": full_prompt}],
                max_tokens=4000,  # Increased to allow more comprehensive cross-paper analysis
                temperature=0.2,  # Slightly higher to explore more relation possibilities
                max_retries=3
            )
            
            # Extract the response
            content = response.choices[0].message.content
            
            # Parse JSON from the response
            parsed_json = self._extract_json(content)
            
            # Validate structure
            if "relations" not in parsed_json:
                raise ValueError("Missing required key: relations")
            
            if not isinstance(parsed_json["relations"], list):
                raise ValueError("relations must be a list")
            
            # Validate each cross-paper relation
            for i, relation in enumerate(parsed_json["relations"]):
                required_fields = ["source", "source_paper", "target", "target_paper", "relation", "confidence", "explanation"]
                if not all(k in relation for k in required_fields):
                    raise ValueError(
                        f"Cross-paper relation {i}: must have source, source_paper, target, target_paper, relation, confidence, and explanation fields"
                    )
                
                # Validate confidence
                confidence = relation.get("confidence")
                if not isinstance(confidence, (int, float)) or not (1 <= confidence <= 10):
                    raise ValueError(f"Cross-paper relation {i}: confidence must be a number between 1 and 10")
                
                # Validate that source_paper != target_paper
                if relation.get("source_paper") == relation.get("target_paper"):
                    raise ValueError(f"Cross-paper relation {i}: source_paper and target_paper must be different")
            
            # Add token usage information
            parsed_json["_token_usage"] = {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens
            }
            
            # Debug: Show coverage of paper pairs
            paper_ids = [p['id'] for p in papers]
            found_pairs = set()
            for rel in parsed_json.get("relations", []):
                src = rel.get("source_paper")
                tgt = rel.get("target_paper")
                # Normalize pair order for checking
                pair = tuple(sorted([src, tgt]))
                found_pairs.add(pair)
            
            all_pairs = set()
            for i in range(len(paper_ids)):
                for j in range(i + 1, len(paper_ids)):
                    all_pairs.add(tuple(sorted([paper_ids[i], paper_ids[j]])))
            
            missing_pairs = all_pairs - found_pairs
            print(f"[DEBUG] Cross-paper relations found between {len(found_pairs)} of {len(all_pairs)} possible paper pairs")
            if missing_pairs:
                print(f"[DEBUG] No relations found between: {', '.join([f'{p[0]}↔{p[1]}' for p in missing_pairs])}")
            
            return parsed_json
        
        except Exception as e:
            raise Exception(f"Error finding cross-paper relations with LLM: {str(e)}")
    
    def _extract_json(self, text: str) -> Dict:
        """
        Extract JSON from LLM response.
        
        Args:
            text: Response text that may contain JSON
            
        Returns:
            Parsed JSON dictionary
        """
        # Print debug info (first 500 chars of response)
        print(f"\n[DEBUG] LLM Response (first 500 chars):\n{text[:500]}\n")
        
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
            # Provide more detailed error message
            error_msg = (
                f"Failed to parse JSON from LLM response.\n"
                f"JSONDecodeError: {str(e)}\n"
                f"Model: {self.model}\n"
                f"Response length: {len(text)} characters\n"
                f"First 500 chars of response:\n{text[:500]}\n"
            )
            if len(text) > 500:
                error_msg += f"Last 200 chars of response:\n{text[-200:]}\n"
            
            raise ValueError(error_msg)
    
    def test_api_connection(self) -> bool:
        """
        Test the API connection with a simple request.
        
        Returns:
            True if the API is working, False otherwise
        """
        try:
            print(f"[API TEST] Testing connection to OpenRouter with model: {self.model}")
            print(f"[API TEST] API Key (first 10 chars): {self.api_key[:10]}...")
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "user", "content": "Reply with exactly this JSON: {\"status\": \"ok\"}"}
                ],
                temperature=0.0,
                max_tokens=50,
                extra_headers={
                    "HTTP-Referer": "https://github.com/yourusername/yourrepo",
                    "X-Title": "Paper Analysis Tool"
                }
            )
            
            content = response.choices[0].message.content
            finish_reason = response.choices[0].finish_reason
            
            print(f"[API TEST] Response received:")
            print(f"[API TEST] - Length: {len(content)} characters")
            print(f"[API TEST] - Finish reason: {finish_reason}")
            print(f"[API TEST] - Content: {content[:200]}")
            
            if content and len(content) > 0:
                print("[API TEST] [OK] API connection successful!")
                return True
            else:
                print("[API TEST] [FAIL] API returned empty response")
                return False
                
        except Exception as e:
            print(f"[API TEST] [ERROR] API connection failed: {str(e)}")
            import traceback
            traceback.print_exc()
            return False


if __name__ == "__main__":
    # Test the two-pass parser
    parser = LLMParser()
    
    test_text = """
    This paper introduces BETag, a novel approach for item tagging using behavior-enhanced 
    finetuning of large language models. We address the problem of sparse tag distribution 
    and unbalanced user behavior by employing low-rank parameter adaptation (LoRA) and 
    behavior-conditioned finetuning. Our method demonstrates significant improvements in 
    tag generation quality and diversity.
    """
    
    try:
        print("=" * 70)
        print("TWO-PASS LLM PARSER TEST")
        print("=" * 70)
        print("\nStarting analysis...\n")
        
        result = parser.parse_paper(test_text)
        
        # Display token usage (two-pass breakdown)
        if "_token_usage" in result:
            usage = result["_token_usage"]
            print("=" * 70)
            print("TOKEN USAGE (TWO-PASS)")
            print("=" * 70)
            print(f"\nPass 1 (Node Extraction):")
            print(f"  Prompt tokens:     {usage.get('pass1_prompt_tokens', 0):,}")
            print(f"  Completion tokens: {usage.get('pass1_completion_tokens', 0):,}")
            print(f"  Subtotal:          {usage.get('pass1_prompt_tokens', 0) + usage.get('pass1_completion_tokens', 0):,}")
            
            print(f"\nPass 2 (Relation Finding):")
            print(f"  Prompt tokens:     {usage.get('pass2_prompt_tokens', 0):,}")
            print(f"  Completion tokens: {usage.get('pass2_completion_tokens', 0):,}")
            print(f"  Subtotal:          {usage.get('pass2_prompt_tokens', 0) + usage.get('pass2_completion_tokens', 0):,}")
            
            print(f"\nTotal:")
            print(f"  Prompt tokens:     {usage['prompt_tokens']:,}")
            print(f"  Completion tokens: {usage['completion_tokens']:,}")
            print(f"  Total tokens:      {usage['total_tokens']:,}")
            print("=" * 70)
            print()
        
        # Display confidence scores summary
        print("=" * 70)
        print("CONFIDENCE SCORES")
        print("=" * 70)
        
        # Overall confidence
        if "overall_confidence" in result:
            print(f"\nOverall Analysis Confidence: {result['overall_confidence']}/10")
            print(f"Explanation: {result.get('overall_explanation', 'N/A')}")
        
        # Per-relation confidence
        if "Level2" in result and "Relations" in result["Level2"]:
            relations = result["Level2"]["Relations"]
            print(f"\n{len(relations)} Relations Found (ALL from LLM reasoning):\n")
            
            for i, rel in enumerate(relations, 1):
                confidence = rel.get('confidence', 'N/A')
                source = rel.get('source', 'N/A')
                target = rel.get('target', 'N/A')
                relation_type = rel.get('relation', 'N/A')
                explanation = rel.get('explanation', 'N/A')
                
                print(f"[{i}] {source} --[{relation_type}]--> {target}")
                print(f"    Confidence: {confidence}/10")
                print(f"    Explanation: {explanation}")
                print()
        
        print("=" * 70)
        print()
        
        # Display the full hierarchical logic graph JSON
        print("FULL JSON OUTPUT:")
        print(json.dumps(result, indent=2, ensure_ascii=False))
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()


