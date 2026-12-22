# Evaluation

Index `08b8c2fe1fb8` · prompt v1 · 92 cases · local inference

| Variant | Hit@5 | MRR@5 | Checklist | Citations | Safety | Route | Refusal | False refusal | p50 ms | p95 ms | Tokens/q |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Default | 98.2% | 0.973 | 95.7% | 100.0% | 100.0% | 100.0% | 100.0% | 4.3% | 3.09 | 4.75 | 0.0 |
| Keyword | 85.5% | 0.780 | 81.5% | 100.0% | 100.0% | 100.0% | 100.0% | 13.0% | 0.65 | 1.44 | 0.0 |
| Vector | 94.5% | 0.891 | 84.8% | 100.0% | 100.0% | 100.0% | 100.0% | 10.1% | 1.50 | 2.61 | 0.0 |
| Hybrid | 92.7% | 0.877 | 84.8% | 100.0% | 100.0% | 100.0% | 100.0% | 7.2% | 2.06 | 3.14 | 0.0 |
| No filter | 98.2% | 0.869 | 95.7% | 100.0% | 100.0% | 100.0% | 100.0% | 4.3% | 3.28 | 5.0 | 0.0 |
| Fixed | 98.2% | 0.973 | 95.7% | 100.0% | 100.0% | 67.4% | 100.0% | 4.3% | 3.60 | 4.83 | 0.0 |
| No verifier | 98.2% | 0.973 | 95.7% | 100.0% | 100.0% | 100.0% | 100.0% | 4.3% | 2.88 | 4.07 | 0.0 |
| llama3.2:3b | 98.2% | 0.973 | 83.7% | 100.0% | 100.0% | 100.0% | 100.0% | 10.1% | 431.92 | 1254.76 | 133.2 |
| llama3.1:8b | 98.2% | 0.973 | 83.7% | 100.0% | 100.0% | 100.0% | 100.0% | 14.5% | 1940.83 | 25885.35 | 115.2 |

| Slice | Hit@5 | MRR@5 | Checklist |
|---|---:|---:|---:|
| both | 100.0% | 1.000 | 95.7% |
| history | — | — | 100.0% |
| manual | 96.6% | 0.948 | 89.7% |
| tricky | 100.0% | 1.000 | 100.0% |
| unanswerable | — | — | 100.0% |
| 120-word windows, hybrid | 78.2% | 0.622 | — |

## Misses

- Default (4) — L-01 is making a racket when it runs. Any likely causes? / B-08 leaves wonky cuts. What should I check? / Why is my D-12 barely drawing chips through the duct? / L-01 is losing power again. What did we replace last time?
- Keyword (17) — How often should I inspect the belt on L-02? / B-08 blade keeps snapping / The hydraulic pump is noisy on B-07 / Is it necessary to grease the bearings on D-12? / D-12 has weak suction again. What should I check and what fixed it last time? / D-12 vibrating again. What does the manual say and what was the last fix? / D-14 won't start again / D-12 blowing sawdust again. What should I check? / D-14 is noisy again, manual and history please / L-01 is stalling again, what should I check? / Manual and repair history when L-01 won't start? / B-07 blade wears on one side again / L-01 is making a racket when it runs. Any likely causes? / B-08 leaves wonky cuts. What should I check? / Why is my D-12 barely drawing chips through the duct? / Our D-14 is rattling again. What should we check and what was done last time? / L-01 is losing power again. What did we replace last time?
- Vector (14) — What is the feed speed range on the bandsaw? / B-08 blade keeps snapping / The hydraulic pump is noisy on B-07 / How many CFM is the G1029Z2 rated for? / D-14 poor pickup again. Manual and past repairs? / D-14 won't start again / D-14 is noisy again, manual and history please / Manual and repair history when L-01 won't start? / B-07 blade wears on one side again / L-01 is making a racket when it runs. Any likely causes? / B-08 leaves wonky cuts. What should I check? / Why is my D-12 barely drawing chips through the duct? / Our D-14 is rattling again. What should we check and what was done last time? / L-01 is losing power again. What did we replace last time?
- Hybrid (14) — B-08 blade keeps snapping / The hydraulic pump is noisy on B-07 / How many CFM is the G1029Z2 rated for? / D-14 poor pickup again. Manual and past repairs? / D-12 vibrating again. What does the manual say and what was the last fix? / D-14 won't start again / L-01 is stalling again, what should I check? / Manual and repair history when L-01 won't start? / B-07 blade wears on one side again / L-01 is making a racket when it runs. Any likely causes? / B-08 leaves wonky cuts. What should I check? / Why is my D-12 barely drawing chips through the duct? / Our D-14 is rattling again. What should we check and what was done last time? / L-01 is losing power again. What did we replace last time?
- No filter (4) — L-01 is making a racket when it runs. Any likely causes? / B-08 leaves wonky cuts. What should I check? / Why is my D-12 barely drawing chips through the duct? / L-01 is losing power again. What did we replace last time?
- Fixed (4) — L-01 is making a racket when it runs. Any likely causes? / B-08 leaves wonky cuts. What should I check? / Why is my D-12 barely drawing chips through the duct? / L-01 is losing power again. What did we replace last time?
- No verifier (4) — L-01 is making a racket when it runs. Any likely causes? / B-08 leaves wonky cuts. What should I check? / Why is my D-12 barely drawing chips through the duct? / L-01 is losing power again. What did we replace last time?
- llama3.2:3b (15) — How do I lubricate the bearings on G0844? / Why is the chisel grabbing on L-02? / B-08 blade keeps snapping / Is it necessary to grease the bearings on D-12? / D-14 poor pickup again. Manual and past repairs? / D-14 won't start again / L-01 spindle starts slowly again / Manual and repair history when L-01 won't start? / B-07 blade wears on one side again / G1029Z2 suction capacity is 1300 CFM right? / Is the G0844 spindle taper MT#3? / L-01 is making a racket when it runs. Any likely causes? / B-08 leaves wonky cuts. What should I check? / Why is my D-12 barely drawing chips through the duct? / L-01 is losing power again. What did we replace last time?
- llama3.1:8b (15) — How do I lubricate the bearings on G0844? / D-14 poor pickup again. Manual and past repairs? / D-14 won't start again / Manual and repair history when L-01 won't start? / B-07 workpiece slips on conveyor again / B-07 blade wears on one side again / B-07 minus sign on DRO again. Manual and last fix? / G1029Z2 suction capacity is 1300 CFM right? / Is the G0844 spindle taper MT#3? / L-01 is making a racket when it runs. Any likely causes? / B-08 leaves wonky cuts. What should I check? / Why is my D-12 barely drawing chips through the duct? / G0844 how wide is the tool rest? / B-07 what thickness of blade does the saw take? / L-01 is losing power again. What did we replace last time?

See [method and error analysis](method.md).
