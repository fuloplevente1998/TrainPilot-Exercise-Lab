# TrainPilot #468 – Teljes 140 gyakorlatos 3D jelenetépítő és QA csomag

Ez a csomag mind a **140** gyakorlathoz (`exercise-video-plan.tsv` / `native-catalog-main-7473.json`)
tartalmazza a paraméterezett `<exercise_id>/spec.json` specifikációt és a közös Blender Python
jelenetépítő (`scripts/build_exercise_scene.py`) + sablonkönyvtár (`scripts/tp_templates.py`,
`scripts/tp_rig.py`, `scripts/tp_props.py`) + univerzális QA (`scripts/qa_universal.py`) modulokat.

## Könyvtárszerkezet (`docs/design/468/video/pilot/`)
- `scripts/tp_rig.py` – `AthleteRig`: `TP_Athlete` IK láncok (`CT_Hand.L/R`, `CT_Foot.L/R`, pólusok),
  tenyér/ujj és talp orientáció-megoldó, gerinc/fej/lapocka pózoló, Bezier simítás, kamera-beállító.
- `scripts/tp_props.py` – `PropFactory`: procedurális `EQ_*` eszközök (kétkezes és EZ-rúd, kézisúlyzó,
  kettlebell, vízszintes/ferde/Scott/45°-os pad, erőkeret, húzódzkodó, tolódzkodó, plyo doboz,
  csigás állomás dinamikus kábellel, gumiszalag horgonnyal, edzőtermi gépek, landmine T-rúd, kerékpár).
- `scripts/tp_templates.py` – Mind az **52 `javasolt sablon`** (és 140 gyakorlat-alváltozat)
  kinematikai generátora (`TEMPLATE_BUILDERS`).
- `scripts/build_exercise_scene.py` – Egyetlen jelenet összeállítása Blender CLI-ből.
- `scripts/qa_universal.py` – Univerzális geometriai/biomechanikai ellenőrző (IK hiba, padlószint,
  test–eszköz BVH metszés, zárt hurok).
- `scripts/batch_build_and_qa.py` – Kötegelt építés és QA prioritás (`P0`, `P1`, `P2`), sablon vagy `--all` szerint.
- `scripts/validate_all_specs.py` – Blender nélküli előellenőrző szkript.
- `<exercise_id>/spec.json` – Mind a 140 gyakorlat egyedi kinematikai és kameraspecifikációja.

## Gyors indítás
```bash
cd docs/design/468/video/pilot

# 1. Pre-flight ellenőrzés Blender nélkül:
python3 scripts/validate_all_specs.py

# 2. Egyetlen jelenet építése és QA-ja (példa: bench-press):
blender -b shared/character.blend --python scripts/build_exercise_scene.py -- \
  shared/studio.blend bench-press/spec.json bench-press/bench-press.blend
blender -b bench-press/bench-press.blend --python scripts/qa_universal.py

# 3. Összes P0 (vagy --all) kötegelt építése és QA-ja:
python3 scripts/batch_build_and_qa.py --blender /path/to/blender --priority P0
```

> Megjegyzés: A már elkészült `t-bar-row/blender/` és `t-bar-row/t-bar-row.blend` kézzel finomhangolt
> referenciafájlokat ez a csomag nem írja felül; a `t-bar-row/spec.json` külön áll rendelkezésre
> összehasonlításra.

## Javítások (v2 – teljes 140 gyakorlatos csomag)
- **Csigás és gumiszalagos jelenetek (17 gyakorlat):** `EQ_Cable.*` és `EQ_Band.*` dinamikus `scale` kulcskockázása, a kötélvégek (`EQ_RopeEnd.L/R`) és csigás rudak (`EQ_CableBar`) kézhez kötése és animálása, valamint oldalsó csigapozíció (`cable-lateral-raise`) és talp alatti gumiszalag-horgony (`band-biceps-curl`, `band-overhead-press`).
- **Fekvő lábhajlító gép (`leg-curl`):** ülő póz helyett valódi hason fekvő (`pitch=+86°`) póz és karos görgőmechanika.
- **Hack guggoló gép (`hack-squat`):** ülő lábtoló póz helyett álló, 45°-os sínen csúszó vállpárnás hack squat mechanika.
- **Felhúzás / RDL / evezés / húzódzkodás IK-elérés (`conventional-deadlift`, `sumo-deadlift`, `rdl`, `stiff-leg-deadlift`, `barbell-row`, `pendlay-row`, `kb-row`, `pullup`, `chinup`, `negative-pullup`, `assisted-pullup-machine`):** a váll–kéz távolság minden fázisban `<= 0.55 m` (`arm_reach` alatt), így megszűnt az IK túlfeszülés.
- **Egylábas guggolás (`single-leg-squat`) és túrázás (`hiking`):** stabil támaszoszlop + súlypont-korrekció `single-leg-squat`-hoz, valamint emelkedős törzsdőlés és magasabb térdemelés `hiking`-hez; arányos fázis-skálázás a pliometrikus gyakorlatoknál.
