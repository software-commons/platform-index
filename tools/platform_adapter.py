"""Platform adapter for layered requirements and conditional support rows."""
import re
from datetime import date
from commons_engine.expressions import evaluate
from build import POLICY, check, check_text


CHANNEL_HOLD = "ambiguous channel (lifecycle policy or servicing channel)"
CHANNEL_SUBJECT = "p7ec1"
DAY_FIELDS = {"released": "releaseDay", "supportEnd": "endDay"}


def group(op, values):
    if not values or len(values) > 1024:
        raise ValueError("expected 1..1024 terms")
    if len(values) > 256:
        values = [group(op, values[n:n+256]) for n in range(0, len(values), 256)]
    return evaluate({op: [{"field": str(i)} for i in range(len(values))]},
                    lambda i: values[int(i)], {})


def calendar_day(value):
    if type(value) is not int or not 10000101 <= value <= 99991231:
        raise ValueError("expected an eight-digit YYYYMMDD")
    return date.fromisoformat(str(value))


def version(value):
    if not isinstance(value, str) or not re.fullmatch(r"(?:0|[1-9][0-9]{0,8})(?:\.(?:0|[1-9][0-9]{0,8})){0,3}", value):
        raise ValueError("expected a dotted numeric version")
    return tuple(map(int, value.split(".")))


def operand(op, expected):
    check_text(op)
    if op not in {"eq", "ne", "ge", "lt", "versionAtLeast", "contains"}:
        raise ValueError("unsupported comparison")
    kind = check(expected)
    if op == "versionAtLeast":
        version(expected)
    if op in {"ge", "lt"} and kind != "integer":
        raise ValueError("integer comparison required")
    if op == "contains" and kind != "string":
        raise ValueError("membership needs a string")
    return kind


def match(actual, op, expected):
    kind = operand(op, expected)
    if actual is None:
        return None
    actual_kind = check(actual)
    if op == "contains":
        if (actual_kind, kind) != ("strings", "string"):
            raise ValueError("expected list membership")
        return expected in actual
    if kind != actual_kind:
        raise ValueError("incompatible types")
    if op == "versionAtLeast":
        try:
            a = version(actual)
        except ValueError:
            return None
        b = version(expected)
        return a >= b if len(a) == len(b) else None
    if op == "ne":
        return actual != expected
    left, right = {"const": actual}, {"const": expected}
    expr = {"lte": [right, left]} if op == "ge" else {op: [left, right]}
    return evaluate(expr, None, {})


def possible(field, kind, tests):
    """Can any well-typed value satisfy this field's mandatory tests?"""
    excluded = tests.get("ne", set())
    if "eq" in tests:
        if len(tests["eq"]) != 1:
            return False
        value, = tests["eq"]
        if value in excluded or ("contains" in tests and not tests["contains"].issubset(value)):
            return False
        return all(match(value, op, bound) is True for op in ("ge", "lt", "versionAtLeast")
                   for bound in tests.get(op, ()))
    if kind == "boolean":
        return len(excluded) < 2
    if kind == "integer":
        # Count the interval without enumerating it. Dates use consecutive ordinals.
        if field in DAY_FIELDS.values():
            # Only caller bounds require eight-digit YYYYMMDD input.
            start, stop = date.min.toordinal(), date.max.toordinal() + 1
        else:
            start, stop = 1 - 2**53, 2**53
        start = max(tests.get("ge", (start,)))
        stop = min(tests.get("lt", (stop,)))
        return stop - start > sum(start <= value < stop for value in excluded)
    if "versionAtLeast" in tests:
        # Only equal component counts are comparable. Each component has nine digits at most.
        bounds = {version(text): text for text in tests["versionAtLeast"]}
        floor = max(bounds)
        if any(len(parts) != len(floor) for parts in bounds):
            return False
        rank = 0
        for part in floor:
            rank = rank * 10**9 + part
        remaining = 10**(9 * len(floor)) - rank
        return remaining > sum(match(v, "versionAtLeast", bounds[floor]) is True for v in excluded)
    # Finite exclusions cannot exhaust free strings or lists with required members.
    return True


