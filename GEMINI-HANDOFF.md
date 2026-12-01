# GEMINI-HANDOFF — TrainPilot Exercise Lab (140/140 Katalógus + GitHub Actions Render Workflow)

**Dátum:** 2026-12-01  
**Szerepkör:** Gemini teljes 140 gyakorlatos kódszintű animációs lefedettség + GitHub Actions CPU renderelési csővezeték  
**Katalógus-lefedettség:** `140 / 140` gyakorlat (`12` Batch 01 megőrzött + `120` új `PRIMARY_GEMINI` Batch 02–10 + `8` elkülönített `ALTERNATIVE_GEMINI_CANDIDATE` Batch 11 `pilot/alt/*`)  
**Státusz:** Kód- és statikus ellenőrzés kész (`140 / 140 PASS`), **helyi Blender renderelés és futásidejű Q1–Q7 QA `RENDER_BLOCKED` (Blender 4.3.2 nincs telepítve ebben a munkakörnyezetben).**

---

## 1. Munkamegosztás és elkülönítés (`assignments.tsv`, `production-status.tsv`)

- **Batch 01 (12 ID, érintetlenül megőrizve):** `concentration-curl`, `db-shrug`, `db-front-raise`, `db-triceps-kickback`, `cross-body-hammer-curl`, `single-arm-db-ohp`, `reverse-crunch`, `russian-twist`, `single-leg-glute-bridge`, `superman-hold`, `hollow-hold`, `farmer-carry`.
- **Batches 02–10 (120 ID, `PRIMARY_GEMINI`):** `docs/design/468/video/pilot/<exercise_id>/`
- **Batch 11 — Elkülönített alternatív jelöltek (8 ID, `ALTERNATIVE_GEMINI_CANDIDATE`):** `docs/design/468/video/pilot/alt/<exercise_id>/`
  - `t-bar-row`, `seated-leg-curl`, `bench-press`, `arnold-press`, `plank`, `cycling`, `face-pull`, `one-arm-row`
  - Ezek nem írnak felül semmilyen külső Claude/Codex munkát vagy a meglévő `t-bar-row` pilotot.
- **Közös eredeti fájlok:** `scripts/*`, `shared/*`, `exercise-video-plan.tsv`, `manifest.json` és `app/*` **módosítatlanok**.
- **Teljes nyilvántartás:** `docs/design/468/video/pilot/production-status.tsv` (mind a 140 ID: `CODE_READY` / `RENDER_BLOCKED`).

---

## 2. Újrahasználható modulok és automatizálás

### Közös segédmodulok (`docs/design/468/video/pilot/lib/`)
- `tp_lab_rig.py` — 163 csontos `TP_Athlete` rig-kezelés, dinamikus gerinclánc (`spine_chain`), világ-tengely forgatás, IK beállítás, ujjhajlítás, kulcskockázás, stúdió betöltés / fallback stúdió.
- `tp_lab_equip.py` — procedurális Blender 4.3.2 eszközök (`EQ_*`): kézisúlyzók, egyenes/EZ rudak, kettlebell, sík/döntött/Scott/45°-os padok, erőkeret, húzódzkodó- és tolódzkodó-állvány, plyo box, egy- és kétoldali csigás állványok dinamikus kábellel, gumiszalagok, landmine/T-rúd, lineáris lábtoló/hack gép, forgókaros mell/váll/pec-deck/csípő gépek, térdhajlító/lábnyújtó, vádligép, rásegítéses húzódzkodógép, szobakerékpár, görkorcsolya, emelkedő rámpa.
- `tp_lab_qa.py` — képkockánkénti geometriai és kontaktus QA (`run_geometry_qa`: kéz/láb kontaktus, eszköz-merevség, fix rögzítési pontok stabilitása, padlóhatár, `BVHTree` test–eszköz metszés, statikus tartás drift) és biomechanikai QA (`run_biomech_qa`: fázis-ROM, ciklus-zárás, statikus tartás ellenőrzése).
- `tp_lab_motion_upper.py` — kar-, váll-, nyomó-, evező- és tolódzkodó-családok.
- `tp_lab_motion_lower.py` — guggolás-, kitörés-, csípőhajlítás-, kettlebell- és vádlicsaládok.
- `tp_lab_motion_core_bw.py` — fekvőtámasz-, függeszkedő-, padlótörzs- (statikus `plank`, `side-plank` ismétlés nélkül) és pliometrikus/kardió mozgásformák.
- `tp_lab_motion_machines.py` — csigás, erőgépes, gumiszalagos és kerékpáros sablonok.
- `tp_lab_builder.py` — katalógus- és TSV-vezérelt generátor, egységes `784×576 / 24 fps / néma H.264` paraméterezéssel és azonnali AST + JSON ellenőrzéssel.

