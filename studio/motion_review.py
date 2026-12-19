"""Reference-informed motion targets and real-input visual rehearsal."""
import json

from .runner import ROOT
from .production import require, ident, load_spec

CRITERIA = {
    "silhouette", "deformation", "contact", "timing", "transitions",
    "acting", "secondary_motion", "feedback", "camera", "environment"
}


def motion_review_plan(plan):
    """Validate the new contract; existing plans can opt in without migration."""
    review = plan.get("motion_review")
    if review is None:
        return None
    require(isinstance(review, dict), "Provide a motion_review object.")
    references = review.get("references")
    dataset = json.loads((ROOT / "research/animation-300.json").read_text())
    games = {row["id"]: row for row in dataset}
    require(isinstance(references, list) and 1 <= len(references) <= 12,
            "Select 1–12 relevant games from the 300-game study.")
    used = set()
    for reference in references:
        require(isinstance(reference, dict) and type(reference.get("id")) is int
                and reference["id"] in games and reference["id"] not in used,
                "Use distinct game IDs from animation-300.json.")
        require(all(isinstance(reference.get(key), str) and reference[key].strip()
                    for key in ("principle", "adaptation")),
                "Describe the observed principle and its original adaptation.")
        used.add(reference["id"])
    cases = review.get("cases")
    routes = {route["name"] for route in plan["routes"]}
    require(isinstance(cases, list) and 1 <= len(cases) <= 32,
            "Plan 1–32 observable motion rehearsal cases.")
    names = set()
    for case in cases:
        require(isinstance(case, dict) and ident(case.get("id")) and case["id"] not in names,
                "Use unique motion case IDs.")
        names.add(case["id"])
        require(isinstance(case.get("route"), str) and case["route"] in routes,
                "Each motion case must name a planned independent browser route.")
        require(isinstance(case.get("action"), str) and case["action"].strip(),
                "Name the game action or animation under review.")
        criteria = case.get("criteria")
        require(isinstance(criteria, dict) and bool(criteria) and set(criteria) <= CRITERIA
                and all(isinstance(value, str) and value.strip() for value in criteria.values()),
                "Give observable, project-specific motion criteria.")
    return {"references": [{**games[item["id"]], **item} for item in references], "cases": cases}


def rehearsal_routes(source, plan, review):
    """Require a labeled real-input sample sequence for every planned case."""
    selected = {case["route"] for case in review["cases"]}
    for route in plan["routes"]:
        if route["name"] not in selected:
            continue
        spec = load_spec(source, route["source"])
        steps = spec.get("steps")
        require(isinstance(steps, list) and all(isinstance(step, dict) for step in steps),
                "Provide browser route steps for motion rehearsal.")
        expected = {case["id"]: case for case in review["cases"] if case["route"] == route["name"]}
        from .character_production import enabled
        if enabled(plan):
            channels = {step.get("channel") for step in steps if step.get("action") == "assert_contacts"
                        and isinstance(step.get("channel"), str) and type(step.get("min_samples")) is int
                        and step["min_samples"] >= 4}
            required = {channel for case in expected.values() for channel in case.get("contacts", [])}
            require(required <= channels, "Add live contact assertions for " + ", ".join(sorted(required - channels))
                    + " in route " + route["name"] + ".")
        samples = set()
        has_input = False
        for step in steps:
            if step.get("action") in {"key_down", "key_up", "click", "pointer_down", "pointer_up"}:
                has_input = True
            if step.get("action") == "motion_samples":
                name = step.get("case")
                require(has_input and isinstance(name, str) and name in expected and name not in samples,
                        "Record each motion case once after actual browser input.")
                samples.add(name)
        require(samples == set(expected), "Missing motion_samples in route " + route["name"] + ".")
        yield route, spec
