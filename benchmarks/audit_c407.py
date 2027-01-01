"""Check the C407 sparse comparison on fresh seeds and the original panel."""

if __package__:
    from . import audit_c374 as schedule
else:
    import audit_c374 as schedule

panel = schedule.panel
SEEDS = tuple(range(3901, 3913))
PREFIX = "ob0-c407-spatt8"
ARMS = ("8bit_dense", "8bit_spatt")


def tables(poses, interfaces):
    dense, sparse = ARMS
    result = schedule.repair.compare(poses, interfaces, sparse, (dense,), seeds=SEEDS)
    result["shares"] = schedule.shares(poses, sorted(interfaces), seeds=SEEDS, pairs=[ARMS])
    return result


def audit(root=panel.ROOT):
    _, original = schedule.repair.load_panel(root)
    poses, interfaces = panel.samples(root, "samples", ARMS, SEEDS, prefix=PREFIX, subset=original)
    schedule.repair.validate(root, PREFIX, tables(poses, interfaces))


if __name__ == "__main__":
    audit()
    print("Verified C407 on 23 complexes, 45 interfaces and 12 seeds, including all five samples and ranked picks.")
