"""Select questions once and assign their final printed numbers."""

from collections import defaultdict, deque
import random

from .bank import ExamError, read_json_object, select_questions


def _draw_quotas(bank, quotas, rng):
    if not isinstance(quotas, list) or not quotas:
        raise ExamError("quotas must be a nonempty array")
    pools, slot_rules, counts = [], [], []
    for i, rule in enumerate(quotas, 1):
        if not isinstance(rule, dict) or rule.keys() - {"count", "match"}:
            raise ExamError(f"quota {i}: expected count and optional match")
        count = rule.get("count")
        match = rule.get("match", {})
        if type(count) is not int or count < 1:
            raise ExamError(f"quota {i}: count must be a positive integer")
        if not isinstance(match, dict) or match.keys() - {"unit", "difficulty", "type", "points"}:
            raise ExamError(f"quota {i}: match accepts unit, difficulty, type and points")
        for key, value in match.items():
            if key == "points" and (type(value) is not int or value < 0):
                raise ExamError(f"quota {i}: points must be a nonnegative integer")
            if key != "points" and (not isinstance(value, str) or not value.strip()):
                raise ExamError(f"quota {i}: {key} must be a nonempty string")
        candidates = [n for n, q in enumerate(bank) if all(q[k] == v for k, v in match.items())]
        if len(candidates) < count:
            raise ExamError(f"quota {i}: requested {count}, only {len(candidates)} match {match}")
        if len(slot_rules) + count > len(bank):
            raise ExamError(f"quota {i}: the bank has too few distinct questions to fill all slots")
        rng.shuffle(candidates)
        pools.append(candidates)
        slot_rules.extend([i - 1] * count)
        counts.append({"match": match, "available": len(candidates), "selected": count})

    # A broad quota may initially take the only candidate for a narrower quota.
    # Reassign previous slots along an alternating path until a free question is found.
    allocation = {}
    owners = {}
    remaining = [deque(pool) for pool in pools]
    for start in range(len(slot_rules)):
        free = remaining[slot_rules[start]]
        while free and free[0] in owners:
            free.popleft()
        if free:
            index = free.popleft()
            allocation[start] = index
            owners[index] = start
            continue
        pending = deque([start])
        parent = {start: None}
        seen = set()
        while pending:
            slot = pending.popleft()
            for index in pools[slot_rules[slot]]:
                if index in seen:
                    continue
                seen.add(index)
                if index not in owners:
                    while slot is not None:
                        previous = allocation.get(slot)
                        owners[index] = slot
                        allocation[slot] = index
                        slot, index = parent[slot], previous
                    break
                other = owners[index]
                if other not in parent:
                    parent[other] = slot
                    pending.append(other)
            else:
                continue
            break
        else:
            raise ExamError(f"quota {slot_rules[start] + 1}: overlapping quotas need more distinct questions")
    return [bank[allocation[i]] for i in range(len(slot_rules))], counts


def assemble(bank, passages, *, question_range=None, random_count=None, seed=None,
             blueprint_path=None, total_points=None):
    for q in bank:
        if q["passage_id"] and q["passage_id"] not in passages:
            raise ExamError(f"bank position {q['position']}: unknown passage_id {q['passage_id']!r}")
    if seed is None and (random_count is not None or blueprint_path is not None):
        seed = random.SystemRandom().getrandbits(63)
    quotas = []
    if blueprint_path is not None:
        if question_range is not None or random_count is not None:
            raise ExamError("choose either a blueprint, a range, or a random count")
        plan = read_json_object(blueprint_path)
        if plan.keys() - {"quotas", "total_points"}:
            raise ExamError(f"{blueprint_path}: expected quotas and optional total_points")
        if "total_points" in plan:
            if type(plan["total_points"]) is not int or plan["total_points"] < 0:
                raise ExamError(f"{blueprint_path}: total_points must be a nonnegative integer")
            if total_points is not None and total_points != plan["total_points"]:
                raise ExamError("conflicting expected point totals")
            total_points = plan["total_points"]
        selected, quotas = _draw_quotas(bank, plan.get("quotas"), random.Random(seed))
    else:
        selected = select_questions(bank, question_range=question_range, random_count=random_count, seed=seed)
    missing = sum(q["points"] is None for q in selected)
    points = sum(q["points"] or 0 for q in selected)
    if total_points is not None:
        if type(total_points) is not int or total_points < 0:
            raise ExamError("expected total_points must be a nonnegative integer")
        if missing or points != total_points:
            raise ExamError(f"expected {total_points} points, selected {points} ({missing} unscored questions)")

    groups = defaultdict(list)
    for q in sorted(selected, key=lambda q: q["position"]):
        if q["passage_id"]:
            groups[q["passage_id"]].append(q)
    ordered = []
    for q in selected:
        pid = q["passage_id"]
        if not pid:
            ordered.append(q)
        elif pid in groups:
            members = groups.pop(pid)
            start = len(ordered) + 1
            first = dict(members[0], shared_blocks=passages[pid], passage_end=start + len(members) - 1)
            ordered.extend([first, *members[1:]])
    report = {
        "count": len(ordered), "points": points, "unscored": missing, "seed": seed, "quotas": quotas,
        "missing_answers": [i for i, q in enumerate(ordered, 1) if q["answer"] is None],
        "questions": [{"number": i, "position": q["position"], "id": q["id"] or None,
                       "points": q["points"]} for i, q in enumerate(ordered, 1)],
    }
    return ordered, report
