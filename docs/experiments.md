# Experiment guide

## Recorded deterministic example

Crosswind, Hard difficulty (Critical in the original exports), seeds 2, 42, 108 and 315. Both policies had a starting energy of 29 and 36 game actions. Source is the CLI and the shared engine.

| Seed | Shortest route | Cores | Energy left | Actions | Energy-aware route | Cores | Energy left | Actions |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Energy depleted | 3 | 0 | 25 | Extracted | 3 | 2 | 28 |
| 42 | Energy depleted | 3 | 0 | 25 | Extracted | 3 | 2 | 28 |
| 108 | Energy depleted | 3 | 0 | 25 | Extracted | 3 | 2 | 28 |
| 315 | Extracted | 3 | 2 | 28 | Extracted | 3 | 2 | 28 |

Both policies made zero invalid moves and zero model requests. Each run spent one additional tool call on its initial observation. Timing is machine-specific. Token usage is absent in demo mode.

A shortest path can take a hazard when multiple routes have the same number of steps. In the observed traces, starting orientation changed how the direct policy broke ties. The energy-aware policy looked at the full map and prioritized total energy. This comparison illustrates policy behavior only. Across these seeds, repeated orientations are possible because the map transforms have eight variants.

## Recorded NVIDIA prompt iteration

These results were collected before the app added an optional structured goal to tool calls. The [original release](https://github.com/btyj2005/Agent-Arena/tree/d3f5f4be4367858caeca2de486e378578213764c) matches the recorded prompt versions.

An initial Basic vs Basic pair on Crosswind, Easy (Survey in the original exports), seed 42 reached 18 tool calls per agent. Alpha logged six invalid actions and Beta logged nine before the provider rate-limited both runs. The initial traces show agents retrying blocked moves from the same coordinates. Those partial traces motivated the [revised strategy](../showcase/revised-strategy.txt), which tells the model to check neighboring tiles and remember blocked routes.

The paced follow-up paired Basic version `5b9aec478ebd` with Custom version `b23a48be69f7`. Both used NVIDIA Nemotron 3.5 Lightning, temperature 0.2, a 512-token response cap, a 15-second provider timeout, and per-agent caps of 64 model requests, 64 tool calls and 240 active seconds. Crosswind on Easy starts with 44 energy and 52 actions. The runner waited 3.5 seconds between paired turns in both trials.

| Seed | Profile | Result | Cores | Energy left | Actions | Invalid calls | Tools | Model requests | Active seconds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 42 | Basic | Energy depleted | 1 | 0 | 33 | 6 | 34 | 34 | 28.634 |
| 42 | Revised | Energy depleted | 1 | 0 | 36 | 9 | 37 | 38 | 37.578 |
| 108 | Basic | Energy depleted | 0 | 0 | 34 | 11 | 35 | 35 | 32.238 |
| 108 | Revised | Energy depleted | 0 | 0 | 44 | 23 | 45 | 45 | 38.046 |

Both profiles extracted in **0 of 2** missions. The original Basic profile recorded **17 invalid calls** across the two completed trials. The revision recorded **32**. Eight of its nine rejections on seed 42 were blocked movements, and 22 of 23 on seed 108 were blocked movements. The two paced pairs had zero API failures. The initial rate-limited pair is excluded from the success rate.

The revised wording did not reduce blocked movement in this sample. The sample is small, both sides used a single model, and the same layout family produced both seeds. The provider can select different actions on repeated requests. A follow-up could isolate the observation format or try additional layouts. Provider token counts and selected real tool calls are available in the [live evidence](../showcase/live-iteration-evidence.json).

Repeat the conditions with:

```powershell
.\.venv\Scripts\python.exe -m evaluation.runner --mode live --map Crosswind --difficulty Easy --seeds 42 108 --alpha Basic --beta Custom --beta-file showcase/revised-strategy.txt --out runs/live-iteration.json
```

## Reproducible live prompt iteration

1. Run initial trials with the Basic profile on paired seeds. Keep the model ID, endpoint, temperature, max tokens, tool set, difficulty and caps fixed.
2. Look for an observed behavior such as repeated blocked moves, failure to pick up a visible core or premature extraction attempts.
3. Edit one strategy instruction in a Custom profile to address the observed weakness.
4. Repeat the same seeds with Basic and Custom, optionally swapping position assignments in a second batch.
5. Compare the paired success outcomes and tool traces. Inspect energy, cores, actions, invalid actions, model requests and time rather than interpreting a single rate.
6. Report the model, prompt version, sample size, exclusions and how the instruction was changed.

Document and compare actual responses. An unrun experiment has no result. A small set of live trials cannot establish a generally better prompt. Identical map seeds do not control stochastic model responses.

Game failures and reached run limits are unsuccessful completed outcomes. Provider errors and interrupted runs are reported separately and excluded from the success-rate denominator. Token usage is the total of provider-supplied observations. The number of usage-bearing responses is available in the exports to make partial usage explicit. Execution time excludes visitor pauses. Keep your local custom prompt if you want to reproduce the exact version.