### Központi futtató (`docs/design/468/video/pilot/batch_render.py`)
Támogatott funkciók:
1. Jelenetfelépítés (`build_scene.py`, Cycles CPU, `8` / `12` / `24` / `48` samples).
2. Geometriai és biomechanikai QA futtatása (`qa_geometry.py`, `qa_biomech.py`).
3. Sikeres QA után Cycles CPU renderelés scratch PNG-könyvtárba (`--frames-dir`).
4. `784×576`, `24 fps CFR`, néma `H.264/yuv420p` MP4 + `poster.webp` exportálása + Q7 `ffprobe` / timestamp-egyenletesség ellenőrzés.
5. Hibás gyakorlatok elkülönítése (`docs/design/468/video/pilot/failed/<exercise_id>/`).
6. Megszakított renderelés folytatása (`--resume`).
7. Összesített jelentés (`production-report.json`, `production-report.md`, `production-status.tsv`) + CI mátrix feloldás (`--resolve-matrix`) és artifact-összesítés (`--aggregate-dir`).

---

## 3. GitHub Actions renderelő workflow (`.github/workflows/render-exercises.yml`)

- **Futtató:** kizárólag szabványos, ingyenes `ubuntu-24.04` GitHub Actions runner (nincs fizetős runner, külső AI API vagy GPU-szolgáltatás).
- **Környezet:** automatikus Blender 4.3.2 letöltés SHA-256 ellenőrzéssel (`4da1c956673c0485e63054e563ee69198cc8f80d8157dd7592dffc8a6a5592e6`) és gyorsítótárazással (`actions/cache@v4`), plusz `ffmpeg` telepítés.
- **Asset-ellenőrzés:** közös `shared/character.blend` (`6630a6c9...`) és `shared/studio.blend` (vagy `t-bar-row/t-bar-row.blend`, `8b1ffced...`) hash-ellenőrzése.
- **Kézi indítás (`workflow_dispatch`):**
  - `scope`: `test_subset` (alapértelmezett: `db-shrug,hollow-hold,farmer-carry`), `single`, `batch`, `failed`, `all` (`all` csak `confirm_full_catalog=true` esetén indulhat!).
  - `render_mode`: `fast_8` (`8 samples`) vagy `final_48` (`48 samples`), Cycles CPU.
  - Dinamikus `matrix` stratégia: gyakorlatonként külön job, `max-parallel: 6`, `fail-fast: false`.
- **Artifactok (`retention-days: 3`):**
  - Gyakorlatonként: `exercise-<exercise_id>` (`clip.mp4`, `poster.webp`, `qa-geometry.json`, `qa-biomech.json`, `ffprobe.json`, `frame-times.csv`, `render.log`, `SHA256SUMS`, `job-result.json`, hiba esetén `FAILURE_REASON.txt`). **Nyers PNG képkockák nem kerülnek feltöltésre.**
  - Összesítés: `production-summary-report` (`production-report.json`, `production-report.md`, `production-status.tsv`) + `$GITHUB_STEP_SUMMARY` újrafuttatási parancs hibás ID-khoz.

---

## 4. Függőségek és helyi futtatási parancsok

> **Fontos:** Ebben az exportált munkaterületben hiányzik a `blender` bináris, valamint a `docs/design/468/video/pilot/shared/character.blend` és `studio.blend` bináris fájl (`HANDOFF.md` szerint). A nyilvános `TrainPilot-Exercise-Lab` repóban történő futtatás előtt ezeknek rendelkezésre kell állniuk (vagy a `character.blend`-et a `scripts/tp_character.py` scripttel kell előállítani a zárolt MakeHuman forrásokból).

### Előellenőrzés (Blender nélkül is futtatható)
```bash
PYTHONDONTWRITEBYTECODE=1 python3 docs/design/468/video/pilot/batch_render.py --preflight
```

### Első teszteset lokális futtatása (Blender 4.3.2 környezetben)
```bash
python3 docs/design/468/video/pilot/batch_render.py \
  --scope test_subset \
  --ids db-shrug,hollow-hold,farmer-carry \
  --samples 8
```

### GitHub Actions első tesztfuttatás
1. Nyisd meg a `Render Exercises (Cycles CPU + QA)` workflow-t a **Actions** fülön (`Run workflow`).
2. Hagyd meg az alapértelmezett beállításokat: `scope=test_subset`, `exercise_id=db-shrug,hollow-hold,farmer-carry`, `render_mode=fast_8`, `confirm_full_catalog=false`.
3. A 3 teszteset sikeres QA- és Q7-ellenőrzése után indítható a további batch-ek vagy `final_48` futtatás; a teljes 140-es futtatáshoz külön felhasználói jóváhagyás és `confirm_full_catalog=true` szükséges.

---

## 5. Elvégzett statikus ellenőrzések (`2026-12-01`)

- `ast.parse` + `spec.json` sémaellenőrzés (`784×576`, `24 fps`, `audio=false`) mind a **140 / 140** gyakorlatra: **PASS**
- `docs/design/468/video/pilot/lib/*.py` (8 modul) top-level import és `build_scene.py` hívható függvényfeloldás (140/140): **PASS**
- `batch_render.py --preflight` és `--resolve-matrix` (`test_subset`, `all --confirm-full-catalog`): **PASS** (`140 / 140` katalóguslefedettség, `render_gate=RENDER_BLOCKED` Blender és bináris `.blend` hiánya miatt)
- Futásidejű Blender jelenetépítés, Q1–Q7 QA és Cycles renderelés: **`RENDER_BLOCKED`** (GitHub Actions vagy Blender 4.3.2 környezetben futtatandó).
