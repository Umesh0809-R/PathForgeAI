# CareerSphere AI — Academic Artificial Intelligence Documentation & Viva Guide

## 1. Problem Statement
University students and early-career job seekers manage career planning, skill gap identification, resume tailoring, academic reading, and daily time management across disconnected tools. Conventional student portals act as passive CRUD databases: they store grades, book catalogs, or to-do lists without reasoning over how a student's skills relate to live job market requirements, which textbooks close specific technical gaps, or how daily study hours should be prioritized around deadlines and career goals.

## 2. Objectives
1. Design and implement an **autonomous Multi-Agent AI System** in Python with four specialized intelligent agents coordinated by a **Central AI Coordinator**.
2. Demonstrate formal AI agent properties: **Perception, Reasoning, Decision-Making, Autonomy, Goal-Based Behavior, and Feedback Adaptation**.
3. Implement real local Machine Learning, NLP, Rule-Based Expert Systems, Content-Based Filtering, and Utility-Based Decision-Making without relying on external paid LLM APIs.
4. Provide explainable outputs (XAI) across career paths, resume matching, library recommendations, and task prioritization backed by persistent SQLite storage.

## 3. Proposed System
**CareerSphere AI** unifies four domain-intelligent agents around a shared SQLite knowledge base:
- **Central AI Coordinator (`CentralCoordinator`)**: Classifies user intent via a local TF-IDF + Logistic Regression model, routes queries to single or multiple agents, executes the 6-step cross-agent pipeline, and maintains student readiness snapshots.
- **CareerPilot (`CareerPilotAgent`)**: Combines forward-chaining expert rules, a Scikit-learn `DecisionTreeClassifier`, and weighted skill-gap analysis to rank career tracks and generate 3-phase learning roadmaps.
- **JobMatch AI (`JobMatchAgent`)**: Parses PDF resumes via `pypdf`, extracts canonical technical/soft skills, computes TF-IDF cosine similarity + required/preferred skill coverage + experience/education fit, and explains why a job is a strong or weak match.
- **LibraryBot (`LibraryBotAgent`)**: Recommends technical textbooks using TF-IDF cosine similarity and missing-skill overlap, tracks borrowing/returns, and suggests content-similar available substitutes when a book is out of stock.
- **TaskGenie (`TaskGenieAgent`)**: Ranks tasks using a multi-attribute utility function and packs them into a 7-day capacity-constrained weekly schedule while detecting overdue items.

## 4. Limitations of Existing Systems
- **Siloed CRUD Apps**: To-do lists do not know career skill gaps; library catalogs do not read resumes or target roles.
- **Opaque Scoring**: Generic portals rarely explain *why* a job match is low or *which* rules/features drove a career suggestion.
- **Static Sorting**: Standard task managers sort only by date, ignoring career goal alignment and workload capacity overflow.

## 5. Intelligent Agent Architecture
Every agent inherits from `BaseAgent` (`agents/base_agent.py`) and follows the **PEAS** (Performance, Environment, Actuators, Sensors) and **Perception → Reasoning → Decision → Action** cycle:
- **Sensors / Perception**: Reads SQLite tables (`student_profiles`, `skills`, `resumes`, `tasks`, `books`, `job_descriptions`, `user_feedback`) and live user inputs (PDF uploads, queries, JD text).
- **Reasoning**: Executes domain ML/NLP/utility algorithms.
- **Actuators / Action**: Persists roadmaps, task schedules, job match evaluations, borrow records, progress snapshots, and structured trace logs to `agent_activity_logs`.

## 6. Multi-Agent Communication & Cross-Agent Workflow
```mermaid
flowchart TD
    U[Student / User Interface] --> CC[Central AI Coordinator]
    CC -->|Intent Routing & Profile Context| CP[CareerPilot Agent]
    CC -->|Target Role & Resume| JM[JobMatch AI Agent]
    CC -->|Combined Missing Skills| LB[LibraryBot Agent]
    CC -->|Roadmap & Skill Priorities| TG[TaskGenie Agent]

    CP -->|Target Career & Missing Skills| CC
    JM -->|Industry Skill Gaps & Job Scores| CC
    LB -->|Matched Books & Substitutes| CC
    TG -->|Utility-Ranked 7-Day Schedule| CC

    CC <--> DB[(SQLite Shared Knowledge Base)]
    CC -->|Unified Plan & Progress Update| U
```

