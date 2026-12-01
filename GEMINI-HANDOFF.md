# GEMINI-HANDOFF — TrainPilot Exercise Lab (Batch 01)

**Dátum:** 2026-12-01  
**Szerepkör:** Gemini Batch 01 kódszintű tesztimplementáció (Claude és Codex átvételéhez)  
**Kívánt ág:** `gemini/batch-01` *(Megjegyzés: ebben a munkaterületben nincs `.git` könyvtár — exportált fájlrendszer-snapshot; a célrepóban a változásokat a `gemini/batch-01` ágra kell commitolni, `main` merge nélkül.)*  
**Státusz:** Kód és statikus ellenőrzés kész (`12/12 PASS`), **Blender renderelés és futásidejű Q1–Q7 QA `BLOCKED` (Blender 4.3.2 nincs telepítve ebben a környezetben).**

---

## 1. Ütközésaudit és `assignments.tsv` állapot

A kiosztott 12 `exercise_id` ellenőrzése az elérhető helyi forrásokkal (`CLAUDE-EXECUTION.md`, `assignments.tsv`, `docs/design/468/video/exercise-video-plan.tsv`, `app/src/main/resources/native-catalog-main-7473.json`, `docs/design/468/manifest.json`):

- **Claude pilot 8 ID** (`t-bar-row`, `seated-leg-curl`, `bench-press`, `arnold-press`, `plank`, `cycling`, `face-pull`, `one-arm-row`): **0 ütközés**.
- **Claude `20 RESERVED` (négy handkey ág) és Codex `NA RESERVED` (aktív ágak teljes leltára):** A távoli áglisták és képernyőképek ebben az exportált snapshotban nem elérhetők; a felhasználó kifejezett Batch 01 engedélye alapján az `assignments.tsv` Gemini sora `CODE_READY_RENDER_BLOCKED` státuszra frissült. A végső PR/merge előtt Claude és Codex összeveti a távoli ágakkal.
- **Variáció-megjegyzés (`cross-body-hammer-curl`):** A TSV jelzi a közös YouTube URL-t (`zC3nLlEvin4`) a `hammer-curl`-lel; az implementáció szigorúan a keresztirányú, ellentétes váll felé mutató váltott karos pályát építi meg.
- **Közös rig és Android-repó:** `tp_character.py`, `tp_studio.py`, `build_tbar_scene.py`, `qa_geometry.py`, `qa_biomech.py`, `shared/*` és `app/src/main/resources/native-catalog-main-7473.json` **módosítatlan**.

---

## 2. Elkészült 12 gyakorlat és fájlhivatkozások

Minden gyakorlat önálló mappában található `docs/design/468/video/pilot/<exercise_id>/` alatt (`spec.json`, `build_scene.py`, `qa_geometry.py`, `qa_biomech.py`, `README.md`):