def outcome(result):
    return {True: "satisfied", False: "contradicted", None: "unknown"}[result]


def paths(alternatives, lookup):
    if type(alternatives) is not list:
        raise ValueError("expected alternative paths")
    details, results = [], []
    for path in alternatives:
        if type(path) is not list:
            raise ValueError("expected mandatory terms")
        terms, answers = [], []
        for term in path:
            if type(term) is not list or len(term) != 3:
                raise ValueError("expected [field, operator, required]")
            field, op, expected = term
            check_text(field)
            actual, refs, layer, state = lookup(field)
            answer = match(actual, op, expected)
            if state == "inapplicable":
                answer = False
            terms.append(dict(field=field, layer=layer, actual=actual, required=expected,
                              role="mandatory", rule=op, evidence=refs, verdict=outcome(answer),
                              reason=state if answer is None or state == "inapplicable" else "match" if answer else "different"))
            answers.append(answer)
        result = group("all", answers)
        results.append(result)
        details.append(dict(verdict=outcome(result), constraints=terms))
    return dict(verdict=outcome(group("any", results)), paths=details)


class Platform:
    revision = 5

    def __init__(self, engine, doc, profiles):
        self.engine, self.doc, self.profiles = engine, doc, profiles
        self.records = {r["id"]: r for r in doc["records"]}

    def unavailable(self, refs):
        states = [self.doc["evidence"][key]["status"] for key in refs]
        if "conflicting" in states:
            return "conflicting"
        for state in states:
            if state not in {"supported", "policy"}:
                # A failed premise cannot establish the separate distribution exclusion.
                return "inapplicable evidence" if state == "inapplicable" else state
        return None

    def require_names(self):
        # A projection may drop aliases when their premise ceases to be supported.
        if self.unavailable([POLICY]) or any(self.unavailable(row["evidence"])
                                             for row in self.records.values()):
            raise ValueError("incomplete name inventory, use an exact ID")

    def resolve(self, name, publisher=None):
        if check(name) != "string":
            raise ValueError("expected a name")
        if publisher is not None:
            check_text(publisher)
            if publisher not in self.profiles["namespaces"]:
                raise ValueError("unsupported publisher")
            field = self.profiles["namespaces"][publisher]
            # Lost publisher bindings can hide additional matches.
            if self.unavailable([POLICY]) or any(
                    row["facts"][field]["evidence"] != [POLICY]
                    and self.unavailable([*row["evidence"], *row["facts"][field]["evidence"]])
                    for row in self.records.values()):
                raise ValueError("publisher inventory incomplete")
            return [k for k, r in self.records.items() if self.fact(r, field)[0] == name]
        if name in self.records:
            if self.unavailable([POLICY, *self.records[name]["evidence"]]):
                raise ValueError("name evidence unavailable")
            return [name]
        self.require_names()
        return sorted(k for k, r in self.records.items()
                      if name.casefold() in {s.casefold() for s in [r["label"], *r["aliases"]]})

    def channel_held(self, row):
        # Limit the hold to the disputed field binding, independent of spelling.
        return (row["id"] == CHANNEL_SUBJECT and "channel" in row["facts"]
                and "c-p7ec1-win" in row["facts"]["channel"]["evidence"]
                and self.doc["evidence"]["c-p7ec1-win"]["revision"] == "1")

    def fact(self, row, field):
        if field not in row["facts"]:
            raise ValueError("unknown field " + str(field))
        fact = row["facts"][field]
        # Callers can edit returned explanations without changing future decisions.
        # The pinned reader checks the whole row as well as the field.
        refs = list(dict.fromkeys([*fact["evidence"], *row["evidence"], POLICY]))
        state = self.unavailable(refs)
        if state:
            return None, refs, row["id"], state
        if field == "channel" and self.channel_held(row):
            return None, refs, row["id"], CHANNEL_HOLD
        # Distribution means Linux distribution of this exact release, never its guests.
        if (field == "distribution" and fact["value"] is None and fact["evidence"] == [POLICY]
                and row["facts"]["kind"]["value"] == "release"):
            family, sources, _, _ = self.fact(row, "os")
            if family in self.profiles.get("nonLinuxReleases", []):
                return None, list(dict.fromkeys(refs + sources)), row["id"], "inapplicable"
        value = fact["value"]
        return (list(value) if isinstance(value, list) else value), refs, row["id"], "missing or incomparable"

    def requirements(self, requirements):
        if type(requirements) is not list or not 1 <= len(requirements) <= 1024:
            raise ValueError("expected 1..1024 alternative paths")
        fields = self.doc["schema"]["fields"]
        for index, branch in enumerate(requirements, 1):
            if type(branch) is not list or not 1 <= len(branch) <= 1024:
                raise ValueError("expected 1..1024 mandatory terms")
            grouped = {}
            for term in branch:
                if type(term) is not list or len(term) != 3:
                    raise ValueError("expected [field, operator, required]")
                field, op, expected = term
                check_text(field)
                if field == "invalidCalendar":
                    raise ValueError("reserved field")
                kind = operand(op, expected)
                if fields.get(field) != ("strings" if op == "contains" else kind):
                    raise ValueError("unknown field or wrong requirement type")
                if op == "versionAtLeast" and field not in {"version", "minimumPlatform", "libraryVersion"}:
                    raise ValueError("requires a version field")
                if field in {"released", "supportEnd", "ltsScheduled", "ltsHandover", "ltsEnd"}:
                    if date.fromisoformat(expected).isoformat() != expected:
                        raise ValueError("expected ISO calendar date")
                    day = calendar_day(int(expected.replace("-", "")))
                    if field in DAY_FIELDS:
                        field, expected = DAY_FIELDS[field], day.toordinal()
                elif field in DAY_FIELDS.values():
                    expected = calendar_day(expected).toordinal()
                # Normalize only for validation. Explanations retain the original list and order.
                value = tuple(expected) if kind == "strings" else expected
                grouped.setdefault(field, {}).setdefault(op, set()).add(value)
            for field, tests in grouped.items():
                if not possible(field, fields[field], tests):
                    raise ValueError(f"impossible requirements for {field} in path {index}")
        return requirements

    def lifecycle(self, id, day, channel="standard", port=None):
        check_text(id)
        check_text(channel)
        if id not in self.records:
            raise ValueError("lifecycle requires an exact ID")
        if port is not None and check(port) != "string":
            raise ValueError("port must be a string")
        result = self.run("available", id=id, day=day)
        if channel == "standard":
            if port is not None:
                raise ValueError("port filtering only applies to LTS")
            return result
        if channel != "LTS" or id not in self.records:
            raise ValueError("select standard or LTS for an exact identity")
        row = self.records[id]
        end, refs, _, _ = self.fact(row, "ltsEnd")
        ports, basis, _, _ = self.fact(row, "ltsPorts")
        scheduled, schedule_refs, _, _ = self.fact(row, "ltsScheduled")
        handover, handover_refs, _, _ = self.fact(row, "ltsHandover")
        released, release_refs, _, _ = self.fact(row, "releaseDay")
        # Compare both reported starts. Only their disagreement interval is unresolved.
        current = date.fromisoformat(str(day))
        starts = [scheduled]
        if row["facts"]["ltsHandover"]["evidence"] != [POLICY]:
            starts.append(handover)
        decisions = [current >= date.fromisoformat(s) if s else None for s in starts]
        start_ok = decisions[0] if len(set(decisions)) == 1 else None
        checks = dict(released=day >= released if released else None,
                      started=start_ok, withinEnd=current <= date.fromisoformat(end) if end else None,
                      port=port in ports if ports and port else None)
        evidence = sorted(set(refs + basis + schedule_refs + handover_refs + release_refs))
        reason = self.unavailable(evidence)
        return dict(id=id, channel=channel, day=day, port=port, end=end, eligiblePorts=ports,
                    starts=starts, boundaries="inclusive", checks=checks,
                    disputed=len(set(starts)) > 1 and all(starts),
                    evidence=evidence, verdict=outcome(group("all", list(checks.values()))),
                    **({"reason": reason} if reason else {}))

    def outside_calendar(self, operation, day, **args):
        """Use the same interval expression after Gregorian validation in the adapter."""
        rule = self.doc["rules"]["operations"][operation]
        _, interval, _ = rule["expression"]["if"]
        evidence = set(rule["evidence"])
        missing = []
        blocked = self.unavailable(evidence)

        def decide(row):
            def lookup(field):
                value, basis, _, reason = self.fact(row, field)
                evidence.update(basis)
                if value is None:
                    missing.append({"id": row["id"], "field": field, "reason": reason})
                return value
            if blocked:
                return None
            return evaluate(interval, lookup, {"day": day})

        if operation == "available":
            if set(args) != {"id"}:
                raise ValueError("expected id and day")
            if args["id"] not in self.records:
                self.require_names()
            row = self.engine.run("inspect", **args)["value"]
            answer = decide(row)
        else:
            if args:
                raise ValueError("expected only day")
            answer = None
            if not blocked:
                answer = {"matched": [], "unresolved": [], "excluded": []}
                for key, row in sorted(self.records.items()):
                    answer[{True: "matched", False: "excluded", None: "unresolved"}[decide(row)]].append(key)
        status = "unresolved" if missing or blocked else "unqualified"
        if self.unavailable(evidence) == "conflicting":
            status = "conflicting"
        return dict(operation=operation, day=day, identity=self.engine.identity, value=answer,
                    unknown=missing, status=status,
                    evidence=sorted(evidence), explanation="Gregorian adapter, inclusive calendar days",
                    **({"reason": blocked} if blocked else {}))

    def run(self, operation, **args):
        check_text(operation)
        for name in args:
            check_text(name)
        if operation == "lifecycle":
            return self.lifecycle(**args)
        if operation == "resolve":
            ids = self.resolve(**args)
            return dict(ids=ids, resolution="ambiguous" if len(ids) > 1 else "exact" if ids else "absent")
        if operation == "evaluate":
            return self.assess(**args)
        if operation == "filter":
            return self.filter_rows(**args)
        for name, value in args.items():
            check(value)
            if name == "day":
                calendar_day(value)
        if operation in {"available", "releasedBy"} and "day" in args:
            if not 20000101 <= args["day"] <= 21001231:
                return self.outside_calendar(operation, **args)
        if operation == "find" or any(k in args and args[k] not in self.records
                                      for k in ("id", "left", "right")):
            self.require_names()
        result = self.engine.run(operation, **args)
        if operation in {"inspect", "compare"} and result["value"] is not None:
            self.guard_channel(result, args)
        return result

    def guard_channel(self, result, args):
        """Mark the original observation on inspect. Withhold it from comparisons."""
        value = result["value"]
        if result["operation"] == "inspect":
            if not self.channel_held(value):
                return
        else:
            if "channel" not in value:
                return
            pair = value["channel"]
            held = False
            for side in ("left", "right"):
                if pair[side] is None:
                    continue
                # The reader already required a unique ID and available premises.
                key, = self.resolve(args[side])
                if self.channel_held(self.records[key]):
                    pair[side] = pair["equal"] = None
                    held = True
            if not held:
                return
            result["unknown"].append(dict(id=CHANNEL_SUBJECT, field="channel"))
            result["unknown"].sort(key=lambda item: (item["id"], item["field"]))
            if result["status"] != "conflicting":
                result["status"] = "unresolved"
        result["adapter"] = dict(revision=self.revision, id=CHANNEL_SUBJECT, field="channel",
                                 reason=CHANNEL_HOLD)

    def filter_rows(self, requirements):
        self.requirements(requirements)
        groups = {s: [] for s in ("satisfied", "unknown", "contradicted")}
        for key, row in self.records.items():
            result = paths(requirements, lambda f: self.fact(row, f))
            groups[result["verdict"]].append(key)
        return {name: sorted(ids) for name, ids in groups.items()}

    def support(self, row, environment):
        for key in environment:
            check_text(key)
        profile = self.profiles["targets"].get(row["id"])
        if profile is None:
            if environment:
                raise ValueError("no published support profile")
            return dict(verdict="unknown", reason="no documented matrix")
        if environment.keys() - set(profile["inputs"]):
            raise ValueError("unknown environment key")
        for key, value in environment.items():
            if key == "host.platform":
                version(value)
            if check(value) != profile["inputs"][key]:
                raise ValueError("invalid environment value")
        if "host.zone" in environment and not re.fullmatch("[a-z]+[0-9]+-az[0-9]+", environment["host.zone"]):
            raise ValueError("expected an AWS availability zone ID")
        answers, components = [], []
        for branch in profile["paths"]:
            terms, values = [], []
            for key, op, field in branch:
                actual = environment.get(key)
                basis = field["basis"] if isinstance(field, dict) else field
                expected, refs, _, reason = self.fact(row, basis)
                if isinstance(field, dict) and expected is not None:
                    expected = field["literal"]
                value = match(actual, op, expected) if expected is not None else None
                values.append(value)
                terms.append(dict(field=key, layer=key.split(".")[0], actual=actual,
                                  required=expected, evidence=refs, role="prerequisite", rule=op,
                                  verdict=outcome(value), reason=reason if value is None else outcome(value)))
            answer = group("all", values)
            components.append(dict(verdict=outcome(answer), constraints=terms))
            answers.append(answer)
        return dict(verdict=outcome(group("any", answers)), paths=components,
                    scope=profile["scope"], exhaustive=False)

    def assess(self, id, requirements, environment=None, observation="untested"):
        check_text(id)
        check_text(observation)
        if id not in self.records:
            raise ValueError("use resolve to select a stable ID")
        if observation not in ("untested", "succeeded", "failed"):
            raise ValueError("invalid observation")
        row = self.records[id]
        if environment is None:
            environment = {}
        if type(environment) is not dict:
            raise ValueError("expected environment object")
        decision = paths(self.requirements(requirements), lambda field: self.fact(row, field))
        return dict(id=id, constraints=decision, support=self.support(row, environment),
                    userObservation=observation, deployment="unverified",
                    scope=row["label"], identity=self.engine.identity)


