# HLG Database Schema Proposal

## System
Research Logic Graph Extractor

---

# 1. Overview

This document defines a production-grade database schema for the Hierarchical Logic Graph (HLG) system.

The goal is to support:
- Multi-pass LLM extraction
- Structured reasoning (Problem → Formulation → Solution)
- Cross-paper comparison
- Subgraph retrieval
- Proposal generation

---

# 2. Architecture

## 3-Layer Design

1. Graph DB (Neo4j) — core logic + relationships  
2. Vector DB — semantic retrieval  
3. Document Store — raw + multi-pass outputs  

---

# 3. Graph Schema

## 3.1 HLGNode

Fields:
- id
- content
- level (1,2,3)
- type (Problem/Formulation/Solution)
- paper_id
- extraction_pass
- is_inferred
- confidence
- explanation
- embedding_id

---

## 3.2 Paper

Fields:
- id
- title
- authors
- year
- text_ref

---

## 3.3 Researcher

Fields:
- id
- name
- affiliation

---

## 3.4 GlobalConcept

Fields:
- id
- canonical_name
- embedding_id
- description

---

## 3.5 ReasoningPath (optional)

Fields:
- id
- nodes
- pattern
- confidence

---

# 4. Relationships

## LOGIC_EDGE

Fields:
- relation
- confidence
- explanation
- extraction_pass
- is_inferred
- paper_id

---

## Supported Relations

Cross-level:
- formulated_as
- solved_by

Within-level:
- improves
- extends
- conflicts

Dependencies:
- requires
- enables

Validation:
- validates
- supports

---

# 5. Vector DB

Embedding table:
- embedding_id
- node_id
- vector
- level
- type
- paper_id

---

# 6. Document Store

## Document
- doc_id
- paper_id
- raw_text
- sections

## Pass Outputs
Pass 1: nodes  
Pass 2: relations  
Pass 3: inferred nodes/relations  

---

# 7. Query Design

Semantic retrieval:
Query → embeddings → nodes

Graph expansion:
MATCH (n)-[r]->(m)

Filtering:
- confidence >= threshold
- is_inferred flag

---

# 8. Indexing

- Node id index
- Paper id index
- Level index

Vector index:
- HNSW

---

# 9. Extensions

- Evaluation layer
- Proposal storage
- Temporal tracking

---

# 10. Summary

This schema enables:
- Structured reasoning storage
- Provenance tracking
- Cross-document intelligence
- Graph-based retrieval

It transforms the system into a reasoning-aware knowledge graph.
