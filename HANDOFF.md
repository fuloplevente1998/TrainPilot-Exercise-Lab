# HANDOFF – TrainPilot Exercise Lab (#468, 140 edzésklip)

Állapot: 2026-12-03. Munkaág: **`fix/coach-review`** (HEAD lásd `git log -1`); a `main` (d147a6a) ennél régebbi, merge csak a felhasználó engedélyével.

## Mi kész a fix/coach-review ágon
- Gemini-sablonok (`gemini-src/docs/design/468/video/pilot/scripts/`), szigorú QA (`tools/strict_qa.py`): **140/140 PASS** (run 47104724274).
- Texturált közös karakter `docs/design/468/video/pilot/shared/character-textured.blend` (CC0, forrás: `shared/textures/SOURCES.md`); workflowk alapja `character=textured`.
- Semleges szürke stúdióháttér: `scripts/tp_backdrop.py`.
- Automatikus kamera (`tp_camera.py`), gumiszalag (`tp_band.py`), kerékpár (`tp_bike.py`), támasz-deklaráció (`tp_support.py`).
- Edzői átnézés javító csomagjai: **1. guggolás/kitörés** (`tp_squat.py`, `tp_lunge.py`, `tp_limbs.py` – térdpálya, egyenes sípcsont/alkar), **2. fekvőtámasz/plank** (`tp_floor_support.py`, `tp_floor_hold.py`), **3. gépek/padok** (`tp_machines.py`, `tp_benches.py`). Bekötés: `tp_templates_fix.py` OVERRIDES.

## Hátra van
- **4. csomag – fogás és súlyirány:** kettlebell (kb-press fordított súly, kb-clean, kb-goblet-squat, kb-swing, kb-deadlift: golyó az alkaron/rack), rudas nyomások (terhelés a tenyértő fölött), csigák (kábel–kéz folyamatos kapcsolat: cable-*, face-pull, lat-pulldown), barbell-front-squat front rack (vízszintes felkar).
- **5. csomag – variánsok, mozgás, egyéb:** pendlay-row (talajról indul), stiff-leg-deadlift vs rdl (térdszög/csípőút), dip, hanging-leg-raise (nyújtott láb), inline-skating (korcsolya, siklás), walking/hiking/jogging/running (profil, támaszváltás, repülőfázis), ugrások érkezése, a 3. csomag maradékai (preacher párnaél, hack-squat mélység, hip-abduction kar).
- **Közös rig-hibák (külön, ellenőrzött lépés):** `tp_rig.wrist_euler_for_dirs` palm-paramétere a kézhát irányát adja; `curl_fingers` a jobb kézen nyújt (megkerülés: `tp_floor_support.curl_symmetric`).
- Végül: merge `main`-be (engedéllyel) → teljes render `render-final.yml` (16 minta, CRF 28, ids=all) → app oldali beépítés (MP4 H.264, ~7–8 MB összesen).

## Források
- Edzői átnézés: `review/EDZOI-ATNEZES.md` a `review/contact-sheets` ágon (28 OK / 83 javítandó / 29 súlyos; top 15, közös hibaminták). Kontaktlapok: `review/stills/{base,textured,pkg1-squat-lunge,pkg2-pushup-plank,pkg3-machines}/`.

## Workflowk (csak workflow_dispatch, `gh api` REST)
- `strict-compare.yml`: inputs `ids` (vesszős vagy `all`), `variant=gemini`, `character=textured` → artifact `strict-summary` (summary.json).
- `contact-sheets.yml`: ugyanazok → `sheets-gemini-N` (6 kocka/klip PNG).
- `render-final.yml`: + `samples` (16), `crf` (28) → `render-16-N` (clip.mp4, poster.webp, qa.json, SHA256SUMS).
- Egy ágon egyszerre ne fusson két azonos workflow (cancel-in-progress). ID-k a katalógusból (`docs/design/468/video/exercise-video-plan.tsv`).

## Szabályok (nem alku tárgya)
- `tools/strict_qa.py`, `qa_universal.py`, kapuk, küszöbök változatlanok; eszközt elrejteni/kicsinyíteni/kizárni, EQ_ nevet átnevezni, kockát kihagyni tilos. Új tárgy neve ne a kapu kijátszására szolgáljon (Seat/Pad/Tube szabály: `strict_qa.py`).
- Már PASS klip nem romolhat; minden kör után teljes strict-compare.
- A mozgás edzőileg hiteles; nincs gyártott mérési adat; csak CC0/saját asset; titok nincs.
- Új kód külön modulba (`tp_rig.py` >1000 sor). Push csak saját ágra; PR/merge csak engedéllyel.
- Vizuális ellenőrzés kontaktlappal kötelező (előtte/utána + szúrópróba érintetlen klipeken).

## Tokentakarékos munkarend (kötelező)
- Kódkeresés: `docs/CODEMAP.md` + `rg -n` + célzott sortartomány; nagy fájlt (tp_templates.py, tp_rig.py) ne olvass végig.
- CI-eredmény: csak `tools/ci_report.sh <run_id> <alap_run_id>` (vár, összegez, regressziót listáz) – ne kézi artifact-parse.
- Képek: csak az érintett klipek UTÁNA-lapja + max 4 szúrópróba; az előtte-képek a review/stills alatt vannak. 6 klip/montázs, ne egyesével.
- Csomag ≤10 klip; körönként célzott ids-futás; teljes 140-es strict csak a csomag végén.
- Mechanikus hurok (szerkesztés→CI→összegzés) olcsó modellel; drága modell csak két sikertelen kör után, csak az adott alproblémára.

## Nyitott döntés
- `EQ_SeatHandleTube`, `EQ_CalfLeverBracket` (3. csomag új tárgyai) névválasztása a támasz-kapu miatt – felhasználói jóváhagyásra vár.