### 6-Step Integrated Pipeline
1. **Step 1 (CareerPilot)**: Evaluates current skills vs target career requirements -> outputs career missing skills.
2. **Step 2 (JobMatch AI)**: Inspects industry job postings aligned with the target career -> extracts industry-demanded skill gaps.
3. **Step 3 (LibraryBot)**: Combines career + industry gaps -> retrieves top books via TF-IDF + skill overlap.
4. **Step 4 (TaskGenie)**: Converts missing skills and top book chapters into tasks and builds a capacity-constrained 7-day schedule.
5. **Step 5 (Central Coordinator)**: Computes integrated Readiness Score `0.45*Career + 0.35*JobMatch + 0.20*TaskCompletion`, persists a `progress_records` snapshot, and recommends the single next best action.
6. **Step 6 (Feedback & Progress Loop)**: Completing a task updates skill proficiency and triggers `sync_after_progress_update()` to refresh recommendations across all agents.

## 7. Data Flow Diagram
```mermaid
flowchart LR
    PDF[PDF Resume] -->|pypdf| EXT[Skill & Entity Extractor]
    EXT -->|Canonical Skills| DB[(SQLite DB)]
    USER[Profile & Interests] --> DB
    DB --> CP[CareerPilot: Rules + Decision Tree]
    DB --> JM[JobMatch AI: TF-IDF + Cosine]
    DB --> LB[LibraryBot: Content Recommender]
    DB --> TG[TaskGenie: Utility + Bin Packing]
    FB[User Feedback] --> FBE[FeedbackEngine Weight Deltas]
    FBE --> CP
    FBE --> JM
    FBE --> LB
    FBE --> TG
    CP & JM & LB & TG --> LOG[(agent_activity_logs)]
```

## 8. Goal-Based Agent Implementation (CareerPilot)
CareerPilot models the student's target role (e.g., *Machine Learning Engineer*) as a goal state $G$ defined by weighted skill proficiencies $(s_i, w_i, p_i^{req})$. Given current state $S$, the agent identifies the difference set $G \setminus S$ and synthesizes a 3-phase sequence of sub-goals (Foundations → Applied Frameworks → Industry Readiness & Certifications) persisted in `learning_roadmaps`.

## 9. Utility-Based Agent Implementation (TaskGenie)
TaskGenie evaluates each pending task $t$ with a multi-attribute utility function $U(t) \in [0, 100]$:

$$U(t) = 100 \times \left( 0.35 \cdot u_{\text{urgency}}(t) + 0.30 \cdot u_{\text{importance}}(t) + 0.25 \cdot u_{\text{goal}}(t) + 0.10 \cdot u_{\text{effort}}(t) \right) + \beta_{\text{feedback}}$$

- **Urgency**: Piecewise deadline decay; overdue tasks ($d < 0$) receive $0.95 + 0.01 \cdot \min(5, |d|)$.
- **Importance**: Weighted blend of user 1–5 importance rating and priority label multiplier (`Critical=1.0`, `High=0.80`, `Medium=0.55`, `Low=0.30`).
- **Goal Alignment**: $1.0$ if `related_skill` belongs to the student's target career skill set.
- **Constraint-Based Scheduler**: Greedily packs ranked tasks across 7 days respecting `daily_study_hours`, splitting multi-hour tasks across consecutive days and emitting capacity overflow warnings when weekly demand exceeds budget.

## 10. Natural Language Processing (NLP) Implementation
- **Text Preprocessing (`utils/text_processor.py`)**: Symbol-preserving normalization (`c++` → `cplusplus`, `ci/cd` → `cicd`, `scikit-learn` → `scikitlearn`), regex tokenization, and stopword removal (NLTK stopwords with offline fallback).
- **Entity & Skill Extraction (`ai_engine/skill_extractor.py`)**: Boundary-aware regex taxonomy covering 35+ canonical technical, domain, tool, and soft skills plus alias resolution (`sklearn` → `Scikit-Learn`, `postgresql` → `SQL`), alongside section-aware resume parsing for Education, Experience, and Projects.
- **TF-IDF & Cosine Similarity**: Used in JobMatch AI (resume vs JD text), LibraryBot (query/missing-skills vs book corpus + out-of-stock book similarity), and IntentClassifier (1–2 gram TF-IDF features).

