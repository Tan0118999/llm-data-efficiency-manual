"""Check a staged token budget against per-source exposure limits."""

import argparse
import json
from decimal import Decimal
from pathlib import Path


def unique_keys(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate key: {key}")
        obj[key] = value
    return obj


def check_fields(obj, keys, location):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise ValueError(f"{location}: expected fields {', '.join(keys)}")


def check_tokens(value, location):
    if type(value) is not int or value <= 0:
        raise ValueError(f"{location}.tokens: expected a positive integer")


def number(value, location):
    if type(value) not in (int, Decimal):
        raise ValueError(f"{location}: expected a finite number")
    return Decimal(value)


def analyze(plan):
    check_fields(plan, ["sources", "stages"], "plan")
    sources, stages = plan["sources"], plan["stages"]
    if not isinstance(sources, dict) or not sources:
        raise ValueError("sources must be a non-empty object")
    if not isinstance(stages, list) or not stages:
        raise ValueError("stages must be a non-empty list")

    limits = {}
    for name, source in sources.items():
        if not name.strip():
            raise ValueError("source names must not be blank")
        check_fields(source, ["tokens", "max_exposure"], name)
        check_tokens(source["tokens"], name)
        cap = number(source["max_exposure"], f"{name}.max_exposure")
        if cap <= 0:
            raise ValueError(f"{name}.max_exposure must be positive")
        limits[name] = source["tokens"] * cap

    total = 0
    used = dict.fromkeys(sources, Decimal(0))
    lines = []
    for index, stage in enumerate(stages, 1):
        label = f"stage {index}"
        check_fields(stage, ["tokens", "percent"], label)
        check_tokens(stage["tokens"], label)
        check_fields(stage["percent"], sources, f"{label}.percent")
        weights = {
            name: number(value, f"{label}.percent.{name}")
            for name, value in stage["percent"].items()
        }
        if min(weights.values()) < 0 or sum(weights.values()) != 100:
            raise ValueError(f"{label}: percentages must be non-negative and sum to 100")
        total += stage["tokens"]
        allocations = []
        for name, weight in weights.items():
            tokens = stage["tokens"] * weight / 100
            used[name] += tokens
            allocations.append(f"{name}={tokens:,f}")
        lines.append(f"{label}: " + ", ".join(allocations))

    lines.append(f"total tokens: {total:,}")
    exceeded = False
    for name, source in sources.items():
        # Check the unrounded token count, not the displayed exposure.
        over = used[name] > limits[name]
        exceeded |= over
        exposure = used[name] / source["tokens"]
        max_percent = min(Decimal(100), 100 * limits[name] / total)
        lines.append(
            f"{name}: tokens={used[name]:,f}, share={100 * used[name] / total:.2f}%, "
            f"exposure={exposure:.4f}x, cap={source['max_exposure']}x, "
            f"max_share={max_percent:.2f}% [{'OVER' if over else 'OK'}]"
        )
    if sum(limits.values()) < total:
        lines.append("INFEASIBLE: combined source limits cannot cover the budget.")
    return lines, exceeded


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path, help="JSON plan, e.g. examples/staged.json")
    args = parser.parse_args()
    try:
        with args.plan.open(encoding="utf-8-sig") as stream:
            plan = json.load(stream, parse_float=Decimal, object_pairs_hook=unique_keys)
        lines, exceeded = analyze(plan)
    except (OSError, ValueError, ArithmeticError) as error:
        parser.error(str(error))
    print("\n".join(lines))
    return int(exceeded)


if __name__ == "__main__":
    raise SystemExit(main())