| # | `exercise_id` | Sablon | Eszköz | Megjegyzés / Változatdöntés | Mappa |
|---:|---|---|---|---|---|
| 1 | `concentration-curl` | `curl-supported` | `1 kézisúlyzó` | Ülő egykezes (`EQ_Bench`), jobb felkar–belső comb kontaktus végig, bal kéz combtámasz | `docs/design/468/video/pilot/concentration-curl/` |
| 2 | `db-shrug` | `shrug` | `2 kézisúlyzó` | Álló, nyújtott kar (`<=15°`), tisztán függőleges vállöv-emelés, nincs körzés | `docs/design/468/video/pilot/db-shrug/` |
| 3 | `db-front-raise` | `raise-free` | `2 kézisúlyzó` | Álló egyidejű előreemelés vállmagasságig, enyhe könyökhajlítás (`~14°`) | `docs/design/468/video/pilot/db-front-raise/` |
| 4 | `db-triceps-kickback` | `extension-hinge` | `1 kézisúlyzó + támasz` | Döntött törzs, bal kéz fixen `EQ_Bench`-en, jobb felkar törzzsel párhuzamos | `docs/design/468/video/pilot/db-triceps-kickback/` |
| 5 | `cross-body-hammer-curl` | `curl-free` | `2 kézisúlyzó` | Semleges fogás, váltott karú keresztirányú pálya az ellentétes váll felé | `docs/design/468/video/pilot/cross-body-hammer-curl/` |
| 6 | `single-arm-db-ohp` | `press-overhead` | `1 kézisúlyzó` | Álló egykezes nyomás (TSV javaslat), törzs függőleges (`<=3°` oldalbillenés) | `docs/design/468/video/pilot/single-arm-db-ohp/` |
| 7 | `reverse-crunch` | `core-floor` | `testsúly` | Hanyatt 90/90, medence felgördítése, kezek és felső hát a padlón | `docs/design/468/video/pilot/reverse-crunch/` |
| 8 | `russian-twist` | `core-rotation` | `testsúly` | Saroktámaszos kezdőbarát változat (`beginnerSafe=true`), gerinc/vállöv forog (`±36°`), medence fix | `docs/design/468/video/pilot/russian-twist/` |
| 9 | `single-leg-glute-bridge` | `bridge` | `testsúly` | Hanyatt, bal talp padlón, jobb láb elemelve, medence oldalbillenés nélkül | `docs/design/468/video/pilot/single-leg-glute-bridge/` |
| 10 | `superman-hold` | `hold-floor` | `testsúly` | **Statikus tartás (`4.0 s`)**, nincs mesterséges ismétlés, semleges nyak | `docs/design/468/video/pilot/superman-hold/` |
| 11 | `hollow-hold` | `hold-floor` | `testsúly` | **Statikus tartás (`4.0 s`)**, nincs mesterséges ismétlés, derék talajon | `docs/design/468/video/pilot/hollow-hold/` |
| 12 | `farmer-carry` | `cycle-gait` | `2 kézisúlyzó` | **Valódi járásciklus (`2` ciklus, `2.0 m` `-Y` haladás)**, kamerakövetés, támaszláb fix | `docs/design/468/video/pilot/farmer-carry/` |

---

## 3. Függőségek és hiányzó binárisok (futtatás előtt)

1. **Blender 4.3.2 (`blender`):** Nincs telepítve ebben a környezetben (`which blender` üres). A hivatalos Blender 4.3.2 bináris szükséges (`assets-lock.json`).
2. **FFmpeg 6.1+ (`ffmpeg`, `ffprobe`):** Elérhető (`/usr/bin/ffmpeg`).
3. **Közös bináris blend-ek (`HANDOFF.md` szerint hiányoznak a repó-snapshotból):**
   - `docs/design/468/video/pilot/shared/character.blend` (újraépíthető MakeHuman `a8bc2d54` + `scripts/tp_character.py` segítségével)
   - `docs/design/468/video/pilot/shared/studio.blend` vagy `docs/design/468/video/t-bar-row/t-bar-row.blend` *(Megjegyzés: ha helyette `NONE` adható át a `build_scene.py`-nak, beépített 3 area-fényes fallback stúdiót hoz létre, de végleges produkcióhoz a `shared/studio.blend` használandó.)*
4. **MakeHuman `default.mhskel` gerincnevek:** A gerincet használó jelenetek (`reverse-crunch`, `russian-twist`, `single-leg-glute-bridge`, `superman-hold`, `hollow-hold`) dinamikus `neck01 -> root` szülőlánc-feloldást (`spine_chain()`) használnak, így nem függenek a MakeHuman gerincszámozási konvenciótól (`spine01..05` vs `spine05..01`).

---

## 4. Futtatási parancsok (Blender 4.3.2 környezetben)

### Egyetlen gyakorlat végigfuttatása + technikai Q7 kapu

