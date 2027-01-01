# Learning workflow

```mermaid
flowchart LR
 A[Load profile and history] --> B[Find due revision and prerequisites]
 B --> C[Build capacity-limited plan]
 C --> D[Study / practice]
 D --> E[Deterministic grading]
 E --> F[Store attempts]
 F --> G[Recalculate mastery]
 G --> H[Schedule revision]
 H --> C
```

The initial mastery weights are 40% recent accuracy, 25% historical accuracy, 20% revision recall quality and 15% time efficiency, renormalized for missing data. Mastery requires at least five distinct answered questions. Time efficiency uses a 120-second baseline and assigns zero for incorrect timed responses. The 1/3/7/15/30-day revision stages advance after adequate recall or reset after poor recall. These are heuristics, not official exam standards; they are constants in this MVP. Assessment attempts and notes persist across application restarts. Automated actions on grading are deterministic. No claim is made that Gemini can independently execute arbitrary multi-step plans.
