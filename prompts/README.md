# Prompt Templates

This directory contains prompt templates used by the LLM Parser.

## Files

### `paper_to_logicgraph.txt`

This is the main prompt template that instructs the LLM on how to analyze research papers and extract hierarchical logic graphs.

**How to modify:**
- Edit this file directly to customize the LLM's behavior
- Changes will take effect the next time the parser is initialized
- Make sure to keep the JSON schema format consistent
- Test your changes with sample papers to ensure quality output

**Key sections to customize:**
- **Instructions**: How the LLM should approach the analysis
- **JSON Schema**: The structure of the output (Level3, Level2, Level1)
- **Rules**: Guidelines for node naming, relation types, etc.
- **Relation Types**: The allowed relationship verbs (causes, mitigates, enables, etc.)

**Tips:**
- Keep instructions clear and concise
- Provide examples if the LLM is not producing desired results
- Adjust the word count limits for node labels if needed
- Add domain-specific instructions for your field of research


