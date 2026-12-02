"""TrainPilot #468 – Kötegelt jelenetépítő, QA és előnézet-generátor (140 ID).

Használat (normál Python 3-ból indítva, meghívja a Blendert):
  python3 scripts/batch_build_and_qa.py --blender /path/to/blender --priority P0
  python3 scripts/batch_build_and_qa.py --blender /path/to/blender --all
  python3 scripts/batch_build_and_qa.py --blender /path/to/blender --ids pushup bench-press rdl
"""
import argparse
import csv
import json
import os
import subprocess
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--blender", default="blender", help="Blender futtatható elérési útja")
    ap.add_argument("--priority", default=None, help="Szűrés prioritásra (P0, P1, P2)")
    ap.add_argument("--template", default=None, help="Szűrés sablonra (pl. pushup)")
    ap.add_argument("--ids", nargs="*", default=None, help="Konkrét exercise_id lista")
    ap.add_argument("--all", action="store_true", help="Mind a 140 gyakorlat felépítése")
    ap.add_argument("--skip-existing", action="store_true", help="Meglévő .blend kihagyása")
    ap.add_argument("--qa", action="store_true", default=True, help="QA futtatása minden jelenetre")
    args = ap.parse_args()

    pilot_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    char_blend = os.path.join(pilot_dir, "shared", "character.blend")
    studio_blend = os.path.join(pilot_dir, "shared", "studio.blend")
    build_py = os.path.join(pilot_dir, "scripts", "build_exercise_scene.py")
    qa_py = os.path.join(pilot_dir, "scripts", "qa_universal.py")
    plan_tsv = os.path.join(pilot_dir, "exercise-video-plan.tsv")

    if not os.path.exists(plan_tsv):
        plan_tsv = os.path.join(pilot_dir, "assignments.tsv")

    rows = []
    with open(plan_tsv, encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            eid = r["exercise_id"].strip()
            if args.ids and eid not in args.ids:
                continue
            if args.priority and r.get("prioritás", "").strip() != args.priority:
                continue
            if args.template and r.get("javasolt sablon", "").strip() != args.template:
                continue
            rows.append(r)

    if not (args.all or args.ids or args.priority or args.template):
        print("Adj meg --all, --priority P0/P1/P2, --template <név> vagy --ids <id1 id2> kapcsolót!")
        sys.exit(1)

    if not rows or (args.ids and set(args.ids) != {r["exercise_id"].strip() for r in rows}):
        ap.error("Üres vagy ismeretlen ID-kiosztás")
    report = []
    for idx, r in enumerate(rows, 1):
        eid = r["exercise_id"].strip()
        ex_dir = os.path.join(pilot_dir, eid)
        spec_json = os.path.join(ex_dir, "spec.json")
        out_blend = os.path.join(ex_dir, f"{eid}.blend")
        qa_json = os.path.join(ex_dir, "qa-report.json")

        if not os.path.exists(spec_json):
            print(f"[{idx}/{len(rows)}] SKIP {eid} (nincs spec.json)")
            report.append({"exercise_id": eid, "status": "MISSING_SPEC"})
            continue

        if not (args.skip_existing and os.path.exists(out_blend)):
            if os.path.exists(out_blend):
                os.remove(out_blend)
            cmd = [
                args.blender, "-b", char_blend,
                "--python-exit-code", "1", "--python", build_py, "--",
                studio_blend, spec_json, out_blend,
            ]
            p = subprocess.run(cmd, capture_output=True, text=True)
            if p.returncode != 0 or not os.path.isfile(out_blend):
                print(f"[{idx}/{len(rows)}] BUILD FAIL {eid}:\n{p.stderr[-600:]}")
                report.append({"exercise_id": eid, "status": "BUILD_FAIL"})
                continue

        if args.qa:
            if os.path.exists(qa_json):
                os.remove(qa_json)
            qcmd = [
                args.blender, "-b", out_blend,
                "--python-exit-code", "1", "--python", qa_py, "--",
                "--json", qa_json,
            ]
            qp = subprocess.run(qcmd, capture_output=True, text=True)
            if qp.returncode == 0 and os.path.exists(qa_json):
                qdata = json.load(open(qa_json, encoding="utf-8"))
                qdata["exercise_id"] = eid
                if qdata.get("eq_overlap_frames", 0) and qdata.get("status") == "PASS":
                    qdata["status"] = "WARN"
                report.append(qdata)
                print(
                    f"[{idx}/{len(rows)}] {qdata['status']} {eid:28s} "
                    f"IK={qdata['max_ik_error_mm']}mm Zmin={qdata['min_body_z_mm']}mm "
                    f"Loop={qdata['loop_drift_mm']}mm"
                )
            else:
                print(f"[{idx}/{len(rows)}] QA FAIL {eid}:\n{qp.stderr[-400:]}")
                report.append({"exercise_id": eid, "status": "QA_FAIL"})

    summary_path = os.path.join(pilot_dir, "batch-qa-summary.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(f"\nKész! Feldolgozva: {len(report)}/{len(rows)}. Összesítő: {summary_path}")

    return 0 if len(report) == len(rows) and all(r.get("status") == "PASS" for r in report) else 1


if __name__ == "__main__":
    sys.exit(main())
