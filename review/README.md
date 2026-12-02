# Kontaktlapok felülvizsgálatra (Gemini-sablonok, TrainPilot Exercise Lab)

Állapot: `main` (d147a6a). Szigorú QA (`tools/strict_qa.py`): 140/140 PASS – a QA geometriát mér (kontaktus, átfedés, padló, lebegés, teljes alak a képben), NEM mozgáshitelességet.

## Mappák
- `review/stills/base/<id>.jpg` – 6 kocka/klip, alap (textúra nélküli) karakter, 480×360 kockák, 3×2 rács. Sorrend: balról jobbra, fentről lefelé = a ciklus 0%, 20%, 40%, 60%, 80%, 95%.
- `review/stills/textured/<id>.jpg` – ugyanez a texturált karakterrel (csak néhány klip, a `feat/character-textures` ágról).
- `review/stills/montages/mNN.jpg` – 6 klip/lap, a klipnév a képen; sorrend: `ORDER.txt`.

## Mit kérünk megnézni
Edzőileg/anatómiailag hiteles-e a mozdulat (testtartás, mozgástartomány, a kéz és a láb helye, az eszköz használata), különösen: a gép/pad és a test viszonya, a fogás, a lábállás, a gerinc és a térd vonala, a ciklus két végpontja. Jelezd klipenként: OK / javítandó + mi a hiba.