## 11. Machine Learning Algorithms
1. **Decision Tree Classifier (`sklearn.tree.DecisionTreeClassifier`)** in `CareerRecommendationEngine`: Trained locally over a feature vector combining normalized skill proficiencies, interest indicators, education rank, and experience years (`max_depth=8`). Exposes both predicted class probabilities and the exact root-to-leaf decision path (`get_decision_path_explanation`).
2. **Multiclass Logistic Regression (`sklearn.linear_model.LogisticRegression`)** in `IntentClassifier`: Classifies natural-language assistant prompts into 7 intents (`career_guidance`, `skill_gap`, `book_recommendation`, `job_matching`, `task_scheduling`, `integrated_plan`, `progress_summary`) and routes them to the proper agent(s).

## 12. Recommendation & Matching Mechanisms
- **Career Composite Score**:
  $$\text{CareerScore} = 0.50 \cdot \text{WeightedSkillMatch} + 0.30 \cdot \text{ExpertRuleScore} + 0.20 \cdot \text{DecisionTreeProb} + \Delta_{\text{feedback}}$$
- **Job Compatibility Score**:
  $$\text{JobScore} = 100 \cdot (0.40 \cdot \text{TFIDF}_{\cos} + 0.40 \cdot \text{ReqSkillCov} + 0.10 \cdot \text{PrefSkillCov} + 0.10 \cdot \text{ExpEduFit}) + \Delta_{\text{feedback}}$$
- **Book Relevance Score**: Combines TF-IDF cosine similarity (0.50), target missing-skill coverage (0.35), availability bonus, rating, and feedback adjustment.

## 13. Adaptive Feedback Mechanism
`FeedbackEngine` (`ai_engine/feedback_engine.py`) records explicit thumbs-up/down ratings in `user_feedback` and computes bounded personalization deltas $\Delta \in [-10, +10]$ per `(student_id, agent_name, target_type, target_label)`. Future executions of CareerPilot, JobMatch AI, LibraryBot, and TaskGenie incorporate these deltas immediately.

## 14. Testing Results Summary
All unit, integration, and end-to-end tests live in `tests/`:
- `tests/test_database.py`: Verifies 16-table schema creation, foreign keys, idempotent seeding, and cross-restart persistence.
- `tests/test_ai_engine.py`: Verifies canonical skill extraction, 7-intent classification accuracy, explainable job match separation, utility-based task ordering, overdue detection, and feedback delta learning.
- `tests/test_agents.py`: Verifies all 12 end-to-end functional scenarios including PyPDF generation/extraction, book borrowing/return, task completion skill boosting, and the 6-step cross-agent workflow.

## 15. Limitations & Future Enhancements
- **Current Limitations**: Uses a curated 35-skill taxonomy and 8 career tracks; PDF parsing targets text-selectable PDFs (scanned image PDFs would require OCR such as Tesseract).
- **Future Enhancements**: Add optional OCR for scanned resumes, live job board RSS/API connectors, collaborative filtering across student cohorts, and optional local/cloud LLM summarization on top of the existing deterministic AI core.

## 16. Viva Quick-Reference Questions
| Viva Question | Direct Answer in Codebase |
|---|---|
| *How does TaskGenie avoid simple deadline sorting?* | `TaskDecisionEngine.compute_utility()` combines urgency, importance, career goal skill alignment, and effort efficiency into a 0–100 utility score, then packs tasks into `daily_study_hours` constraints. |
| *How does JobMatch AI explain a low score?* | `JobMatchingEngine.match()` decomposes the score into TF-IDF cosine similarity, required skill coverage %, preferred skill coverage %, and experience/education fit, listing exact matched and missing skills. |
| *What happens if a recommended book is unavailable?* | `LibraryBotAgent.borrow_book()` and `BookRecommendationEngine.find_alternatives()` run book-to-book TF-IDF cosine similarity to suggest the closest available substitutes. |
| *How do agents share knowledge?* | Through the SQLite relational database (`skills`, `learning_roadmaps`, `job_matches`, `tasks`, `progress_records`) orchestrated by `CentralCoordinator.run_integrated_career_workflow()`. |
