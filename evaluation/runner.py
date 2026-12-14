"""Command-line paired experiments with seed control and exportable traces."""
import argparse
import json
import os
from pathlib import Path
from time import sleep

from evaluation.experiment import DEFAULT_LIMITS, DEMO, LIVE, Experiment, PairConfig
from agents.run import Limits
from evaluation.metrics import as_csv, comparison_rows, success_summary
from agents.nvidia import ModelConfig
from game.maps import DIFFICULTIES, LAYOUTS, difficulty_name
from prompts.profiles import PROFILES


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("demo", "live"), default="demo")
    parser.add_argument("--map", choices=LAYOUTS, default="Crosswind")
    parser.add_argument("--difficulty", type=difficulty_name, choices=DIFFICULTIES, default="Normal")
    parser.add_argument("--seeds", nargs="+", type=int, default=[42, 108, 315])
    parser.add_argument("--alpha", choices=PROFILES, default="Basic")
    parser.add_argument("--beta", choices=PROFILES, default="Engineered")
    parser.add_argument("--alpha-file", type=Path)
    parser.add_argument("--beta-file", type=Path)
    parser.add_argument("--model-call-cap", type=int, default=DEFAULT_LIMITS.model_calls)
    parser.add_argument("--pace-seconds", type=float, default=3.5,
                        help="Seconds between live paired turns, outside each agent's active-time measurement.")
    parser.add_argument("--out", type=Path, default=Path("runs/pairs.json"))
    args = parser.parse_args()
    if len(args.seeds) > 10 or any(not 0 <= seed <= 999_999 for seed in args.seeds):
        parser.error("Use up to 10 seeds between 0 and 999999.")
    if args.out.suffix.lower() != ".json":
        parser.error("--out must be a .json file.")
    if not 0 <= args.pace_seconds <= 30:
        parser.error("--pace-seconds must be between 0 and 30.")
    mode = LIVE if args.mode == "live" else DEMO
    model = ModelConfig.from_env()
    api_key = os.getenv("NVIDIA_API_KEY", "") if mode == LIVE else ""
    if mode == LIVE and not api_key:
        parser.error("Set NVIDIA_API_KEY in the environment or a local .env before running live trials.")
    custom = tuple(path.read_text(encoding="utf-8") if path else ""
                   for path in (args.alpha_file, args.beta_file))
    results = []
    args.out.parent.mkdir(parents=True, exist_ok=True)
    for seed in args.seeds:
        config = PairConfig(mode, args.map, args.difficulty, seed, (args.alpha, args.beta),
                            custom, model, Limits(model_calls=args.model_call_cap))
        run = Experiment(config, api_key)
        interrupted = False
        try:
            while not run.finished:
                run.step()
                if mode == LIVE and not run.finished:
                    sleep(args.pace_seconds)
        except KeyboardInterrupt:
            run.stop()
            interrupted = True
        results.append(run.result(traces=True))
        rows = comparison_rows(results, mode)
        args.out.write_text(json.dumps(results, indent=2), encoding="utf-8")
        args.out.with_suffix(".csv").write_text(as_csv(rows), encoding="utf-8")
        for row in rows[-2:]:
            print(f"Seed {seed} {row['agent']}: {row['outcome']} ({row['reason']}), "
                  f"{row['cores']} cores, {row['invalid_actions']} invalid actions", flush=True)
        if interrupted or all(agent["reason"] in {"authentication_failed", "model_or_endpoint_rejected"}
                              for agent in results[-1]["agents"]):
            break
    print(json.dumps({"mode": mode, **success_summary(rows)}, indent=2))


if __name__ == "__main__":
    main()