```bash
BLENDER=blender
STUDIO=docs/design/468/video/pilot/shared/studio.blend
CHAR=docs/design/468/video/pilot/shared/character.blend

ID=concentration-curl
D=docs/design/468/video/pilot/$ID
mkdir -p "$D/blender/frames"

"$BLENDER" -b "$CHAR" --python "$D/build_scene.py" -- "$STUDIO" "$D/blender/scene.blend" "$D/spec.json"
"$BLENDER" -b "$D/blender/scene.blend" --python "$D/qa_geometry.py" -- "$D/blender/qa-geometry.json"
"$BLENDER" -b "$D/blender/scene.blend" --python "$D/qa_biomech.py" -- "$D/blender/qa-biomech.json"

"$BLENDER" -b "$D/blender/scene.blend" -o "$(pwd)/$D/blender/frames/frame_####" -F PNG -a > "$D/blender/render.log" 2>&1

POSTER_S=$(python3 -c "import json; print(json.load(open('$D/spec.json'))['output_spec']['poster_s'])")
ffmpeg -v error -y -framerate 24 -start_number 1 -i "$D/blender/frames/frame_%04d.png" \
  -an -c:v libx264 -preset slow -crf 23 -pix_fmt yuv420p -movflags +faststart "$D/blender/clip.mp4"
bash docs/design/468/video/pilot/scripts/qa_technical.sh "$D/blender" "$POSTER_S"
```

### Teljes 12 ID-s kötegelt futtatás

```bash
for ID in concentration-curl db-shrug db-front-raise db-triceps-kickback \
          cross-body-hammer-curl single-arm-db-ohp reverse-crunch russian-twist \
          single-leg-glute-bridge superman-hold hollow-hold farmer-carry; do
  D="docs/design/468/video/pilot/$ID"
  mkdir -p "$D/blender/frames"
  "$BLENDER" -b "$CHAR" --python "$D/build_scene.py" -- "$STUDIO" "$D/blender/scene.blend" "$D/spec.json"
  "$BLENDER" -b "$D/blender/scene.blend" --python "$D/qa_geometry.py" -- "$D/blender/qa-geometry.json"
  "$BLENDER" -b "$D/blender/scene.blend" --python "$D/qa_biomech.py" -- "$D/blender/qa-biomech.json"
done
```

*(A teljes renderelés előtt a `qa-geometry.json` és `qa-biomech.json` alapján érdemes előszűrni, majd a `render_export.sh` mintájára 48 mintás Cycles CPU/GPU renderrel előállítani a `clip.mp4` és `poster.webp` fájlokat.)*

---

## 5. Elvégzett statikus ellenőrzések és ismert hibák / kockázatok

### Lefutatott ellenőrzések (`PASS`)
- `ast.parse` + `py_compile` mind a 36 Python-fájlra (`12 × {build_scene.py, qa_geometry.py, qa_biomech.py}`): **PASS**
- `spec.json` séma-, `784×576 / 24 fps / néma H.264`, TSV és `native-catalog-main-7473.json` konzisztencia-ellenőrzés mind a 12 ID-ra: **PASS**
- Statikus tartások (`superman-hold`, `hollow-hold`) ellenőrzése: `static_hold=true`, ismétlési `phases` eltávolítva: **PASS**

### Ismert korlátok / futásidejű kockázatok (Blenderben ellenőrizendő)
1. **Renderelés és futásidejű QA `BLOCKED`:** Blender hiányában a tényleges IK-megoldás, BVH-átfedés (`qa_geometry.py`), kamerakivágás és csontroll-értékek még **nem futottak**.
2. **Gerinc- és kézorientáció finomhangolás:** A `concentration-curl` (belső comb–felkar támasz), `russian-twist` (gerincrotáció-irány előjele a `default.mhskel` helyi tengelyeitől függően) és `hollow-hold` / `superman-hold` (ágyéki ív mértéke) első Blender-futtatás után igényelhet 1–2 iterációs paraméter-finomítást a `spec.json`-ban.
3. **Kézi `qa_technical.sh` kompatibilitás:** A meglévő `scripts/qa_technical.sh` a `sha256sum` sorában elvárja a `driver.mp4` meglétét is (lásd `render_export.sh`), így ha csak a Blender-ág fut, a `driver.mp4`-et is érdemes előállítani (`render_export.sh`-hoz hasonlóan alacsony mintaszámmal) a `qa_technical.sh` előtt.
4. **Git-ág állapot:** A munkaterület `.git` nélkül érkezett; a `gemini/batch-01` ág létrehozása és pusholása a célrepóban esedékes.