def matrix(pair, included, excluded=(), *, exhaustive=False, applicable=True):
    """Evaluate complete rows in a single scope. Never multiply column sets."""
    if type(applicable) is not bool or type(exhaustive) is not bool:
        raise ValueError("matrix flags must be boolean")
    if not pair or not isinstance(pair, (tuple, list)):
        raise ValueError("empty matrix query")
    def validate(row):
        if not isinstance(row, (list, tuple)) or len(row) != len(pair):
            raise ValueError("inconsistent matrix width")
        for value in row:
            if check(value) != "string":
                raise ValueError("matrix keys must be strings")
    validate(pair)
    target = tuple(pair)

    def listed(rows):
        found = False
        for row in rows:
            # Consume each row once and validate even after a match.
            validate(row)
            if target == tuple(row):
                found = True
        return found

    yes = listed(included)
    no = listed(excluded)
    if not applicable:
        verdict, reason = "unknown", "outside scope"
    elif yes and no:
        verdict, reason = "conflicting", "opposing rows"
    elif yes:
        verdict, reason = "supported", "listed"
    elif no or exhaustive:
        verdict, reason = "excluded", "explicit" if no else "exhaustive omission"
    else:
        verdict, reason = "unknown", "open matrix"
    return dict(verdict=verdict, reason=reason, exhaustive=exhaustive, pair=pair)
