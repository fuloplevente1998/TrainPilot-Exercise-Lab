"""TrainPilot #468 – Blender nélküli előellenőrző mind a 140 spec.json és .py fájlra."""
import ast
import csv
import json
import os
import sys


def main():
    pilot_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    scripts_dir = os.path.join(pilot_dir, "scripts")

    # 1. Python szintaxis és sablon-szótár ellenőrzése
    templates_src = open(os.path.join(scripts_dir, "tp_templates.py"), encoding="utf-8").read()
    tree = ast.parse(templates_src)
    registered_templates = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name) and t.id == "TEMPLATE_BUILDERS":
                    for k in node.value.keys:
                        registered_templates.add(k.value)

    for fn in sorted(os.listdir(scripts_dir)):
        if fn.endswith(".py"):
            ast.parse(open(os.path.join(scripts_dir, fn), encoding="utf-8").read())

    # 2. Mind a 140 gyakorlat spec.json ellenőrzése
    tsv_path = os.path.join(pilot_dir, "assignments.tsv")
    rows = list(csv.DictReader(open(tsv_path, encoding="utf-8"), delimiter="\t"))
    assert len(rows) == 140, f"Elvárt 140 sor, talált: {len(rows)}"

    missing = []
    unknown_tpl = []
    for r in rows:
        eid = r["exercise_id"].strip()
        sp = os.path.join(pilot_dir, eid, "spec.json")
        if not os.path.exists(sp):
            missing.append(eid)
            continue
        spec = json.load(open(sp, encoding="utf-8"))
        assert spec["exercise_id"] == eid
        tpl = spec["template"]
        if tpl not in registered_templates:
            unknown_tpl.append((eid, tpl))

    assert not missing, f"Hiányzó spec.json: {missing}"
    assert not unknown_tpl, f"Ismeretlen sablon: {unknown_tpl}"
    # 3. Alváltozatok (subvariant) lefedettségének ellenőrzése
    for r in rows:
        eid = r["exercise_id"].strip()
        spec = json.load(open(os.path.join(pilot_dir, eid, "spec.json"), encoding="utf-8"))
        sub = spec.get("params", {}).get("subvariant", "")
        assert sub, f"Hiányzó subvariant: {eid}"
    print(
        f"[VALIDATE OK] 140/140 spec.json érvényes, "
        f"{len(registered_templates)} sablon regisztrálva, "
        f"minden .py fájl szintaktikailag tiszta!"
    )


if __name__ == "__main__":
    main()
