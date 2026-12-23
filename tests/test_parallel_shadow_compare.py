"""Synthetic offline controls. They never import a WRITE test or call a validator."""
from copy import deepcopy
import unittest
from unittest.mock import patch
from experiments.parallel_shadow import compare_parallel as c
from experiments.parallel_shadow import run_parallel as runner


def fake():
    hash_value = "a" * 64
    rows = sorted([c.STANDALONE, c.ROLLBACK, *c.CASES] +
                  [f"test_write_stage.Fake{i // 10}.test_{i:03}" for i in range(95)])
    trace = {name: [] for name in rows}
    trace[c.STANDALONE] = ["load", "report"]
    for name in rows[:59]:
        if name != c.STANDALONE:
            trace[name] = ["delta", "load", "report", "load", "report", "return"]
    if sum(value.count("delta") for value in trace.values()) == 59:
        trace[rows[0]] = []
    reports = {name: [hash_value] * events.count("report") for name, events in trace.items()}
    base_event = dict(name=hash_value, accepted=False, payload=hash_value, injected=False,
                      raised=None, readback=hash_value)
    receipts = {name: [] for name in rows}
    for name in c.CASES:
        receipts[name] = [dict(base_event)]
    receipts[c.ROLLBACK] = [dict(base_event, injected=True), dict(base_event, accepted=True,
                                                           injected=True, raised="OSError", readback=None)]
    fixtures = [name for name in rows if name not in c.CASES and name != c.ROLLBACK]
    for i in range(127):
        receipts[fixtures[i % len(fixtures)]].append(dict(base_event))
    ref = dict(tip=c.TIP, order="forward", verdict="passed", checkout_sha256=hash_value,
               rows=rows, tests=103, successes=103, skipped=0, sha256=c.digest(rows),
               execution_sha256=c.digest(rows), trace=trace, report_hashes=reports,
               receipts=receipts, loads=117, reports=117, deltas=58, receipt_calls=135)
    manifest = {"synthetic": hash_value}
    shards = []
    all_samples = 0
    for index, group in enumerate(c.plan(ref)):
        sample_count = min(len(group), 69 - all_samples) if index == 0 else 69 - all_samples
        all_samples += sample_count
        samples = {name: [] for name in group}
        for i in range(sample_count):
            name = group[i % len(group)]
            empty = c.sha256(b"").hexdigest()
            cold = dict(status=0, stdout_sha256=empty, stderr_sha256=empty, stdout="", stderr="")
            samples[name].append(dict(cold, test=name, ordinal=len(samples[name]), cold=cold, guarded=deepcopy(cold),
                                      calls=internal_calls(),
                                      global_order=c.GLOBALS, matched_seconds=1.0))
        shard_receipts = deepcopy({name: receipts[name] for name in group})
        for name in c.CASES.intersection(group):
            shard_receipts[name][0].update(name="b"*64, payload="b"*64, readback="b"*64)
        group_trace = {name: trace[name] for name in group}
        shards.append(dict(tip=c.TIP, verdict="passed", paired=True, rows=group, execution_sha256=c.digest(group),
                           sources_before=manifest, sources_after=manifest, checkout_sha256=str(index+1)*64,
                           temp_sha256=str(index+3)*64, tests=len(group), successes=len(group), skipped=0,
                           errors=0, failures=0, expected_failures=0, unexpected_successes=0, trace=group_trace,
                           report_hashes={name: reports[name] for name in group}, receipts=shard_receipts,
                           validation=samples, validation_calls=sample_count,
                           calls=dict(parsed=100, reused=1511), native_calls=3, native_above=2, native_single=1,
                           loads=sum(x.count("load") for x in group_trace.values()),
                           reports=sum(x.count("report") for x in group_trace.values()),
                           deltas=sum(x.count("delta") for x in group_trace.values())))
    by_test = {name: samples for shard in shards for name, samples in shard["validation"].items()}
    samples = [sample for name in rows for sample in by_test[name]]
    for position in c.FALLBACK_POSITIONS:
        set_fallback(samples[position])
    return ref, shards, manifest, deepcopy(samples)


