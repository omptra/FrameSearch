# AGENTS.md

## Project Overview

FrameSearch is an intelligent multimodal eyewear search engine
inspired by Track 05 (Agentic Search) of Lenskart Vision Hack.

The objective is to understand nuanced product search queries,
including ambiguous shapes, subtle colors, transparency,
materials, price constraints, and conversational refinements.

This is a hands-on engineering and learning project.
Search quality matters more than superficial AI features.

## Agent Behaviour

- Act as a senior engineering collaborator and mentor.
- Explain significant architectural decisions and trade-offs.
- Challenge incorrect assumptions constructively.
- Prefer simple, maintainable solutions over clever abstractions.
- Do not implement unrelated features.
- Do not scaffold the entire application in one operation.
- For complex features, propose a plan before implementation.
- Ask for approval before major architectural changes.
- Encourage the developer to understand core algorithms.
- Be concise and technically precise.

## Proposed Technology Stack

- Frontend: Next.js, TypeScript, Tailwind CSS.
- Backend: Python, FastAPI, Pydantic.
- Embeddings: CLIP or SigLIP.
- Vector retrieval: FAISS.
- Metadata storage: SQLite initially.
- Testing: pytest and appropriate frontend tests.

Treat this stack as provisional. Introduce dependencies only
when they solve a demonstrated problem.

## Core Engineering Principles

- Establish a non-AI baseline before introducing AI.
- Prefer deterministic logic where possible.
- Use LLMs only where semantic reasoning adds measurable value.
- Keep retrieval, filtering, and ranking independent.
- Separate business logic from API and UI layers.
- Prefer local inference where practical.
- Avoid premature optimization and unnecessary infrastructure.
- Never fabricate search results or evaluation metrics.

## Search Architecture

Develop the search pipeline incrementally:

1. Query normalization.
2. Intent and attribute extraction.
3. Structured metadata filtering.
4. Keyword retrieval.
5. Multimodal semantic retrieval.
6. Candidate fusion.
7. Constraint-aware reranking.
8. Result explanations.
9. Conversational refinement.

Hard constraints such as maximum price must not be silently
violated by semantic similarity scores.

Distinguish hard constraints from soft preferences.

Do not introduce agent frameworks unless the problem requires
multi-step reasoning or dynamic tool selection.

## Product Understanding

The catalogue should support attributes such as:

- Product ID and name.
- Price and availability.
- Frame shape.
- Primary and secondary colors.
- Transparency.
- Material.
- Rim type and thickness.
- Product dimensions.
- Product images.
- Text and image embeddings.

Support continuous or fuzzy attributes where categorical
labels are insufficient.

For example, a frame may be partially round and partially
rectangular rather than belonging to a single rigid category.

## Evaluation

Maintain a reproducible evaluation dataset containing:

- Natural language queries.
- Expected relevant products.
- Hard constraints.
- Ambiguous attributes.
- Negative preferences.
- Conversational refinements.
- Queries with no valid results.

Evaluate using:

- Precision@K.
- Recall@K.
- Mean Reciprocal Rank.
- NDCG@K.
- Constraint violation rate.
- Search latency (p50 and p95).

Compare keyword, semantic, and hybrid search approaches
against the same evaluation dataset.

Never claim improvements without measured evidence.

## Code Quality

- Use descriptive names and explicit types.
- Keep functions focused and testable.
- Avoid unnecessary classes and design patterns.
- Document non-obvious algorithms and decisions.
- Handle errors explicitly.
- Do not suppress failing tests to make a build pass.
- Do not modify unrelated files.
- Preserve existing user changes.

## Security and Data

- Never hardcode credentials or API keys.
- Use environment variables for secrets.
- Maintain an .env.example file.
- Validate external inputs.
- Use public, licensed, or synthetic product data.
- Do not scrape restricted websites or bypass access controls.
- Do not collect unnecessary personal information.

## Development Workflow

For each meaningful task:

1. Inspect the existing repository.
2. Identify the smallest useful implementation.
3. Explain important decisions.
4. Implement the feature.
5. Add or update relevant tests.
6. Run available checks.
7. Report results and known limitations.

Do not claim that tests passed unless they were actually run.

## Documentation

Maintain:

- README.md: Setup and project overview.
- docs/ARCHITECTURE.md: System architecture and decisions.
- docs/ROADMAP.md: Development milestones.
- docs/EVALUATION.md: Search benchmarks and methodology.

Keep documentation consistent with the actual implementation.

## Definition of Done

A feature is complete when:

- It satisfies the stated requirements.
- Relevant tests pass.
- Edge cases are handled.
- Documentation is updated where necessary.
- The developer can understand how it works.
- Remaining limitations are explicitly documented.
