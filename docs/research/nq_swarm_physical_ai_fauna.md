# NQ SWARM / Physical AI research intake

Date: 2026-12-13. Source access: indexed video metadata and related reporting snippets only; no direct video playback or transcript available. Do not interpret this record as a complete video summary.

## Source provenance
- CNBC video: https://www.youtube.com/watch?v=djCVju_IQfg — indexed title Inside Amazon’s Team Building ‘Robots For Everyone’; Annie Palmer demonstration. Input URL had an appended crawl suffix, removed to recover the 11-character video ID.
- Related CNBC report, December 12, 2026: https://www.cnbc.com/2026/12/12/amazons-fauna-is-building-robots-for-everyone-its-still-early.html — original page could not be opened; indexed secondary summaries report wrong beverage selection and a dropped can. https://aiweekly.my/items/55654/amazon-s-fauna-wants-build-robots-for-everyone-humanoids-still-have-a-way-to-go
- Amazon job posting: https://www.amazon.jobs/en/jobs/10625027-sr-business-development-manager-fauna — indexed description identifies Sprout as a robotics developer platform.
- Fauna acquisition statement: https://faunarobotics.com/news/fauna-robotics-joins-amazon — indexed statement describes continued sales/support.

## Proposed XUNIA ontology (engineering interpretation, not Fauna architecture)
Source, Claim, Task, Object, Observation, CandidatePlan, SimulationRun, Verification, Approval, Outcome. Relations: Claim cites Source; Task targets Object; Observation supports identification; CandidatePlan proposes Task; SimulationRun evaluates CandidatePlan; Verification checks Outcome; Approval authorizes bounded simulation.

N: language-to-task parsing and uncertainty reporting. Perception: simulated object labels and poses, not a live camera. Planner: bounded symbolic actions with explicit preconditions. Q: optional classical quantum-circuit experiment, isolated from safety decisions; no evidence of quantum advantage or quantum use in Sprout. Verifier: independent deterministic checks of requested identity, grasp and placement. LLM: explanations, never direct motor commands. Red Panda: bounded retry after changed evidence; fail closed on uncertainty. THEGREENHOUSE: offline simulator, no hardware control, no credentials or external actions. No agent execution or model training performed by this research intake.

## Proposed acceptance benchmark
Synthetic scene containing three similarly shaped objects, one target; assess correct identification, abstention, simulated grip success, placement, wrong-object detection and recovery. Separate perception accuracy from action success. Include adversarial ambiguity, occlusion, unavailable target, dropped object, and exhausted retries. Compare conventional deterministic planning against any Q experiment on equal tasks and resource budgets. No physical deployment until independent safety and engineering review.

## Status
Research-only evidence record. No live robot, swarm execution, full transcript, or verified quantum speedup. Source claims need direct transcript review when available.