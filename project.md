You are a senior Python backend architect and AI system designer.
Build a production-grade SaaS Memory System (Memory OS).

🧠 System Name

Memory Center (Enterprise Edition)

⸻

🎯 Goal

This is NOT a simple memory storage system.

It MUST implement:
	1.	Memory Extraction
	2.	Memory Deduplication
	3.	Memory Compression (IMPORTANT)
	4.	Temporal Decay (IMPORTANT)
	5.	Behavior Modeling (IMPORTANT)

⸻

🧩 Memory Layers

Only two layers:
	•	Global Memory (user-level)
	•	Task Memory (task workspace)

⸻

🧠 Memory Architecture (CRITICAL)

You MUST implement 3-level abstraction:

1. Memory Event (raw)
	•	raw user input
	•	short-lived

2. Memory Pattern
	•	compressed repeated behavior
	•	medium-term

3. Memory Profile
	•	long-term stable traits
	•	highest priority

⸻

🧠 Memory Compression

Implement:

```
event → pattern → profile
```

Requirements:
	•	Detect repeated events
	•	Cluster similar events (use embeddings)
	•	Generate higher-level summaries using small LLM

Example:

“eat chicken daily” → “high protein diet preference”

⸻

⏳ Temporal Decay

Each memory must have decay:

```
decay_score = exp(-λ * time_diff)
```

Final ranking:

```
final_score = similarity * importance_score * decay_score
```


🧬 Behavior Modeling

Implement a background job:
	•	Analyze memory patterns
	•	Generate user traits

Example output:

```
{
  "traits": [
    "fitness-oriented",
    "health-conscious"
  ]
}
```

🗄️ Storage

MySQL
	•	tenants
	•	users
	•	tasks
	•	memory metadata
	•	patterns
	•	profiles

PostgreSQL + pgvector
	•	embeddings
	•	similarity search

⸻

⚙️ Memory Engine Modules

Implement:
```
class MemoryAgent:
    extract()
    summarize()
    classify()

class MemoryCompressor:
    cluster_events()
    generate_patterns()
    promote_to_profile()

class DecayEngine:
    compute_decay()

class BehaviorModeler:
    build_user_traits()
```

Memory Write Flow

```
User Input
  → Extract
  → Deduplicate
  → Store Event
  → Compress → Pattern/Profile
```


Query Flow
```
Query
  → Embedding
  → Retrieve:
       - profile
       - pattern
       - event
  → Apply decay
  → Rank
```

🧱 Tech Stack
	•	Python
	•	FastAPI
	•	SQLAlchemy (MySQL)
	•	asyncpg (PostgreSQL)
	•	pgvector
	•	Redis (optional cache)
	•	Celery / Background Jobs

⸻

📦 Output

Generate:
	1.	Full project code
	2.	DB schema
	3.	Memory Engine implementation
	4.	Background job system
	5.	Example usage
	6.	README

⸻

⚠️ Constraints
	•	DO NOT use mem0 library
	•	MUST implement compression, decay, behavior modeling
	•	Code must be modular and production-ready

⸻

Now generate the full system.