## Klipek (QA ítélet, a saját megfigyelés a gyenge pontokról)
| id | QA | megjegyzés | textúrás lap |
|---|---|---|---|
| archer-pushup | PASS |  |  |
| arnold-press | PASS |  |  |
| assisted-pullup-machine | PASS | 13–16% takarás a vázoszloptól |  |
| back-extension-45 | PASS |  |  |
| band-biceps-curl | PASS |  |  |
| band-chest-press | PASS |  |  |
| band-face-pull | PASS |  |  |
| band-lat-pulldown | PASS | kis alak |  |
| band-overhead-press | PASS |  |  |
| band-pallof-press | PASS |  |  |
| band-row | PASS |  | igen |
| band-triceps-pushdown | PASS |  |  |
| barbell-back-squat | PASS |  | igen |
| barbell-curl | PASS |  |  |
| barbell-floor-press | PASS |  |  |
| barbell-front-squat | PASS | mély állás ellenőrizendő |  |
| barbell-good-morning | PASS |  |  |
| barbell-hip-thrust | PASS | enyhén ívelt sípcsont (rig, javítás folyamatban) | igen |
| barbell-overhead-press | PASS |  |  |
| barbell-row | PASS |  |  |
| bear-crawl | PASS |  |  |
| bench-dip | PASS |  |  |
| bench-press | PASS |  |  |
| bird-dog | PASS |  |  |
| bodyweight-squat | PASS |  |  |
| box-jump | PASS | az ugrás nem egyértelmű |  |
| bulgarian-split-squat | PASS |  |  |
| cable-crunch | PASS | magas torony, kis alak (0,54 kitöltés) |  |
| cable-curl | PASS |  |  |
| cable-fly | PASS |  |  |
| cable-lateral-raise | PASS |  |  |
| cable-pallof-press | PASS |  |  |
| cable-triceps | PASS | gép takar, kis alak |  |
| calf-raise | PASS | kis alak |  |
| chest-supported-db-row | PASS |  |  |
| chinup | PASS |  |  |
| close-grip-bench | PASS |  |  |
| close-pushup | PASS |  |  |
| concentration-curl | PASS |  |  |
| conventional-deadlift | PASS |  | igen |
| cross-body-hammer-curl | PASS |  |  |
| crunch | PASS |  |  |
| cycling | PASS | enyhén ívelt sípcsont, magas térd a ciklus közepén |  |
| db-bench-press | PASS |  | igen |
| db-chest-fly | PASS |  |  |
| db-curl | PASS |  | igen |
| db-floor-press | PASS |  |  |
| db-front-raise | PASS |  |  |
| db-front-squat | PASS |  |  |
| db-ohp | PASS |  |  |
| db-pullover | PASS |  |  |
| db-rdl | PASS |  |  |
| db-reverse-fly | PASS |  |  |
| db-shrug | PASS |  |  |
| db-squat | PASS |  |  |
| db-step-up | PASS |  |  |
| db-triceps-kickback | PASS |  |  |
| dead-bug | PASS |  |  |
| decline-pushup | PASS |  |  |
| diamond-pushup | PASS |  |  |
| dip | PASS |  |  |
| face-pull | PASS | a gép oldalnézetben, kis alak |  |
| farmer-carry | PASS |  |  |
| glute-bridge | PASS |  |  |
| goblet-squat | PASS | mély állás kissé oldalra dől, kis alak |  |
| hack-squat | PASS | szinte szemből, a mélység kevésbé olvasható |  |
| hammer-curl | PASS |  |  |
| hanging-knee-raise | PASS |  |  |
| hanging-leg-raise | PASS | lábtartás ellenőrizendő |  |
| hiking | PASS | kar-póz furcsa |  |
| hip-abduction-machine | PASS |  |  |
| hip-adduction-machine | PASS |  |  |
| hollow-hold | PASS |  |  |
| incline-bench-press | PASS |  |  |
| incline-db-press | PASS |  |  |
| incline-pushup | PASS |  |  |
| inline-skating | PASS |  |  |
| inverted-row | PASS |  |  |
| jogging | PASS | nincs repülő fázis |  |
| jumping-jacks | PASS |  |  |
| kb-clean | PASS |  |  |
| kb-deadlift | PASS |  |  |
| kb-goblet-squat | PASS |  |  |
| kb-halo | PASS |  |  |
| kb-press | PASS |  |  |
| kb-reverse-lunge | PASS |  |  |
| kb-row | PASS |  |  |
| kb-swing | PASS |  | igen |
| lat-pulldown | PASS |  | igen |
| lateral-lunge | PASS |  |  |
| lateral-raise | PASS |  |  |
| leg-curl | PASS |  |  |
| leg-extension | PASS |  |  |
| leg-press | PASS | enyhén ívelt sípcsont | igen |
| leg-press-calf | PASS |  |  |
| lunge-jump | PASS | repülés nem látszik |  |
| lying-barbell-triceps-extension | PASS |  |  |
| machine-chest-press | PASS |  |  |
| machine-shoulder-press | PASS |  |  |
| modified-pushup | PASS |  |  |
| mountain-climber | PASS |  |  |
| negative-pullup | PASS |  |  |
| oh-triceps | PASS |  |  |
| one-arm-row | PASS |  |  |
| pec-deck | PASS |  |  |
| pendlay-row | PASS |  |  |
| pike-pushup | PASS |  |  |
| plank | PASS | alkartámasz helyett magas plank, hajlított karral |  |
| plyo-pushup | PASS |  |  |
| preacher-curl | PASS |  |  |
| prisoner-squat | PASS |  |  |
| pseudo-planche-pushup | PASS |  |  |
| pullup | PASS | 13–16% takarás a vázoszloptól | igen |
| pushup | PASS |  | igen |
| rdl | PASS |  |  |
| reverse-crunch | PASS |  |  |
| reverse-lunge | PASS |  |  |
| running | PASS | nincs repülő fázis | igen |
| russian-twist | PASS |  |  |
| scapular-pullup | PASS |  |  |
| seated-cable-row | PASS |  |  |
| seated-calf-raise | PASS |  |  |
| seated-leg-curl | PASS |  |  |
| side-plank | PASS |  | igen |
| single-arm-db-ohp | PASS |  |  |
| single-arm-db-press | PASS |  |  |
| single-arm-incline-press | PASS |  |  |
| single-leg-db-rdl | PASS |  |  |
| single-leg-glute-bridge | PASS |  |  |
| single-leg-press | PASS |  |  |
| single-leg-seated-curl | PASS |  |  |
| single-leg-squat | PASS |  |  |
| squat-jump | PASS | repülés nem látszik |  |
| standing-calf-raise | PASS | kis alak |  |
| stiff-leg-deadlift | PASS |  |  |
| sumo-deadlift | PASS |  |  |
| superman-hold | PASS | az arc részben takart |  |
| t-bar-row | PASS |  |  |
| walking | PASS | kar-póz furcsa |  |
| walking-lunge | PASS |  | igen |

## Ismert kompromisszumok
- A kamera klipenként automatikus (teljes test a képben); magas gépeknél az alak kisebb.
- Gumiszalag: két feszülő ág a horgony és a kezek között (EQ_Band.), a QA ezeket nem méri.
- Az 6 kocka csak 480×360; a köztes kockákat a QA méri, szemmel nem látszanak.
