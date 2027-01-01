"""Reproduce the two C407 sparse comparisons on the same 23 complexes."""

if __package__:
    from . import audit_c374 as schedule
else:
    import audit_c374 as schedule

panel = schedule.panel
SEEDS = tuple(range(3901, 3913))
BITS = (8, 16)


def series(bits):
    panel.require(bits in BITS, f"Unknown C407 precision {bits}")
    return f"ob0-c407-spatt{bits}", (f"{bits}bit_dense", f"{bits}bit_spatt")


def tables(poses, interfaces, bits):
    _, arms = series(bits)
    dense, sparse = arms
    result = schedule.repair.compare(poses, interfaces, sparse, (dense,), seeds=SEEDS)
    result["shares"] = schedule.shares(poses, sorted(interfaces), seeds=SEEDS, pairs=[arms])
    return result


def audit(root=panel.ROOT):
    _, original = schedule.repair.load_panel(root)
    for bits in BITS:
        prefix, arms = series(bits)
        poses, interfaces = panel.samples(root, "samples", arms, SEEDS, prefix=prefix, subset=original)
        schedule.repair.validate(root, prefix, tables(poses, interfaces, bits))


if __name__ == "__main__":
    audit()
    print("Verified both C407 precisions on 23 complexes, 45 interfaces and 12 seeds per setting.")
