"""Independent quadratic oracle for valid rollup inputs."""
def reference_waves(changes):
    remaining = {c.key: c for c in changes}
    completed = set()
    waves = []
    def overlap(a, b):
        a, b = a.casefold().split('/'), b.casefold().split('/')
        return a[:min(len(a),len(b))] == b[:min(len(a),len(b))]
    while remaining:
        wave = []
        paths = []
        for key, change in sorted(remaining.items()):
            if set(change.requires) <= completed and not any(
                overlap(a,b) for a in change.paths for b in paths):
                wave.append(key)
                paths.extend(change.paths)
        if not wave:
            raise ValueError("unresolved dependencies")
        waves.append(tuple(wave))
        completed.update(wave)
        for key in wave:
            del remaining[key]
    return tuple(waves)
