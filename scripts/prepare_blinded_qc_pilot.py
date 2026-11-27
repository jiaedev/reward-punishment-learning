"""Prepare a blinded endpoint QC pilot from existing saved EEG arrays."""
import argparse
from collections import Counter
import csv
from html import escape
import math
from pathlib import Path
import random
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mne.channels import make_standard_montage
from mne.time_frequency import morlet
import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment

from prepare_cohort_qc_handoff import pilot_paths, pilot_support
from review_ica_components import FRONTAL
from validate_clean_epochs import FREQS, FS, ROI, ROOT, digest, read, rows, write_json

INVENTORY = ROOT / "results/stage7c-qc-handoff-final/inventory.json"
PRIVATE = ROOT / "data/derivatives/stage7c_qc_pilot_private_v1"
SEED = 20261127
OFFSET = np.arange(-768, 1537)
KERNELS = morlet(FS, FREQS, n_cycles=7, zero_mean=True)
HALVES = np.array([len(w) // 2 for w in KERNELS])
DISPLAY = (-153, 1024)
BASE = (-153, -103)
EARLY = (128, 256)
STRATA = dict(complex=4, step=4, hf=4, low_baseline=4, late_geometry=4, designated=3)
ENDPOINTS = ("early_fmtheta", "late_tfr")
COLUMNS = ("display_id", "endpoint", "technical_usability", "disposition", "reason_code", "reason_note",
           "confidence", "insufficient_evidence", "elapsed_seconds", "reviewer", "researcher_approval")
CSS = """body{font:16px system-ui;margin:2em auto;max-width:1450px;padding:0 20px;color:#19272d}
h1,h2{color:#154754}a{color:#075a73}img{max-width:100%;height:auto}table{border-collapse:collapse}
th,td{border:1px solid #c5d1d4;padding:6px 9px;text-align:left}th{background:#e8f1f2}
nav{display:flex;justify-content:space-between;gap:18px}li{margin:.4em 0}code{background:#eef3f4;padding:2px}"""


def html(path, title, body):
    path.write_text(f'<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" '
                    f'content="width=device-width,initial-scale=1"><title>{escape(title)}</title><style>{CSS}</style>'
                    f'<main><h1>{escape(title)}</h1>{body}</main></html>\n', encoding="utf-8")


def csv_out(path, records, fields):
    with path.open("x", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fields)
        writer.writeheader()
        writer.writerows(records)


def hold_eligible(row, stratum):
    flags = set(row["signal_flags"].split())
    if stratum == "complex":
        return len(flags) >= 2
    if stratum == "late_geometry":
        return row["late_tfr"] == "technical_unavailable"
    if stratum == "designated":
        return not flags and row["early_reason"] == "designated review case"
    return flags == {stratum}


def source_context(entry):
    pid = entry["participant"]
    if pid in ("sub-s1", "sub-s2"):
        return pilot_paths(pid)
    approval = read(ROOT / entry["ica"]["approval"]["path"])
    measures = ROOT / approval["derivative"]
    return dict(measures=measures, epoch=measures / "epochs.npy", grid=measures / "epoch_times_s.npy",
                continuous=ROOT / entry["review_signal"], geometry=ROOT / approval["public"] / "validation.json")


def verify_ref(ref):
    file = ROOT / ref["path"]
    assert digest(file) == ref["sha256"], file
    return file


def ocular_score(epoch, channels):
    anterior = epoch[[channels.index(c) for c in FRONTAL]].mean(axis=0)
    aux = epoch[[channels.index("EOG1"), channels.index("EOG2")]]
    def normalized(x):
        centered = x - x.mean(axis=-1, keepdims=True)
        den = np.linalg.norm(centered, axis=-1, keepdims=True)
        return np.divide(centered, den, out=np.zeros_like(centered), where=den > 0)
    candidates = [np.max(np.abs(normalized(aux[:, i:i+512]) @ normalized(anterior[i:i+512])))
                  for i in range(0, 768 + EARLY[1] + int(HALVES.max()) - 511, 128)]
    return float(max(candidates))


def load_cohort():
    cohort = {}
    for entry in read(INVENTORY)["participants"]:
        pid = entry["participant"]
        masked = rows(verify_ref(entry["masked_review"]))
        lookup = rows(verify_ref(entry["rejoin_key"]))
        coordinate_source = rows(verify_ref(entry["ica"]["coordinates"]))
        context = source_context(entry)
        geometry = read(context["geometry"])
        channels = geometry["channels"]
        data = np.load(context["epoch"], mmap_mode="r")
        assert data.shape == (560, 66, 2305) and np.array_equal(np.load(context["grid"]), OFFSET / FS)
        assert len(set(channels)) == 66 and set(FRONTAL + ROI + ["EOG1", "EOG2"]) <= set(channels)
        assert len({r["review_id"] for r in masked}) == len({r["review_id"] for r in lookup}) == 560
        assert {r["review_id"] for r in masked} == {r["review_id"] for r in lookup}
        assert all(r["final_decision"] == "pending" for r in masked)
        joined = {}
        for r in lookup:
            src = coordinate_source[int(r["epoch_index"])]
            assert (r["task"], r["trial"], r["feedback_output"]) == (
                src["task"], src["trial_number"], src["output_feedback_sample"])
            joined[r["review_id"]] = dict(r, block=int(src["block"]))
        cohort[pid] = dict(masked=masked, lookup=joined, data=data, channels=channels,
                           geometry=geometry, context=context)
    return cohort


def plan_sample(cohort, rng):
    pids = sorted(cohort)
    slots = [stratum for stratum, n in STRATA.items() for _ in range(n)]
    available = []
    for pid in pids:
        held = [r for r in cohort[pid]["masked"] if r["early_fmtheta"] == "hold"]
        available.append([any(hold_eligible(r, s) for r in held) for s in slots])
    available = np.array(available)
    costs = np.array([[rng.random() for _ in slots] for _ in pids])
    idx, assigned = linear_sum_assignment(costs + 1000 * ~available)
    assert np.all(available[idx, assigned])
    targeted = set(rng.sample(pids, 8))
    draw_order = rng.sample(pids, len(pids))
    plan = dict(seed=SEED, protocol="stage7c_endpoint_qc_pilot_v1", inventory_sha256=digest(INVENTORY),
                generator_sha256=digest(Path(__file__)), hold_quotas=STRATA, participant_draw_order=draw_order,
                strata={pids[i]: dict(hold=slots[j], include="ocular_purpose" if pids[i] in targeted else "random")
                        for i, j in zip(idx, assigned)},
                hold_assignment="Match fixed quotas using per-participant eligibility and seeded random tie costs.",
                trial_draw="Sort eligible IDs, then use a seeded uniform draw. Draw hold before include for each participant.",
                ocular_rank="Maximum absolute correlation of the frontal average with either auxiliary channel in "
                           "1-s windows stepped 0.25 s within the saved early-support envelope. Draw from the top 10%; "
                           "this is a sampling rank only.",
                replacement="Choose the next seeded draw in the same stratum for a missing technical payload and log it. "
                            "Stop if a stratum or participant cannot be supplied. No replacement based on reviewer judgment.",
                repeat_rule="Three held and three inclusion presentations chosen at random among selected trials. "
                            "Mix with other presentations and use at least 15 intervening presentations between copies.",
                id_rule="Independent random display tokens; no participant or source-order code.")
    write_json(PRIVATE / "sampling_plan.json", plan)
    return plan


def select(cohort, plan, rng):
    chosen, designated = [], []
    for pid in plan["participant_draw_order"]:
        entry = cohort[pid]
        attributed = plan["strata"][pid]
        masked = sorted(entry["masked"], key=lambda row: row["review_id"])
        designated.extend(dict(participant=pid, review_id=r["review_id"])
                          for r in masked if r["early_fmtheta"] == "hold" and hold_eligible(r, "designated"))
        held = [r for r in masked if r["early_fmtheta"] == "hold" and hold_eligible(r, attributed["hold"])]
        included = [r for r in masked if r["early_fmtheta"] == "recommend_include"]
        top = []
        if attributed["include"] == "ocular_purpose":
            def score(r):
                i = int(entry["lookup"][r["review_id"]]["epoch_index"])
                return ocular_score(entry["data"][i], entry["channels"])
            top = sorted(included, key=lambda r: (-score(r), r["review_id"]))[:math.ceil(len(included)/10)]
            included = sorted(top, key=lambda r: r["review_id"])
        for pool, group in ((held, attributed["hold"]), (included, attributed["include"])):
            candidates = rng.sample(pool, len(pool))
            for row in candidates:
                i = int(entry["lookup"][row["review_id"]]["epoch_index"])
                if not np.isfinite(entry["data"][i]).all():
                    continue
                chosen.append(dict(participant=pid, review_id=row["review_id"], stratum=group,
                                   pool_size=len(pool), draw_rank=candidates.index(row)+1, masked=row))
                break
            else:
                raise ValueError(f"Missing usable sampling payload for {pid} / {group}")
    selected = {(r["participant"], r["review_id"]) for r in chosen}
    assert len(selected) == 46 and len(designated) == 17
    for row in designated:
        row["sampled"] = (row["participant"], row["review_id"]) in selected
    csv_out(PRIVATE / "designated_queue.csv", designated, ("participant", "review_id", "sampled"))
    return chosen


def presentations(chosen, rng):
    repeated = []
    for status in ("hold", "recommend_include"):
        repeated.extend(rng.sample([r for r in chosen if r["masked"]["early_fmtheta"] == status], 3))
    all_rows = chosen + repeated
    while True:
        rng.shuffle(all_rows)
        if all(np.diff([i for i, row in enumerate(all_rows) if row is item])[0] >= 16 for item in repeated):
            break
    names = rng.sample(range(2**40), len(all_rows))
    return [dict(r, display_id=f"K{n:010X}") for r, n in zip(all_rows, names)]


def support_rows(block, center):
    lower, upper = block["output_start"] - center, block["output_stop"] - 1 - center
    result = []
    for frequency, half, kernel in zip(FREQS, HALVES, KERNELS):
        taps = np.abs(kernel)**2
        delta = np.arange(-half, half+1)
        earliest, latest = max(DISPLAY[0], lower + half), min(DISPLAY[1], upper - half)
        def missing_power(t):
            return 100 * taps[(t + delta < OFFSET[0]) | (t + delta > OFFSET[-1])].sum() / taps.sum()
        result.append((f"{frequency:.2f}", f"{half / FS:.3f}", f"{(BASE[0]-half)/FS:.3f} ~ {(BASE[1]+half)/FS:.3f}",
                       f"{(EARLY[0]-half)/FS:.3f} ~ {(EARLY[1]+half)/FS:.3f}",
                       f"{earliest/FS:.3f} ~ {latest/FS:.3f}" if earliest <= latest else "—",
                       f"{missing_power(BASE[0]):.3g}", f"{missing_power(DISPLAY[1]):.3g}"))
    return result


def plot_case(out, entry, trial, masked):
    channels = entry["channels"]
    center = int(trial["feedback_output"])
    i = int(trial["epoch_index"])
    block = entry["geometry"]["blocks"][trial["block"]-1]
    epochs = entry["data"][i]
    clean = np.load(entry["context"]["continuous"], mmap_mode="r")
    assert np.array_equal(clean[:, center-768:center+1537], epochs)
    begin = max(center + BASE[0] - int(HALVES.max()), block["output_start"])
    end = min(center + DISPLAY[1] + int(HALVES.max()) + 1, block["output_stop"])
    samples = clean[:, begin:end] * 1e6
    x = (np.arange(begin, end) - center) / FS
    scalp = channels[:64]
    xyz = make_standard_montage("standard_1020").get_positions()["ch_pos"]
    xyz = np.array([xyz[ch][:2] for ch in scalp])
    candidates = list(dict.fromkeys(ch for field in ("step_channels", "amplitude_channels", "hf_channels", "low_baseline_channel")
                                    for ch in re.findall(r"[A-Za-z]+[0-9z]+", masked[field]) if ch in scalp))
    local_steps = abs(np.diff(samples[:64], axis=1))
    offsets = [float(v) for v in masked["held_step_offset_s"].split()]
    if offsets:
        anchor = min(offsets, key=abs)
        col = np.clip(np.searchsorted(x[1:], anchor), 0, len(x)-2)
        focus = int(local_steps[:, col].argmax())
    else:
        indices = [channels.index(ch) for ch in candidates] or list(range(64))
        r, col = np.unravel_index(local_steps[indices].argmax(), (len(indices), len(x)-1))
        focus = indices[r]
        anchor = float(x[col+1])
    near = np.argsort(np.linalg.norm(xyz - xyz[focus], axis=1))
    subset = list(dict.fromkeys([scalp[focus]] + candidates[:4] + [scalp[j] for j in near[1:4]]))
    groups = [("Frontal", FRONTAL), ("ROI", ROI), ("Auxiliary", ["EOG1", "EOG2"]), ("Focus and neighbors", subset)]
    fig, axes = plt.subplots(2, 2, figsize=(15, 10), layout="constrained")
    for ax, (name, labels) in zip(axes.ravel(), groups):
        wave = samples[[channels.index(ch) for ch in labels]]
        radius = max(float(np.max(np.abs(wave))), 1.0)
        spacing = radius * 2.15
        y = np.arange(len(labels))[::-1] * spacing
        ax.plot(x, (wave + y[:, None]).T, color="#174c67", lw=.57)
        ax.axvspan(x[0], -1.5, facecolor="#505559", alpha=.10)
        if x[-1] > 3:
            ax.axvspan(3, x[-1], facecolor="#505559", alpha=.10)
        for lo, hi, color in ((-1.5, -717/FS, "#ce9419"), (BASE[0]/FS, BASE[1]/FS, "#206ab7"),
                              (EARLY[0]/FS, EARLY[1]/FS, "#158457")):
            ax.axvspan(lo, hi, color=color, alpha=.18)
        ax.axvline(0, color="black", ls=":", lw=.8)
        ax.axvline(2, color="#69666a", ls=":", lw=.8)
        ax.axvspan(anchor-.12, anchor+.12, color="#b64c6c", alpha=.08)
        ax.axvline(anchor, color="#b64c6c", lw=.7, ls="--")
        ax.set_yticks(y, labels)
        ax.set(xlabel="Seconds from feedback", title=f"{name} | vertical row spacing {spacing:.1f} reader-scaled uV eq.",
               xlim=(BASE[0]/FS-HALVES.max()/FS, (DISPLAY[1]+HALVES.max())/FS))
    fig.savefig(out / "waveforms.png", dpi=120, metadata={"Software": "Matplotlib"})
    plt.close(fig)

    fig, (a, b) = plt.subplots(1, 2, figsize=(12, 4), layout="constrained")
    signed = samples[:64, col+1] - samples[:64, col]
    limit = max(np.max(abs(signed)), 1.0)
    img = a.scatter(*xyz.T, c=signed, cmap="RdBu_r", vmin=-limit, vmax=limit, s=30)
    for label in set(subset + ROI):
        j = scalp.index(label)
        a.annotate(label, xyz[j], xytext=(3, 3), textcoords="offset points", fontsize=7)
    fig.colorbar(img, ax=a, label="Signed adjacent-sample change (uV eq.)")
    a.set(title=f"Scalp electrodes at focus {anchor:+.3f} s", aspect="equal")
    a.axis("off")
    mixed = np.full((len(FREQS), 2*int(HALVES.max())+1), np.nan)
    for j, (half, kernel) in enumerate(zip(HALVES, KERNELS)):
        start = int(HALVES.max()-half)
        energy = np.abs(kernel)**2
        mixed[j, start:start+len(kernel)] = energy / energy.max()
    img = b.imshow(mixed, origin="lower", aspect="auto", cmap="viridis",
                   extent=(-HALVES.max()/FS, HALVES.max()/FS, FREQS[0]-.11, FREQS[-1]+.11), vmin=0, vmax=1)
    fig.colorbar(img, ax=b, label="Squared kernel magnitude / row peak")
    b.set(xlabel="Seconds from convolution center", ylabel="Hz", title="Morlet kernel weights")
    fig.savefig(out / "support.png", dpi=130, metadata={"Software": "Matplotlib"})
    plt.close(fig)

    path = entry["context"]["measures"] / "baseline_power.npy"
    baseline = np.load(path, mmap_mode="r")[i]
    assert baseline.shape == (len(ROI), len(FREQS))
    checks = np.isfinite(baseline) & (baseline > 0)
    listed = ", ".join(candidates) or "—"
    summary = (f"<p>확인 채널 {escape(listed)}. 그림의 분홍색 범위 {anchor-.12:+.3f}~{anchor+.12:+.3f}초는 중심 "
               "주변의 확인 창입니다. 실제 교란의 시작과 끝은 파형을 보고 기록하세요.</p>"
               f"<p>저장된 분모 검사 {int(checks.sum())} / {checks.size}개 ROI × 주파수에서 양수·유한. "
               f"기존 저 baseline 검토 채널 {escape(masked['low_baseline_channel']) or '—'}. "
               f"전체 후기 표시의 동일 구간 지지 {'충족' if pilot_support(dict(output_feedback_sample=center),block)[-1] else '일부 부족'}.</p>")
    heads = ("Hz", "반폭 (s)", "Power baseline 지지 (s)", "초기 ROI 지지 (s)",
             "기록 구간 내 표시 중심 (s)", "첫 baseline 중심 padding 비중 (%)", "+2 s 중심 padding 비중 (%)")
    support = support_rows(block, center)
    assert len(support) == 18 and np.isfinite(samples).all() and x.shape[0] == samples.shape[1]
    table = "<table><thead><tr>" + "".join(f"<th>{h}</th>" for h in heads) + "</tr></thead><tbody>"
    table += "".join("<tr>" + "".join(f"<td>{s}</td>" for s in r) + "</tr>" for r in support) + "</tbody></table>"
    return summary + table


def main(packet):
    packet = packet.resolve()
    if packet.exists() or PRIVATE.exists():
        raise FileExistsError("Use fresh reviewer and private output paths")
    assert not packet.is_relative_to(ROOT)
    PRIVATE.mkdir()
    cohort = load_cohort()
    rng = random.Random(SEED)
    plan = plan_sample(cohort, rng)
    selected = select(cohort, plan, rng)
    ordered = presentations(selected, random.Random(SEED+1))
    packet.mkdir()
    links, reverse = [], []
    for pos, item in enumerate(ordered):
        display = item["display_id"]
        entry = cohort[item["participant"]]
        trial = entry["lookup"][item["review_id"]]
        directory = packet / display
        directory.mkdir()
        support = plot_case(directory, entry, trial, item["masked"])
        previous = ordered[pos-1]["display_id"] if pos else None
        following = ordered[pos+1]["display_id"] if pos+1 < len(ordered) else None
        nav = "<nav>" + (f'<a href="../{previous}/index.html">이전 자료</a>' if previous else "<span></span>")
        nav += '<a href="../index.html">검토 목록</a>'
        nav += (f'<a href="../{following}/index.html">다음 자료</a>' if following else "<span></span>") + "</nav>"
        html(directory / "index.html", display, nav + '<p><img alt="시계열" src="waveforms.png"></p>'
             '<p><img alt="두피 분포 및 커널 가중치" src="support.png"></p>'
             '<p>회색은 기록은 존재하지만 저장 epoch 밖이어서 주 계산에서 0으로 확장된 범위입니다. '
             '표의 padding 비중은 빠진 커널 탭의 제곱합 비율이며 EEG 오차의 상한이 아닙니다.</p>' + support + nav)
        links.append(f'<li><a href="{display}/index.html">{display}</a></li>')
        reverse.append(dict(display_id=display, presentation_order=pos+1, participant=item["participant"],
                            review_id=item["review_id"], epoch_index=trial["epoch_index"], task=trial["task"],
                            trial=trial["trial"], feedback_output=trial["feedback_output"], stratum=item["stratum"],
                            pool_size=item["pool_size"], draw_rank=item["draw_rank"]))
    fields = tuple(reverse[0])
    csv_out(PRIVATE / "presentation_key.csv", reverse, fields)
    for kind in ("human", "ai"):
        csv_out(packet / f"{kind}_blank.csv", [dict(display_id=r["display_id"], endpoint=e)
                for r in reverse for e in ENDPOINTS], COLUMNS)
    html(packet / "index.html", "Stage 7C EEG 판정 파일럿",
         '<p><a href="guide.html">한국어 안내서 열기</a> · <a href="human_blank.csv">연구자 판정표</a></p>'
         '<p>별도의 검토 세션에서 이 화면을 열고, 아래 순서대로 자료를 확인하세요. '
         '판정표는 사본에 입력하세요. ID별로 초기 FMtheta와 후기 표시를 기록합니다.</p><ol>'
         + "".join(links) + "</ol>")
    seen = Counter((r["participant"], r["review_id"]) for r in reverse)
    assert len(seen) == 46 and len(reverse) == len({r["display_id"] for r in reverse}) == 52
    assert Counter(seen.values()) == {1: 40, 2: 6}
    assert Counter(pid for pid, _ in seen) == {pid: 2 for pid in cohort}
    assert all({r["stratum"] for r in selected if r["participant"] == pid} ==
               set(plan["strata"][pid].values()) for pid in cohort)
    for path in packet.rglob("*"):
        if path.suffix == ".png":
            with Image.open(path) as image:
                assert set(image.info) <= {"Software", "dpi"} and image.width > 800
                image.verify()
        elif path.is_file():
            content = path.read_text(encoding="utf-8-sig")
            assert not re.search(r"sub-s\d+|\bREW\b|\bPUN\b|\bQ\d{3}\b|valence|fmtheta_db|"
                                 r"recommend_include|technical_unavailable|repeat_flag|C:[\\/]", content)
    write_json(PRIVATE / "verification.json", dict(participants=len(cohort), unique=len(seen),
               presentations=len(reverse), repeats=6, designated_retained=17, stratum_counts=Counter(
               r["stratum"] for r in selected), epoch_payload_identity=True, archived_key_round_trip=True,
               original_inventory_sha256=digest(INVENTORY)))
    print("52 masked presentations, 46 unique rows, 23 participants; 17 designated cases retained.", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet", type=Path)
    main(parser.parse_args().packet)