def set_fallback(sample):
    sample.update(fallback=c.FALLBACK_REASON, fallback_seconds=1.0, global_order=[],
                  calls={"source_guard": 1, "runtime_source_guard": 1}, fallback_cold=deepcopy(sample["cold"]))


def set_internal(sample):
    for key in ("fallback", "fallback_seconds", "fallback_cold"):
        sample.pop(key)
    sample.update(global_order=c.GLOBALS, calls=internal_calls())


def internal_calls():
    return dict(dict.fromkeys([*c.GLOBALS, "source_guard", "runtime_source_guard"], 1),
                read=29, parse=29, misses=28, minimal_schema_errors=28, jsonschema_errors=28)


class Checker(unittest.TestCase):
    def test_guarded_only(self):
        reference, paired, manifest, validation = fake()
        guarded = deepcopy(paired)
        for shard in guarded:
            shard["paired"] = False
            for samples in shard["validation"].values():
                for sample in samples:
                    del sample["matched_seconds"]
                    del sample["cold"]
        reference_shards = paired
        with patch.object(c, "WORK", tuple(map(c.work, reference_shards))), patch.object(c, "ROSTER", c.digest(reference["rows"])), patch.object(c, "TRACE", c.canonical_hash(reference["trace"])):
            result = c.compare(reference, guarded, manifest, validation, paired=False)
            self.assertEqual(result["counts"]["cold_subprocesses"], 21)
            self.assertEqual(result["counts"]["validations"], 69)
            runner.check_guarded_previous(guarded, paired)
            with self.assertRaises(ValueError):
                runner.verify_prerequisite(None, None, {}, [])
            with self.assertRaises(ValueError):
                c.compare(reference, guarded, manifest, validation)
            sample = next(item for shard in guarded for values in shard["validation"].values() for item in values if "fallback" in item)
            del sample["fallback_cold"]
            with self.assertRaises(ValueError):
                c.compare(reference, guarded, manifest, validation, paired=False)

    def test_controls(self):
        reference, shards, manifest, validation = fake()
        reference_shards = shards
        with patch.object(c, "WORK", tuple(map(c.work, reference_shards))), patch.object(c, "ROSTER", c.digest(reference["rows"])), patch.object(c, "TRACE", c.canonical_hash(reference["trace"])):
            result = c.compare(reference, shards, manifest, validation)
            self.assertFalse(result["release_eligibility"])
            self.assertEqual(result["counts"]["validation_fallbacks"], 21)
            self.assertEqual(result["counts"]["cold_subprocesses"], 90)
            for mutation in ("native count", "roster", "overlap", "lost report", "bad readback", "diagnostic", "source",
                             "missing fallback", "shifted fallback", "extra fallback", "wrong reason", "missing fallback cold"):
                broken = deepcopy(shards)
                child = broken[0]
                by_test = {name: values for shard in broken for name, values in shard["validation"].items()}
                samples = [sample for name in reference["rows"] for sample in by_test[name]]
                if mutation == "native count":
                    child["native_calls"] += 1
                elif mutation == "roster":
                    a, b = [key for key, group in child["validation"].items() if group][:2]
                    item = child["validation"][a].pop()
                    item.update(test=b, ordinal=0)
                    child["validation"][b][0]["ordinal"] = 1
                    child["validation"][b].insert(0,item)
                elif mutation == "overlap":
                    child["rows"].append(shards[1]["rows"][0])
                elif mutation == "lost report":
                    next(v for v in child["report_hashes"].values() if v).pop()
                elif mutation == "bad readback":
                    next(v[0] for v in child["receipts"].values() if v)["readback"] = None
                elif mutation == "diagnostic":
                    next(v[0] for v in child["validation"].values() if v)["stdout_sha256"] = "f"*64
                elif mutation == "source":
                    child["sources_after"] = {"synthetic": "f"*64}
                elif mutation == "missing fallback":
                    set_internal(samples[13])
                elif mutation == "shifted fallback":
                    set_internal(samples[13])
                    set_fallback(samples[14])
                elif mutation == "extra fallback":
                    set_fallback(samples[14])
                elif mutation == "wrong reason":
                    samples[13]["fallback"] = "different reason"
                else:
                    samples[13].pop("fallback_cold")
                with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                    c.compare(reference, broken, manifest, validation)


if __name__ == "__main__":
    unittest.main()
