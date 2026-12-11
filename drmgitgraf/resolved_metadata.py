"""Strict structural parser for resolved Cargo metadata; NOT provenance proof."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Resolution:
    features: tuple
    edges: tuple


def parse_resolution(document):
    if type(document) is not dict or document.get("format_version", document.get("version")) != 1:
        raise ValueError("full Cargo metadata format version 1 required")
    if type(document.get("resolve")) is not dict or type(document.get("packages")) is not list:
        raise ValueError("full Cargo metadata required")
    nodes = document["resolve"].get("nodes")
    if type(nodes) is not list:
        raise ValueError("resolved nodes required")
    if any(type(p) is not dict or type(p.get("id")) is not str or not p["id"]
           for p in document["packages"]):
        raise ValueError("invalid Cargo package identifiers")
    packages = [p["id"] for p in document["packages"]]
    if any(type(n) is not dict or type(n.get("id")) is not str or not n["id"] for n in nodes):
        raise ValueError("invalid Cargo resolve nodes")
    ids = [n["id"] for n in nodes]
    if len(set(packages)) != len(packages) or len(set(ids)) != len(ids) or set(ids) != set(packages):
        raise ValueError("incomplete resolver graph")
    features, edges = [], []
    for node in nodes:
        if (type(node.get("features")) is not list
                or not all(type(f) is str and f for f in node["features"])
                or len(set(node["features"])) != len(node["features"])
                or type(node.get("deps")) is not list):
            raise ValueError("invalid resolved features/dependencies")
        features.append((node["id"], tuple(sorted(node["features"]))))
        for dep in node["deps"]:
            if (type(dep) is not dict or dep.get("pkg") not in ids
                    or type(dep.get("name")) is not str or not dep["name"]
                    or type(dep.get("dep_kinds")) is not list or not dep["dep_kinds"]):
                raise ValueError("invalid/unknown resolved dependency")
            for kind in dep["dep_kinds"]:
                if (type(kind) is not dict or
                    (kind.get("kind") is not None and kind.get("kind") not in ("normal", "dev", "build")) or
                    (kind.get("target") is not None and type(kind["target"]) is not str)):
                    raise ValueError("invalid resolved dependency kind/target")
                edges.append((node["id"], dep["pkg"], dep["name"], kind["kind"], kind["target"]))
    return Resolution(tuple(sorted(features)), tuple(sorted(edges, key=lambda edge: tuple('' if x is None else str(x) for x in edge))))
