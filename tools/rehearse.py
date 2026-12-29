"""Four isolated downstream projections over a shared target, with no writes."""
import json
from client import open_index


def rehearse(app):
    target = "p4bb9"
    base = {"task.cpu": "ARM64", "task.os": "LINUX", "host.platform": "1.4.0"}
    results = {}
    for label, zone in [("match", "use1-az1"), ("near-miss", "use1-az3"), ("incomplete", None)]:
        context = dict(base)
        if zone:
            context["host.zone"] = zone
        request = [[["taskCpu", "eq", "ARM64"]]]
        decision = app.run("evaluate", id=target, requirements=request, environment=context)
        native = app.run("evaluate", id=target, requirements=[request[0] + [["mode", "eq", "native"]]],
                         environment=context)
        results[label] = {
            "runtime": {"id": target, "requested": request, "support": decision["support"]["verdict"]},
            "integration": {"id": target, "constraints": decision["constraints"],
                            "nativeOnly": native["constraints"]["verdict"]},
            "observation": {"id": target, "setting": context, "run": decision["userObservation"]},
            "atlas": {"id": target, "explanation": decision["support"], "deployment": decision["deployment"]},
        }
    results["supportChange"] = [
        {"day": day, "windows": app.run("available", id="p7ec1", day=day)["value"],
         "debian": app.run("available", id="p018f", day=day)["value"]}
        for day in [20261013, 20261014]]
    return results


if __name__ == "__main__":
    print(json.dumps(rehearse(open_index()), sort_keys=True))
