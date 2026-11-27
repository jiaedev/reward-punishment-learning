"""Assemble the approved Stage 7D input from archived measurements and verified feedback keys."""
import argparse
from collections import Counter
import csv
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INVENTORY = Path("results/stage7c-qc-handoff-final/inventory.json")
ALTERNATIVES = ("six_bin_phase_0_db", "six_bin_phase_1_db", "six_bin_phase_2_db", "baseline53_db")
FIELDS = ("participant_id", "task", "trial_number", "feedback_valence", "fmtheta_db",
          *ALTERNATIVES, "signal_flags", "primary_eligible", "qc_eligible")
EXPECTED = {(task, i) for task in ("REW", "PUN") for i in range(1, 281)}
FLAGS = {"amplitude", "step", "hf", "anterior", "tail", "edge", "low_baseline"}
CONSEQUENCES = {("REW", 0): "gain_0_cents", ("REW", 1): "gain_10_cents",
                ("PUN", 0): "noise_delivered", ("PUN", 1): "noise_avoided"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def ref(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def records(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def checked(item, base=ROOT):
    path = base / item["path"]
    require(ref(path) == item["sha256"], f"Archived hash mismatch: {path}")
    return path


def key(row):
    return row["task"], int(row.get("trial_number", row.get("trial")))


def keyed(items, key_field, expected_size):
    mapping = {key_field(x): x for x in items}
    require(len(items) == len(mapping) == expected_size, "Incomplete or duplicate source keys")
    return mapping


def participants(inventory, external):
    for entry in sorted(inventory["participants"], key=lambda e: int(e["participant"].split("s")[-1])):
        pid = entry["participant"]
        paths = {name: checked(entry[name]) for name in ("trial_source", "sensitivity", "masked_review")}
        coords = checked(entry["ica"]["coordinates"])
        trials, alt, coord = (keyed(records(p), key, 560) for p in (paths["trial_source"], paths["sensitivity"], coords))
        masked = keyed(records(paths["masked_review"]), lambda r: r["review_id"], 560)
        lookup = keyed(records(checked(entry["rejoin_key"])), key, 560)
        native = records(checked(entry["source_events"], external))
        require(set(trials) == set(alt) == set(lookup) == set(coord) == EXPECTED, f"{pid}: source trial keys")
        require({x["review_id"] for x in lookup.values()} == set(masked), f"{pid}: masked join")
        counts = Counter()
        output = []
        for task, trial in sorted(EXPECTED, key=lambda k: (k[0] != "REW", k[1])):
            uid = (task, trial)
            row, option, coordinate, join = trials[uid], alt[uid], coord[uid], lookup[uid]
            qc = masked[join["review_id"]]
            binary_col = "feedback_event_binary" if pid == "sub-s1" else "positive_feedback"
            line_col = "feedback_tsv_line" if pid == "sub-s1" else "source_tsv_line"
            require(row["participant_id"] == pid and row["trial_excluded"] == "False"
                    and qc["final_decision"] == "pending", f"{pid} {uid}: identity or exclusion")
            require(join["epoch_index"] == row["epoch_index"]
                    and join["feedback_output"] == row["output_feedback_sample"], f"{pid} {uid}: epoch join")
            require(all(row[k] == coordinate[k] for k in
                        (line_col, binary_col, "output_feedback_sample", "native_feedback_sample")),
                    f"{pid} {uid}: coordinate mismatch")
            line = int(row[line_col])
            require(2 <= line <= len(native) + 1, f"{pid} {uid}: native event line out of range")
            source = native[line - 2]
            bit = int(row[binary_col])
            valence = ["negative", "positive"][bit] if bit in (0, 1) else None
            marker = "".join(source["value"].split()).replace("_", "")
            require(valence == row["feedback_valence"] and source["sample"] == row["native_feedback_sample"]
                    and marker == f"S{(60 if task == 'REW' else 80) + bit}", f"{pid} {uid}: feedback mapping")
            if pid == "sub-s1":
                require(row["feedback_consequence"] == CONSEQUENCES[task, bit]
                        and row["technical_valid"] == "True", f"{pid} {uid}: historical trial validity")
            else:
                require(all(row[f] == "True" for f in ("epoch_in_block", "baseline_support_in_block",
                                                        "roi_support_in_block")), f"{pid} {uid}: initial support")
            require(qc["early_fmtheta"] in ("recommend_include", "hold"), f"{pid} {uid}: early availability")
            flags = qc["signal_flags"]
            require(set(flags.split()) <= FLAGS, f"{pid} {uid}: flag vocabulary")
            primary = row["fmtheta_db"]
            if "primary_db" in option:
                require(float(primary) == float(option["primary_db"]), f"{pid} {uid}: pilot primary mismatch")
            measurements = {f: option[f] for f in ALTERNATIVES}
            require(all(math.isfinite(float(x)) for x in (primary, *measurements.values())),
                    f"{pid} {uid}: missing or nonfinite measurement")
            counts.update(("all", "qc_empty" if flags == "" else "qc_flagged", qc["early_fmtheta"]))
            output.append(dict(participant_id=pid, task=task, trial_number=trial, feedback_valence=valence,
                               fmtheta_db=primary, **measurements, signal_flags=flags, primary_eligible=1,
                               qc_eligible=int(flags == "")))
        provenance = dict(participant_id=pid, counts=dict(counts), native_events=entry["source_events"],
                          coordinates=entry["ica"]["coordinates"],
                          **{name: entry[name] for name in paths})
        yield output, provenance


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    target = args.output_dir
    config = json.loads((ROOT / "config.local.json").read_text(encoding="utf-8"))
    external = ROOT / config["data_root"]
    inventory_file = ROOT / INVENTORY
    inventory = json.loads(inventory_file.read_text(encoding="utf-8"))
    require(inventory["technical_processing_complete"] == 23 and inventory["masked_review_rows"] == 12880,
            "Unexpected technical cohort")
    rows, sources = [], []
    for output, provenance in participants(inventory, external):
        rows.extend(output)
        sources.append(provenance)
    require(len({r["participant_id"] for r in rows}) == 23 and len(rows) == 12880, "Cohort keys")
    require(sum(x["qc_eligible"] for x in rows) == 10187
            and sum(x["counts"]["recommend_include"] for x in sources) == 10170, "Approved QC sets differ")
    target.mkdir(parents=True, exist_ok=False)
    input_file = target / "analysis_input.tsv"
    with input_file.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    with (target / "input_provenance.json").open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(dict(approval_commit="51e4df95d30d9b03c6c136bada15139b5397ca22",
                       dataset="OpenNeuro ds004295 v1.0.0", inventory=dict(path=INVENTORY.as_posix(),
                       sha256=ref(inventory_file)), assembly_script_sha256=ref(Path(__file__)),
                       input_file=dict(path=input_file.name, sha256=ref(input_file)),
                       qc_field="Exact zero-length archived signal_flags",
                       feedback_codes={"S60": "REW no gain", "S61": "REW gain",
                                       "S80": "PUN punishment delivered", "S81": "PUN punishment avoided"},
                       source_key_validation="Native event row and sample, stage 7C coordinate, archive epoch index "
                       "and local one-to-one masked join checked for each trial.",
                       source_rows=sources, counts=dict(participants=23, primary=12880, qc_empty=10187,
                                                       provisional_recommend_include=10170)), stream, indent=2)
        stream.write("\n")
    print("Input verified: 23 participants, 12,880 unique trials, 10,187 empty-flag trials.")


if __name__ == "__main__":
    main()

