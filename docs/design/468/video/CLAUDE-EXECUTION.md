# 1. Első végrehajtandó feladat — P0-01: T-rudas evezés (`t-bar-row`)

**Most kizárólag a 8 ID-s pilotot hajtsd végre, a T-rúddal kezdve.** A cél két azonos követelményű jelölt (Blender és Wan2.2-Animate) összehasonlítása gyakorlatonként, nem a 140 videó legyártása. Ez a dokumentum a #468 kutatási/tervezési átadója, nem elkészült render vagy gyártási jóváhagyás.

1. A #471 draft PR `design/468-exercise-stills` ágának ellenőrzött kiinduló HEAD-je `307d3fcb4b2eefb5dd02b962ff00976bfd91b0bc`. Ellenőrizd a friss távoli HEAD-et, a munkafát, a PR és Actions állapotát; ne írd felül más munkáját. Az AGENTS szerinti izolált worktree-ben dolgozz, a draft PR tulajdonosával egyeztetett rövid ágon. Olvasd el a lent megnevezett szabályokat. A két átadott fájlt helyezd a `docs/design/468/video/` könyvtárba; a régi fájlokat ne cseréld le.
2. Futtasd a §3 leltárkapuját. Indítsd kézzel a `/trainpilot-video-plan` skillt, a §2-ben megadott fájlhivatkozásokkal. Ha a skill csak tervezést ír elő, itt a felhasználó aktuális kérése szerinti pilot a határ; sem a teljes gyártás, sem a natív integráció nem engedélyezett.
3. Célzottan futtasd `python3 docs/design/468/video/inventory.py t-bar-row`. A TSV P0-01 sorának meglévő app-referenciáját normál lejátszóban próbáld megtekinteni. A hátul rögzített, mellkastámasz nélküli landmine-változatot keresd; rögzítsd a fogantyút, az első teljes, kontrollált ismétlés kezdő/felső/záró idejét és a forrásállapotot. Ha nem látható vagy eltér, jelöld, ne találj ki időbélyeget. Külső videó nem AI-bemenet jogigazolás nélkül.
4. Nyisd meg csak a T-rúdhoz tartozó `docs/design/468/stills/t-bar-row.webp` képet, a `docs/design/468/video/t-bar-row/t-bar-row.mp4` fájlt és a `t-bar-row.blend` jelenetet. Ellenőrizd az eredeti videó paramétereit `ffprobe`-bal és a blend fájl tényleges animációját Blenderben. Az ATADO.md szerint a korábbi pilot 90 frame / 24 fps / 784×576, 37 beégetett pózzal, fordított visszaengedéssel. Ez **dokumentált, nem ebben az előkészítésben újramért** állapot. Az eredetit őrizd meg. Készíts alkatrész-leltárt: mi újrahasználható (rögzítés, rúd, fogantyú, tárcsa, kamera, fény), mi cserélendő (stilizált karakter, beégetett mozgás).
5. Készíts egységes, jogtiszta, riggelt karaktert és közös stúdiót (§5). Építs új T-rúd riget: hátsó forgáspont, merev rúd és tárcsa, fogantyún két kéz IK-célpont, talp és medence kontroll. Az elengedett alsó helyzettől a húzásig és vissza legyen teljes, szakmailag kontrollált ismétlés. A meglévő 37 pózt csak mozgásvázlatnak tekintsd; ellenőrizd az összes köztes frame-et is. Készíts B (Blender) jelöltet, azonos kamerájú saját mozgásdrivert, majd az A (AI) jelöltet a §6 workflow-val. A két jelöltön azonos §7 QA fusson. Ha a modell vagy futtatókörnyezet hiányzik, írd `BLOCKED`-nek az A utat, a Blender-pilot ettől folytatható; ne szimulálj sikeres AI-eredményt.
6. Csak a T-rúd dokumentált eredménye és javítási körének lezárása után menj a §4 következő ID-jára. Ha a rig/forgáspont hibás, javítsd először a közös sablont; ne sokszorozd a hibát. Az AI-ág végleges elvetése piloton belül csak dokumentált blokker vagy mérés alapján történjen. A 140-es gyártást ne indítsd el a felhasználó jóváhagyása előtt.

## 2. Bemenetek, határok és forrásaudit

Repo: [fuloplevente1998/Native-AI-Studio](https://github.com/fuloplevente1998/Native-AI-Studio), [#468](https://github.com/fuloplevente1998/Native-AI-Studio/issues/468), [#471](https://github.com/fuloplevente1998/Native-AI-Studio/pull/471). Kutatás dátuma: 2026-11-30. A PR ekkor nyitott draft; base/main SHA: `2d8d9153b424a4cdec0d8faccdb7b912df5cc886`.

| Repo-fájl (a gyökértől) | Szerep / előkészítés státusza |
|---|---|
| `AGENTS.md` | Elolvasva: magyar, rövid kommunikáció, izolált worktree, draft PR, nincs automatikus merge/kiadás/verzióemelés; CI a meglévő Actionsben; nem írunk kéretlen GitHub-kommentet. |
| `HANDOFF.md` (#468 szakasz), `docs/CODEMAP.md` releváns katalógus/gyakorlatvideó sorai | Elolvasva. Natív ID és meglévő architektúra marad. |
| `docs/design/468/video/ATADO.md` | Elolvasva, korábbi pilot és elfogadási szabályok. |
| `.claude/skills/trainpilot-video-plan/SKILL.md` | Elolvasva; kézzel indítható, `disable-model-invocation: true`. |
| `docs/design/468/video/CLAUDE-INDITAS.md` | Elolvasva, korábbi tervezési indító. |
| `docs/design/468/manifest.json` | Beolvasva és ellenőrizve. `catalogRevision` = `2d8d9153b424a4cdec0d8faccdb7b912df5cc886`, blob `f8d25f2f4c8b2b5792ee780bc2ce38f665f5dcb7`. Állóképek: manifest `exercises[id].file` (a `docs/design/468/` könyvtárhoz relatív). |
| `app/src/main/resources/native-catalog-main-7473.json` | Beolvasva; blob `e410c99a3041e5b3d97d01184069e80efd40f65c`. `exercises[].raw.id`, `.raw.hu`, `.raw.equipment`, `.raw.movementPattern`, `.notes.hu`, `.demo.source`, `.measurementType`. |
| `docs/design/468/video/inventory.py` | Forrás elolvasva (`d8bab4ced789e990bd473c94815d22c2697bc081`). Ebben a környezetben nincs repo-checkout, ezért nem futott a repó eredeti segédje: azonos ID/manifest ellenőrzést a GitHubról lekért JSON-okon végeztük el. Claude helyben futtassa. |
| `docs/design/468/video/t-bar-row/t-bar-row.blend` | A PR-ban létezik (blob `20d788a0cd5217094b0028ba0ff5f07db10ec53c`), de a lekérés üres bináris tartalmat adott. Nem volt megnyitható, a jelenet tartalmát nem vizsgáltuk. |
| `docs/design/468/video/t-bar-row/t-bar-row.mp4`, `docs/design/468/video/t-bar-row/t-bar-row.webp` | Létezés és base64-tartalom lekérhető (blob `7e48c57ba480a7fd3db66aab04ac5dff2be0fbbf`, illetve `122c4c786243cbf512653828cc86b820d3797220`); nem történt dekódolás, tényleges vizuális megtekintés vagy műszaki mérés. |
| `LICENSE`, `LICENSE.md` | Mindkét gyökérútvonal 404-et adott; a repó és a helyi skill külön újraterjesztési licence nincs igazolva. Repo-n belüli feladat végrehajtására a user adott utasítást, külső terjesztést ne feltételezz. |
| `docs/design/468/video/exercise-video-plan.tsv` | Az e dokumentummal átadott, 140 adatsoros, 11 oszlopos UTF-8 TSV (ide másolandó). |

A vizuális still-készletet nem nyitottuk meg tömegesen; állóképek szakmai jóváhagyása a PR szerint függőben van. A forrásútvonalak és jegy szövege a fenti SHA és linkek alapján ellenőrizhetők. A régi T-rúd-rendert és karakterfájlokat csak az ATADO állításai alapján terveztük újrahasználni; a tényleges kompatibilitást Claude vizsgálja.

**Leltár eredménye:** 140 katalógusrekord, 140 egyedi ID, 140 manifest ID; a halmazok teljesen egyeznek, a magyar név és eszköz is egyezik. 140 `demo.source` nem üres, de csak 129 közvetlen YouTube watch-link (128 egyedi), 5 Muscle & Strength referenciaoldal és 6 YouTube keresőoldal (konkrét klipet választani kell). Összesen 139 egyedi URL. A `hammer-curl` és `cross-body-hammer-curl` azonos linkje (`zC3nLlEvin4`) gyanús, nem szabad mindkét változatra automatikusan elfogadni. A `t-bar-row` YouTube oldal cím-metaadata „How To: T-Bar Row” volt, ez nem bizonyítja a landmine-változatot vagy a lejátszhatóságot.

**0/140 ténylegesen megtekintett külső klip; 0 igazolt változat, 0 időbélyeg, 0 igazolt AI-bemeneti jog.** A linkek a katalógusból származnak; a lejátszhatóságot nem ellenőriztük tömegesen. A TSV változatmezője katalógusjegyzetekből készített gyártási specifikáció, nem videóból igazolt mozgás. Ahol a katalógus többféle kivitelezést enged vagy nem részletez, a javasolt opciót és nyitott kérdést külön jelöli. A családmező a natív `movementPattern` marad (pl. csípőtávolítás/-közelítés `squat`, farmer séta `core-bracing`); az animációs sablon a tényleges mozdulatot külön kezeli, a katalógust ne módosítsd.

### Referenciavizsgálat (ID-nként)

- Elsőként a TSV-beli `demo.source`, a katalógus `demo.credit`/`videoId`, a pontos jegyzet és a manifest kép. Oldalmegtekintés/cím nem egyenlő videómegtekintéssel. A keresőoldalnál az eredeti URL-t őrizd, a kiválasztott klipet külön rögzítsd; a nem egyező vagy elérhetetlen hivatkozás után keress engedélyezett alternatív szakmai referenciát, ne írd felül az eredeti URL-t. A két közös URL-es curlt külön nézd meg, külön verdict szükséges.
- `reference-audit.tsv`: `exercise_id,original_url,resolved_url,url_present,playable,viewed,variant_match,rep_start_s,rep_peak_s,rep_end_s,credit,reviewed_utc,reviewer,ai_input_rights,rights_evidence,notes`. `viewed=YES` csak tényleges lejátszás, `variant_match=YES` csak teljes, látható ismétlés. Statikusnál kezdő/záró tartás, ciklusnál két azonos fázis. Ismeretlen idő = `NA`. Blokkolt/eltérő/keresőoldal esetén `NO` vagy `UNKNOWN` + ok. A pilot 8 sorával kezdd; a teljes 140 sor felülvizsgálata csak gyártási engedély után.
- A külső klip legfeljebb jogszerű lejátszással vizuális referencia. **Nem tölthető le, nem adható a pose/face/mocap/AI csővezetéknek, nem használható karakterreferenciaként igazolt engedély nélkül.** A [YouTube felhasználási feltételei](https://www.youtube.com/t/terms) és a jogtulajdonos feltételei külön ellenőrzendők. Az app linkje/forrásmegjelölése nem licence az AI-feldolgozásra. AI-input: saját, hozzájárulással és felhasználási joggal rögzített edzőfelvétel vagy saját jogtiszta Blender-render; csak ezekhez `rights_evidence` és forrás-hash után indulhat generálás. Ugyanez vonatkozik a karakterre, textúrára, eszközre, fotóra, modellre és LoRA-ra.

## 3. Leltárkapu és futtatási előellenőrzés

A két átadott fájl repo-ba helyezése után a gyökérből:

```bash
git status --short
git branch --show-current
git rev-parse HEAD
gh pr view 471 --json headRefName,headRefOid,isDraft,state,statusCheckRollup
python3 docs/design/468/video/inventory.py > /tmp/trainpilot-468-inventory.tsv
python3 - <<'PY'
import csv, json, pathlib
p=pathlib.Path('docs/design/468')
m=json.loads((p/'manifest.json').read_text(encoding='utf-8'))
c=json.loads(pathlib.Path(m['catalog']).read_text(encoding='utf-8'))
entries=c['exercises']; ids=[e['raw']['id'] for e in entries]
with (p/'video/exercise-video-plan.tsv').open(encoding='utf-8',newline='') as f:
    rows=list(csv.DictReader(f,delimiter='\t'))
rids=[r['exercise_id'] for r in rows]
assert len(ids)==len(set(ids))==len(m['exercises'])==len(rids)==len(set(rids))==140
assert set(ids)==set(rids)==set(m['exercises'])
byid={r['exercise_id']:r for r in rows}
for e in entries:
    raw=e['raw']; i=raw['id']; r=byid[i]; s=m['exercises'][i]
    assert (r['magyar név'],r['eszköz'])==(raw['hu'],raw['equipment'])==(s['hu'],s['equipment']),i
    assert r['mozgáscsalád']==raw['movementPattern'],i
    assert r['meglévő videó URL-je']==e['demo']['source'],i
    assert len(r)==11 and all(r.values()),i
    assert (p/s['file']).is_file(),i
pilot=sorted((r['prioritás'],r['exercise_id']) for r in rows if r['prioritás'].startswith('P0-'))
assert [i for _,i in pilot]==['t-bar-row','seated-leg-curl','bench-press','arnold-press','plank','cycling','face-pull','one-arm-row']
print('PASS: 140/140 unique IDs, all 5 source columns, 8 ordered pilot IDs')
PY
blender --version
ffmpeg -version
ffprobe -version
# Ha NVIDIA van:
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv
# Helyi tárhely és RAM is kerüljön a preflight jegyzőkönyvbe.
```

A TSV-ben a forrásból származó első 5 oszlop mind a 140 sorát két környezetben számolt azonos 32 bites FNV-1a ellenőrzőértékkel ellenőriztük (`09379936`, 14 tízes blokk hash-e is egyezik; nem kriptográfiai igazolás). A fájl SHA-256: `56a89db2a4cfe9ef21aaade9001049aa6b8f8cb61006095f8f58bcb6891109e4`. Eltérő HEAD esetén ne frissítsd automatikusan az ID-ket, jelezd a konkrét eltérést. Ha nincs `gh`, a PR-t GitHubon ellenőrizd. Ha nincs Blender/FFmpeg/GPU, jegyezd fel, mit tudsz futtatni; telepítés csak ellenőrzött, rögzített verzióval, rendszer- vagy felhőköltség vállalása csak engedéllyel. Ne tölts le több tíz GB modellt a tárhely- és költségkapu előtt.

## 4. Nyolc gyakorlatos pilot, kötelező sorrendben

A következő sorok már a valódi katalógus-ID-k, a részletes referencia-URL, név, kamera és kontaktus a TSV-ben van. Képenként a manifest alapján, egyesével dolgozz. Minden sorra közös kimenet: `pilot/<id>/blender/{scene.blend,driver.mp4,clip.mp4,poster.webp}` és `pilot/<id>/ai/{workflow.json,clip.mp4,poster.webp}` vagy dokumentált `BLOCKED`; mindkét ághoz QA és mérés. A `pilot/` a `docs/design/468/video/` alá értendő. A §7 teljes kapuja minden sorra kötelező, az alábbiak extra ID-specifikus feltételek.

| P0 / ID | B: Claude konkrét gyártási feladata és bemenete | A: ugyanaz a mozdulat, saját B-driver (vagy azonos beállítású, engedélyezett saját felvétel) | ID-specifikus elfogadás |
|---|---|---|---|
| 01 `t-bar-row` | A régi pilot geometriájának célzott auditja; új csontváz, fix hátsó csap és merev rúd, fogantyú IK. | Ugyanazon landmine-driverből mix/replacement, takarásban a rúd és a tárcsa megőrzése. | Hátsó forgáspont nem mozdul, tárcsa egyetlen köríven; mindkét kéz folyamatos fogás, alsó mellkas felé húzás, nincs test–rúd metszés. |
| 02 `seated-leg-curl` | Gépi térdtengely, lábszárgörgő, combleszorító és háttámla; ülő kétlábas változat. | Saját ülő, kétlábas driver, gép maszkolása/megőrzése; nem fekvő és nem lábnyújtás. | Mindkét térd hajlik, görgő bokák felett, csípő és hát támlán; gépkar fix tengely körül. |
| 03 `bench-press` | Vízszintes pad, biztosítóállvány, merev kétkezes rúd és két kéz-IK; teljes nyomás. | Saját fekvenyomás-driver, pad/állvány megőrzés, takart kéz visszaellenőrzése. | Talpak és lapocka támasza, nem ferdepad vagy floor press; stabil fogástáv, rúd kontrolláltan mellkas felé és vissza, nincs átütés vagy billegés. |
| 04 `arnold-press` | Két külön súlyzó; áll előtti tenyér befelé, kifelé forduló nyomás; kamera fej fölé is lát. Katalógus nem rögzíti az ülő/álló helyzetet: álló javaslat, still/ref alapján fagyaszd. | Saját Arnold-driverből generálás, arc részleges takarása és kézforgás tesztje. | Mindkét kéz rotációja látható, súlyzók nem olvadnak össze, teljes nyomás, nincs túlzott derékhomorítás. |
| 05 `plank` | Alkartámasz, stabil talaj és finom légzés; ne legyen dinamikus ismétlés. | Saját statikus driver; tilos generatív hullámzás vagy extra mozdulat. | 4 s folyamatos alkartámasz, lábujj és könyök nem csúszik, test egyenes, arc/test stabil. |
| 06 `cycling` | A demo keresőlink, nincs konkrét klip. Jogtiszta saját biciklimodell és ülő pedálozás-driver; a konkrét változatot edzővel rögzítsd. Hajtókar, pedál, nyereg és kormány IK. | Saját kerékpáros driver; kerékpár szerkezete lehetőleg megőrzött háttér/előtérréteg, mozgó hajtókar látszik. | Két teljes, azonos fázisba visszatérő ciklus; talp–pedál végig, nyereg/kormány stabil; kerék és hajtókar nem torzul, váz nem úszik. |
| 07 `face-pull` | Felső csiga/kötél, a két kötélvég külön célpont, folyamatos kábelpálya. | Saját köteles archoz húzás-driver; kéz, kötél és arc egyidejű takarás tesztje. | Két kéz arc mellé ér, kötél nem metszi fejet, csiga rögzített, kábel feszes, törzs nem lendül. |
| 08 `one-arm-row` | Egy kézisúlyzó + stabil támasz. A támasz konkrét elrendezése a ref/still alapján rögzítendő; javaslat szabad kéz stabil padon. Egyoldalas rig és tükrözött ellenoldal ellenőrzése. | Saját egykezes driver, támasz és kéz látható; azonos oldal és kamera mindkét módszerben. | Mozgó kéz fogása és támaszkéz helyzete stabil, súly a csípő/bordák felé, törzs nem csavarodik. |

Az egyoldalas feladatokat az app instrukciójával egyezően kezeld: alapértelmezett egy bemutatott oldal + ellenoldali végrehajtás szövegben, ha nem pedagógiailag félreérthető; váltott mozgásnál mindkét oldal legyen látható. Tükrözés csak szimmetrikus eszköz/stúdió esetén és ellenőrzött karakterrel, soha ne jeleníts meg hamis fogást vagy feliratot. A teljes katalógusban a negatív húzódzkodás vagy dobozra ugrás nem erőltethető visszafelé lejátszott, hamis hurokba.

## 5. Közös gyártási szabvány (pilot, javaslatok, nem végleges app-spec)

- Egyetlen fotószerű felnőtt sportoló: azonos arc, frizura, testarány, bőrtónus, semleges egyszínű edzőruha, cipő, márkajelzés nélkül. Saját vagy igazolt licencű karakter. `pilot/shared/character.blend`, `character-front.png`, `character-3q.png`, `character-profile.png`, `character-spec.md`, `studio.blend`, `assets-lock.json`. AI-nál ugyanennek a személynek egyetlen rögzített referenciaképe (a szögek csak QA-ra); a kiválasztott oldal és fény egyformán dokumentált. Karakter- és asset-hash, licenc, eredet, szerző, hozzájárulás hivatkozása, verzió. A MakeHuman alapmodell CC0-s részeit az ATADO említi, de a végső ruhát, hajat, textúrát külön vizsgáld. Ha nincs jogtiszta, elég jó karakter, ez blokkolja az egységes végleges pilotot; a régi stilizált baseline nem elfogadott végső látvány.
- Fix semleges stúdió, állandó színhőmérséklet/expozíció, kamera és vetítés, lágy árnyék, látható test–eszköz határvonal. Kameranézet a TSV szerint: tipikusan 3/4, eltérő magasság csak a kontaktus olvashatóságáért. Ne vágd le az aktív végtagot vagy a releváns eszközpályát. Az A/B ugyanazon képkivágásban, azonos mozdulat/ütem, azonos karakter, ugyanaz a célfelbontás.
- Rig szétválasztása: `athlete`, `equipment`, `contacts`, `camera`, `lights`; méter egység, rig local/world koordináták és FK/IK dokumentálva. Merev eszközöknek fizikai tengely/pálya; kétkezes rúdhoz egy merev test + két kéz IK, kézisúlyzókhoz külön testek, kábelspline vezetett csigán, szalag deformálódik de horgonya fix, pad/görgő/comb/lábtámasz explicit kontaktus. Merev tárgyat ne mozgass pusztán az egymástól független kézcsontokkal. Ütközésvizsgálat minden frame-en; kontaktus és test–eszköz áthatolás nem ugyanaz. Deformációt ellenőrizd csont- és hálószinten.
- A TSV 52 sablonkulcsa nem 52 külön rig: közös komponensekből összerakható paraméterezett mozgásvariánsok. A sablon `machine-*` a tengely/sín/vezetett eszköz; `cable-*` és `band-*` a rögzített/vezetett csatlakozás; `press-*`, `row-*`, `curl-*`, `extension-*`, `raise-*`, `squat-*`, `hinge-*`, `lunge-*` közös ízületi rig és cserélhető támasz; `hang`, `dip`, `pushup`, `bridge`, `core-*`, `hold-floor` kontaktus-alapú; `cycle-*`, `plyometric`, `kb-ballistic` időzítés, fázis, talajfogás szerint. Sablonváltozóként fogás, oldal, pad-dőlés, eszköz, start/peak/end, ROM, tempó, horgony, kamera. P0-01..08 futtatási sorrend; P1 (67) összetett/kontaktusos vagy nyitott variáció; P2 (65) standard újrahasználás. A P1/P2 nem gyártási engedély és nem egészségügyi kockázati besorolás.
- Közös első teszt: 784×576 (pilot baseline, 16-tal osztható), kimenet 24 fps CFR, 3,5–6 s normál tempójú teljes ismétlés/ciklus; plank 4 s; ahol szakmailag szükséges (negatív), eltérő időtartam dokumentálható. Ne gyorsíts csak a méretkeretért. Ciklusnál azonos fázis, ne ismételd duplán a záró kezdőkockát; statikusnál valós tartás; szükség esetén nincs loop. Némított H.264 MP4 `yuv420p` és WebP poster. Mérj 784×576 és opcionálisan 960×704 (arányhoz közeli, 16-tal osztható, torzítás nélkül) vagy kisebb jelöltet ugyanazon két kiválasztott pilotklipen; a minőség és app-mérés döntsön. Javasolt méretcél 1 MiB/klip, nem végleges hard limit; poster 80 KiB körül. Minden méret ténylegesen mérendő; a célt meghaladó, de szükséges minőséget ne selejtezd indoklás nélkül, jelezd a tárolási kompromisszumot.

## 6. Eszköz-shortlist és végrehajtás

Hivatalos források 2026-11-30-án ellenőrizve; az itt jelzett hardver-tervezési számok javaslatok, nem mért TrainPilot-adatok vagy minden konfigurációra érvényes minimumok. A pontos verziót, csomag- és modellhasheket, függőségek licenceit a futás előtt rögzítsd. A Blender letöltési követelmény- és licencoldala 403-at adott a kutatásban, ezért a licencet a hivatalos GitHub-tükörből, a render CLI-t a kézikönyvből ellenőriztük.

| Eszköz, hivatalos forrás | Licenc | Futtatási igény, szerep és döntés |
|---|---|---|
| [Blender](https://github.com/blender/blender), [CLI render](https://docs.blender.org/manual/en/latest/advanced/command_line/render.html) | GNU GPL (a jelenlegi hivatalos tükör GPLv3-at ír; pinelt 4.3.2 licence ellenőrzendő) | CPU vagy támogatott GPU; 4.3.2 a dokumentált pilot-verzió, azzal nyisd az eredetit. Tervezési workstation: 32 GB RAM, 8–16 GB VRAM ha GPU-render, CPU fallback. Python/bpy, IK, constraint, rigid equipment, render PNG, BVH/import, QA. Elsődleges kontrollált út. A renderelt média jogállása az assetektől függ. |
| [Wan2.2-Animate-14B repo](https://github.com/Wan-Video/Wan2.2), [hivatalos súlyok](https://huggingface.co/Wan-AI/Wan2.2-Animate-14B), [preprocess útmutató](https://github.com/Wan-Video/Wan2.2/blob/main/wan/modules/animate/preprocess/UserGuider.md) | Apache-2.0 kód és modell a hivatalos model card szerint; külön függőségek/extra modellek ellenőrzendők. | Python/PyTorch/CUDA, előfeldolgozó modellek, BF16 és több tíz GB tárhely. Tervezési cél: 80 GB-os GPU a teljes BF16 próbához, 64 GB+ RAM és 100 GB+ szabad tárhely; nem igazolt Animate-minimum. 24 GB GPU-n FP8/offload alacsony mérettel csak mért feasibility, nincs garantált futás. A Wan 5B 4090-es állítás nem Animate-14B benchmark. Azonos karakterkép + saját mozgásvideó → animáció/replacement; nem garantál eszközstabilitást. |
| [ComfyUI](https://github.com/Comfy-Org/ComfyUI), [hivatalos Wan Animate workflow](https://docs.comfy.org/tutorials/video/wan/wan2-2-animate) | GPL-3.0; custom node és modell külön. | Python/PyTorch, kompatibilis GPU, a Wan erőforrásigénye a domináns. A dokumentált workflow BF16 és FP8 súlyopciót kínál; KJNodes és comfyui_controlnet_aux/DWPose szükséges lehet, valamint CLIP Vision, szövegencoder, VAE, a workflow további súlyai. Auditáld a node-kódot és licenceket, ne telepíts automatikusan tetszőleges plugint. Node graph + API JSON, seed, reprodukálható batch. AI-pilothoz ez a fő vezérlő; a Wan hivatalos CLI legyen fallback. |
| [FreeMoCap](https://github.com/freemocap/freemocap), [hardver](https://docs.freemocap.org/reference/system-requirements/), [Blender export](https://github.com/freemocap/freemocap/blob/main/freemocap-docs/docs/guides/blender-export.mdx) | AGPL-3.0, külön exportáló függőségek ellenőrzendők. | Egy kamera 2D; 3D-hez minimum kettő, három javasolt, ChArUco kalibráció, szinkron, stabil állvány és jó fény. CPU működik, GPU gyorsít. Saját engedélyezett felvétel → 3D skeleton → Blender retarget. Kéz/eszköz pályája és takarás nem garantált, javítás IK-val; nem szükséges, ha nincs saját felvétel vagy a kézi rig gyorsabb. |
| [FFmpeg](https://ffmpeg.org/), [licenc](https://ffmpeg.org/legal.html), [ffprobe](https://ffmpeg.org/ffprobe.html) | LGPL-2.1+ alap; GPL opciók (pl. libx264) GPL-re változtatják a buildet. H.264 esetleges szabadalmi/terjesztési követelmények külön ellenőrzendők. | CPU és lemez; `libx264`, `libwebp` elérhetőségét ellenőrizd. Renderelt PNG → egységes MP4/WebP, metadata, teljes dekódolás, frame-kivágás, hash. A helyi CLI használata nem jelenti a kód appba csomagolását. |
| [Repo `/trainpilot-video-plan`](https://github.com/fuloplevente1998/Native-AI-Studio/blob/design/468-exercise-stills/.claude/skills/trainpilot-video-plan/SKILL.md), [Claude Code skills](https://code.claude.com/docs/en/skills) | Helyi skill külön licence nem igazolt; Claude Code a szolgáltatói feltételekkel fut. | Claude Code + repo checkout + Python 3 és shell-jogosultság. Kézzel indítsd, csak az aktuális ID leírása/képe, leltár és közös szabályok; nem maga generál videót, a CLI-ket irányítja. Kötelező. |
| [Anthropic skill-creator](https://github.com/anthropics/skills/tree/main/skills/skill-creator), [licenc](https://github.com/anthropics/skills/blob/main/skills/skill-creator/LICENSE.txt) | Apache-2.0 (megnyitott LICENSE.txt). | Claude Code + a skillhez szükséges Python/CLI függőségek. Opcionális, csak ha a pilot után ismétlődő QA/render feladatra külön skill kell, tesztekkel és mért tokenhasználattal. Most ne építs új skillt. |

Nem shortlist: generikus PDF/docx, image prompt, ismeretlen Blender MCP/FFmpeg skill vagy „AI video skill”. A szükséges képességet a repo skill + ellenőrzött CLI/Comfy workflow biztosítja; extra kódot csak konkrét akadályra auditálj. Sem felhős feltöltést, sem paid GPU-bérlést ne indíts felhasználói engedély nélkül.

### B út: Blender (fizikai kontroll)

1. `pilot/shared/` karakter és stúdió, jog/asset-lock. `scene.blend` sablonparaméterekkel és explicit kontaktusokkal. A korábbi T-rúd csak baseline, új jelenet ne írja felül. A legelső teszt EEVEE/viewport vagy olcsó render; csak mozgás QA után Cycles/fotószerű anyagok, denoise. A saját, engedélyezett FreeMoCap felvételt csak opcionálisan használd, hiányában kulcskockás animáció. Rögzíts egy referencia-ismétlést szakmai ellenőrzéssel; ne mozgass merev eszközt a háló szabad deformálásával.
2. Készíts camera-matched `driver.mp4`-et (saját render, jól látható test/arc) és final render PNG-sorozatot. `scene.blend` beállításban frame start/end, fps, output format; `render.log` és `qa-geometry.json` minden frame kontaktus- és metszésvizsgálattal. A scene marad editálható, ne csak baked videó.
3. Példa a gyökérből (`ID` az aktuális gyakorlat, létező mappák és jelenet szükséges):

```bash
set -euo pipefail
ID=t-bar-row
D="docs/design/468/video/pilot/$ID/blender"
mkdir -p "$D/frames"
blender -b "$D/scene.blend" -o "$(pwd)/$D/frames/frame_####" -F PNG -a \
  > "$D/render.log" 2>&1
# A scene frame_start=1, fps=24; az utolsó duplikált loop-frame ne kerüljön az exportba.
ffmpeg -v error -y -framerate 24 -start_number 1 -i "$D/frames/frame_%04d.png" \
  -an -c:v libx264 -preset slow -crf 23 -pix_fmt yuv420p -movflags +faststart "$D/clip.mp4"
# POSTER_S a jóváhagyott, jól olvasható kulcspóz mért időpontja; nem külső videó időbélyege.
POSTER_S=1.5 # csak példa; az adott klip alapján állítsd be
ffmpeg -v error -y -ss "$POSTER_S" -i "$D/clip.mp4" -frames:v 1 -c:v libwebp -quality 82 "$D/poster.webp"
```

### A út: Wan2.2-Animate (karaktermegjelenés, magasabb kinematikai kockázat)

1. Egy közös, saját `character-front.png` vagy 3/4 master referenciakép. Az input a szakmailag ellenőrzött B-driver (vagy ugyanazt a mozgást, nézetet és időzítést mutató saját/engedélyezett felvétel), nem az app YouTube-klipje. Írd `input-manifest.json`-ba input-hash, jogbizonyíték, referencia-hash, modell-commit, node-commit, verzió, paraméter, seed, prompt, output-hash. A saját driver előállításának munkaidejét az AI útnál is számold el: nem ingyenes bemenet.
2. A ComfyUI Template Library-ból a dokumentált `Wan2.2 Animate` workflow; töltsd be a master képet és a driver videót, póz/arc előfeldolgozás. Ellenőrizd a pozíció/arc-kontrollt a driver elején/közepén/végén. A gép/csiga/kerékpár esetén Mix/replacement első választás, mert a saját bemenet környezetének megtartására irányul; az eszköz és kéz ettől még nem lesz automatikusan stabil. A maszk ne nyelje el a fogantyút; mozgó eszköz és kéz takarása képkockánként kontrollálandó. Move/animation csak akkor alternatíva, ha a teljes eszközpálya igazolható. Hosszabbítás csak szükség esetén; a dokumentált workflow 77 frame-es (~4,8 s) szegmensekből építkezik. A native fps és a teljes mozgás időzítése maradjon meg, a végleges export CFR 24 fps (nincs generatív frame-interpoláció a pilotban).
3. P0-01 első kísérlet kis méretben (pl. 512×384, 16-tal osztható), majd a közös 784×576 célra, ha van GPU. BF16 előnyben; FP8/offload csak külön jelölt minőségmérés. Mentett workflow UI és API formátumban, helyi futtatási parancs, rögzített seedek (42, 43, 44; első + max. két javító kísérlet), prompt és maszkverzió minden attempthez. Ha a kis teszt OOM, mérd peak RAM/VRAM, dokumentáld az offload próbát; ha nincs megvalósítható környezet, `BLOCKED`. Ne ismételd vég nélkül. Modelllicenc nem engedély a videóbemenetre.
4. Alternatív hivatalos Wan CLI (pinelt repóban, a `requirements_animate.txt` és `INSTALL.md` szerint telepített környezettel, csak saját bemenettel; útvonalakat a saját munkaterülethez állítsd):

```bash
python wan/modules/animate/preprocess/preprocess_data.py \
  --ckpt_path ./Wan2.2-Animate-14B/process_checkpoint \
  --video_path "$DRIVER" --refer_path "$CHARACTER" \
  --save_path "$PROCESSED" --resolution_area 784 576 --replace_flag
python generate.py --task animate-14B \
  --ckpt_dir ./Wan2.2-Animate-14B --src_root_path "$PROCESSED" \
  --refert_num 1 --replace_flag --use_relighting_lora
```

Ez a hivatalos replacement példa adaptációja; a pinelt CLI `--help`-je és preprocess útmutatója alapján ellenőrizd a paramétereket. Ha animation módot használsz, a megfelelő preprocess és generate flag-eket válaszd (ne keverd a két módot); csak licencelt relighting súllyal. A CLI tényleges futása ebben az előkészítésben nem történt meg. Az `ai/raw.mp4` natív fájl maradjon meg. A végleges kódolás egységes, aránytartó (ha szükséges pad, nem nyújtás):

```bash
D="docs/design/468/video/pilot/$ID/ai"
ffmpeg -v error -y -i "$D/raw.mp4" -an \
  -vf 'scale=784:576:force_original_aspect_ratio=decrease,pad=784:576:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=24' \
  -c:v libx264 -preset slow -crf 23 -pix_fmt yuv420p -movflags +faststart "$D/clip.mp4"
# A saját klipből jóváhagyott POSTER_S időpontban, mint a B útnál.
```

### Előzetes összehasonlítás, mérés előtt

| Szempont | Blender | Wan Animate / ComfyUI |
|---|---|---|
| Azonos edző/arc | Egy közös mesh/material/rig, közvetlen kontroll; fotószerűség művészi munka. | Referenciaképpel javítható, de arcváltozás és takarás utáni drift lehet; frame QA kell. |
| Fogás, gép, pálya | IK/constraint és objektumtengely mérhető; minden frame javítható. | A driver feltétel, nem fizikai constraint; kézcsúszás, kábel és eszköz deformáció nagy kockázat. |
| Képminőség | Világítás, ruha, skin shader, renderidő; determinisztikus. | Lehet fotószerűbb gyorsan; karakterazonosság és részletek ingadozhatnak. |
| Reprodukálhatóság | Pinelt scene/sablon, render-beállítás és hash. | Pinelt súly/seed/node és driver; hardver/numerikus különbségek miatt nem feltétlen bitazonos. |
| Skálázás | Fix közös rig/stúdió, eszközsablonok amortizálhatók. | Előkészítés + GPU-költség + újrapróbálkozás és manuális QA; csak mért elfogadott klipenkénti költségből becsülhető. |

**Alapértelmezett ajánlás a pilot előtt: Blender a geometriai és mozgásbeli alap; AI csak mért minőségi kapu után (akár hibrid: Blender-driver, AI megjelenés).** Ez előzetes kockázati döntés, nem végleges választás. A 8 gyakorlat azonos körülményei teszik összevethetővé.

## 7. Klipenkénti QA — kötelező, mindkét útra azonos

A jóváhagyott saját driver és a pontos katalógusváltozat az összehasonlítási alap, nem az AI output. A következő számszerű küszöbök javasolt pilotkapuk, a T-rúd első kalibrálásánál dokumentáltan pontosíthatók, utána mindkét módszernél és mind a 8 ID-n azonosak. Ne lazíts küszöböt egy konkrét hibás klip kedvéért.

| Kapu | Végrehajtandó mérés / vizsgálat | PASS / FAIL |
|---|---|---|
| Q1 Forrás és változat | `reference-audit.tsv`, saját driver, eszköz/fogás/támasz, start–peak–end annotáció. A katalógus és az edzői referencia alapján értékeld a teljes ismétlést. | A tényleges gyakorlatváltozat egyezik, teljes ROM és kontrollált ütem. Jogbizonyíték minden AI-inputra. Nem igazolt külső referencia mellett is lehet saját, edző által igazolt driver; ezt külön jelöld. |
| Q2 Azonos edző és arc | Normál tempó + 0,25× lejátszás, teljes klip kontaktlapja; az első, csúcs, utolsó és takarás előtti/utáni arc képkockája egymás mellett a masterrel (elöl/3/4/profil). Két ellenőrző ugyanazzal a masterrel, a módszer neve nélkül, ahol lehetséges. Nézd a frizurát, szem/orr/áll arányát, ruhát, bőr tónusát, testarányokat. | 0 identitásváltás, 0 arctorzulás, 0 indokolatlan ruházat/testarány változás. A takart arc nem automatikus FAIL, de az előtte/utána azonosságot igazolni kell. Ha az egész klipben nem ítélhető meg, `UNKNOWN` és új kamera/jelölt. Ne találj ki face-similarity számot. |
| Q3 Biomechanika | Kézzel jelölt kulcsízületek és pózok a saját driverből, legalább start/peak/end és további négy fázis. Egyszerű landmark/pose segíthet, de edzői felülvizsgálat szükséges, különösen takart ízületnél. Azonos fázis alapján hasonlíts, ne nyers frame index szerint. | A látható fő ízületek szögeltérése cél szerint ≤10° a fázishoz illesztett jóváhagyott driverhez képest (nem önálló szakmai bizonyíték); nincs helytelen ROM, lendítés, veszélyes kompenzáció, hibás ismétlés vagy hamis visszajátszás. |
| Q4 Kontaktus és pálya | Blender: minden frame-en world-space célponttáv, tengely, merev tárgy mérete, BVH/mesh ütközés; AI: kövesd a kéz/markolat, rögzített csap, pedál, párna és talaj pontjait, eszköz körvonalát az összes releváns frame-en (kézi jelölés, tracker csak segítség). A képet normalizáld a képmagassággal, az A/B azonos kamera. Takart pont `UNKNOWN`, ne interpolálj bizonyítékként. | Blender: kötelező kontaktustáv a kalibrált célponttól ≤2 cm, rögzített pivot ≤1 cm, merev méretváltozás ≤1%, 0 nem tervezett látható áthatolás. AI: látható kontaktustáv-változás és fix horgony driftje ≤1% képmagasság (576 px-en kb. 6 px), merev eszköz driverhez igazított látható méretváltozása ≤3%; 0 kézelengedés vagy áthatolás. Láthatatlan kritikus kontaktust más nézetű QA-val vagy új jelölttel igazolj, különben nem PASS. 2D AI-mérés nem 3D bizonyíték. |
| Q5 Geometria és kép | Normál és lassított lejátszás, teljes képkockasor kontaktlapok 12–16 frame/lap, kétes szakasz egyes frame-ekben. Figyeld az ujjak számát, végtagok, ruha, rúd/tárcsa/pedál/kábel alakját, takarási sorrendet, világítás flickert. | 0 végtag- vagy eszközszaporodás, olvadás, ugrás, látható torzulás, hibás takarás, zavaró villogás. Egyetlen kritikus frame is FAIL. |
| Q6 Idő, hurok, vizuális egység | Első/utolsó fázis és az átmenet, teljes alak az app várható kis nézetében, poster kiválasztása. | Érthető egy teljes ismétlés/tartás vagy ciklus; nincs vágott súly/aktív végtag, fázisugrás, extra ismétlés; a statikus tartás nem generál mesterséges mozgást. Nem hurokolható feladatnál korrekt egyszeri playback. |
| Q7 Technika | FFprobe JSON, teljes MP4 és WebP dekódolás, SHA-256, frame-szám, idő, bytes, kodek, audio, fps, pix_fmt, mobil teszt. | 784×576 alapteszten, CFR 24 fps, H.264/yuv420p, nincs audio/dekódhiba; olvasható poster. A méretcél és mobil teljesítmény mért eltérése jelentve. |

A geometriai küszöbök az explicit célpontok kalibrált távolságára vonatkoznak, nem a teljes kézfelület közepére (kéz természetesen körbeöleli a rudat). Szándékos bőr/ruha kontaktus nem metszéshiba; a párna és a test élettani érintkezése dokumentálandó. Az AI kísérlet csak akkor elfogadható, ha **minden Q1–Q7 PASS**, és az edzői vizsgálat is igazolt. Blenderre ugyanez vonatkozik. A bizonytalan eredmény `UNKNOWN`, nem PASS. A szakmai jóváhagyó személye/időpontja kell, Claude önellenőrzése csak előszűrés; ne jelents emberi jóváhagyást, ha nincs.

### Technikai CLI kapu (futtasd minden jelöltre)

```bash
set -euo pipefail
# D az aktuális blender vagy ai mappa
ffprobe -v error -show_streams -show_format -count_frames -of json "$D/clip.mp4" > "$D/ffprobe.json"
ffmpeg -v error -xerror -i "$D/clip.mp4" -f null -
ffmpeg -v error -xerror -i "$D/poster.webp" -f null -
sha256sum "$D/clip.mp4" "$D/poster.webp" > "$D/SHA256SUMS"
python3 - "$D/ffprobe.json" <<'PY'
import json,sys
from fractions import Fraction
p=json.load(open(sys.argv[1])); s=p['streams']; v=[x for x in s if x['codec_type']=='video']
assert len(v)==1 and len(s)==1
v=v[0]; assert v['codec_name']=='h264' and v['pix_fmt']=='yuv420p'
assert (v['width'],v['height'])==(784,576)
assert Fraction(v['avg_frame_rate'])==Fraction(v['r_frame_rate'])==24
assert int(v['nb_read_frames'])>0
print('PASS metadata:',v['nb_read_frames'],p['format']['duration'],p['format']['size'])
PY
# A tényleges CFR ellenőrzés: egymást követő frame timestamp-különbségek 1/24 s,
# a konténer time_base kerekítési toleranciájával.
ffprobe -v error -select_streams v:0 -show_frames \
  -show_entries frame=best_effort_timestamp_time -of csv=p=0 "$D/clip.mp4" > "$D/frame-times.csv"
# Minden frame kiolvasása QA-hoz, egyszerre csak a jelenlegi gyakorlatot nézd:
mkdir -p "$D/qa-frames"
ffmpeg -v error -y -i "$D/clip.mp4" "$D/qa-frames/frame_%04d.png"
```

A poster QA saját jóváhagyott mozgásfázisból legyen, ne külső kép. A fenti metadata-assert önmagában nem bizonyít CFR-t vagy szakmai megfelelést: a timestamp-ellenőrzést és a manuális QA-t is végezd el. Alternatív felbontásméréshez külön QA profil és külön output, ne az alaptesztet írd felül.

### Mobil és offline próba

A #468 szerint végleges app-integráció majd külön engedély után. A pilot MP4-eket a tényleges cél Androidon próbáld ki helyi fájlból, offline/repülő módban, a készülék felbontásán és a tervezett részletpanel méretére kicsinyítve. Ha a jelenlegi app még nem tud helyi klipet, natív rendszerlejátszóban végezd az alap kodekpróbát; ezt ne nevezd app-integrációs tesztnek. Dokumentáld a készülék/API, playback start latency (hideg/meleg 3–3 futás, medián), dropped frame, memória/CPU/GPU ha mérhető, olvashatóság és offline eredményt. Későbbi app-kapu: egy közös ID-media feloldó, thumbnail/fallback, részletben explicit playback, listában és háttérben nincs automatikus animáció, Wear alapból nincs videó, TalkBack/reduced motion, lifecycle/CPU/bundle hatás. Nincs új buildkapu vagy helyi Gradle; natív módosítás esetén csak a repó meglévő CI-je. Fizikai eszköz hiánya `BLOCKED`, nem zöld teszt.

## 8. Várt fájlok, mért összehasonlítás és készre jelentés

A repóban a dokumentáció, reprodukciós szkriptek, lock és kis elfogadott minták kerüljenek a pilot alá; nagy modellek, saját nyers felvételek, cache, frame-ek és több GB ideiglenes fájl **ne kerüljenek gitbe**. Az alábbi könyvtárszerkezet logikai, az egyes nagy binárisok helyét helyi/engedélyezett artifact tárban relatív hivatkozással és hash-sel rögzítsd. Ne commitolj személyes adatot, hozzájárulás teljes dokumentumát vagy kulcsot.

```text
docs/design/468/video/
  ATADO.md                          # változatlan eredeti
  CLAUDE-EXECUTION.md               # ez a terv
  exercise-video-plan.tsv            # 140 adat + fejléc
  inventory.py                       # eredeti segéd
  t-bar-row/                         # eredeti pilot, változatlan
  pilot/
    preflight.md                     # HEAD, gép, RAM/VRAM, disk, verziók, engedélyek
    shared/                          # character.blend, master képek, studio.blend, assets-lock.json
    scripts/                         # saját rig-build, QA, batch/export, verziózott kód
    reference-audit.tsv              # 8 ID forrásauditja, rep timestamp, jog
    <exercise_id>/                   # 8 kiválasztott ID, egyenként
      spec.json                      # frozen variant, target ROM, tempo, contacts, camera
      blender/                       # scene.blend, driver.mp4, clip.mp4, poster.webp, render.log, qa-geometry.json
      ai/                            # workflow.json, workflow-api.json, input-manifest.json, raw.mp4, clip.mp4, poster.webp vagy BLOCKED.md
      qa-blender.json                # Q1..Q7, frame-tartományok, eltérések, reviewer, verdict
      qa-ai.json                     # ugyanaz, vagy BLOCKED indok
    attempts.tsv                     # minden futás, a sikertelenek is
    comparison.tsv                   # 8 ID × 2 módszer aggregált sor
    mobile-check.md                  # valódi Android playback/offline vagy blokker
    pilot-report.md                  # mért döntés, nem gyártási jóváhagyás
```

`attempts.tsv` oszlopai: `exercise_id,method,attempt,seed,source_hash,workflow_hash,hardware,setup_min,driver_min,human_edit_min,render_or_infer_min,review_min,wall_min,peak_vram_mb,peak_ram_mb,output_bytes,compute_cost,currency,cost_basis,qa_status,fail_codes,artifact_path`. CPU/GPU-idő és aktív emberi munka külön; osztott setup egyszer, később külön amortizációval. A nem mért adat `NA`, nem 0. Az AI driver költségét számold el akkor is, ha a B út már létrehozta. Ár esetén tényleges számla/díj vagy egyértelműen jelölt tarifa és mért használat, ne találj ki Ft/kWh-t. Közös eszközhasználatot ne számolj kétszer az összprojektben, de a módszerenkénti önálló költséget mutasd meg.

`comparison.tsv` oszlopai: `exercise_id,method,attempted,attempt_count,first_pass,final_pass,Q1,Q2,Q3,Q4,Q5,Q6,Q7,coach_status,active_min,total_compute_min,total_cost,bytes,seconds,peak_vram_mb,blocking_reason`. Pontosan 16 tervezett sor; blokkolt módszer sorai nem tűnhetnek el. A `pilot-report.md` legalább:

- 8/8 cél per módszer, megvalósított/megkísérelt/elsőre elfogadott/végleg elfogadott számláló; elfogadási arány nevezője mindig 8, emellett a tényleges próbák aránya is. Ha egy út BLOCKED, külön jelöld, ne vond össze minőségi FAIL-lel. Sikertelen futások és újragenerálás darabszáma, oka, idő/költség. B és A maximum 3 rögzített jelölt/ID (kezdeti + 2 javítás); ezen felül csak dokumentált új pilotkör, nem korlátlan tuning.
- Módszerenként összes és medián aktív művészi/QA perc, GPU/CPU futásidő, elfogadott klipenkénti összköltség = minden kísérlet költsége / elfogadott klipek száma; 0 elfogadottnál `NA`. Közös rig/asset setup, gép- és családsablon létrehozása külön. Készíts 140-re mért adatból forgatókönyvet: a TSV sablon/komplexitás csoport darabszáma × pilotból indokolt egységidő (nem lefedett csoport külön tartomány vagy ismeretlen), setup + QA + várható újrapróbálkozás. Ne szorozd vakon egy klip idejét 140-nel. Add meg a bizonytalanságot, p50 és mért legrosszabb értékeket, becsült fájlméretet, bundle vs on-demand/offline tárolási kompromisszumot. A költség/munkaóra felső keretét a felhasználó döntse el.
- **Javasolt döntési kapu:** B akkor gyártásra javasolható, ha mind a 8 végleges klip Q1–Q7 és szakmai PASS, technikai/mobil bizonyítékkal. A vagy hibrid A/B csak akkor, ha 8/8 végső teljes PASS, legalább 6/8 elsőre PASS, nincs egyetlen végső identitás-, kontaktus-, alak- vagy mozgáshiba, és az elfogadott klipenkénti mért összmunka vagy összköltség legalább 20%-kal jobb, vagy az edzői és vizuális bírálat egyértelműen jobb az elfogadott költségkereten belül. A 6/8 és 20% előre javasolt, nem a user által rögzített küszöb; ha mindkét módszer megfelel, a mérési eredmény és felhasználói döntés számít. Ha csak egyes gyakorlatok AI-sikeresek, hibrid csak külön családonkénti jóváhagyással, azonos karakterrel; ellenkező esetben Blender. Ha egyik sem teljesíti a minőségi kaput, állj meg és javasolj célzott új pilotot. A 8 minta nem bizonyít 140/140 minőséget, a későbbi gyártásban minden klip ugyanezt a QA-t igényli.
- Készre jelentés feltétele: forrásleltár egyezik (140 ID, 8 audit), ténylegesen létező és dekódolható pilotkimenetek vagy pontos blokker, QA és valós mérőszámok, a teljes gyártásról szóló döntési javaslat, draft PR/worktree/HEAD és fájlhivatkozások. Frissítsd a rövid HANDOFF #468 részt a konkrét eredménnyel, a nyitott kérdésekkel, ne jelents teljes #468 kész állapotot. Ha nincs edzői/Android-jóváhagyás, `pilot technikailag elkészült, elfogadás függőben` vagy `BLOCKED`, nem végleges PASS.

**STOP:** a felhasználónak küldd a 8-as pilot mért eredményét és a döntési javaslatot. A 140 teljes klip, appbeli integráció, merge, kiadás, fizetős szolgáltatás és ticket-zárás csak külön, erre vonatkozó felhasználói engedély után. Ne indítsd el előre a többi gyakorlat renderelését.

## Végrehajtási korrekciók – P0-01 (2026-12-01, Claude Code)

Az átadó állításait a repóval és helyi méréssel összevetve az alábbiak módosultak; a részletek a `pilot/` mappában.

1. **Kiinduló HEAD:** a #471 ág friss feje `d2d2b1d8` (a `307d3fcb` után still-javítások, `VISUAL_REVIEW.md`, terv + TSV). A 140 ID és a leltárkapu változatlanul PASS.
2. **Régi `.blend`:** nem üres, Blender 4.3.2-ben megnyílik (`pilot/t-bar-row/old-pilot-audit.md`). A 90 kocka / 24 fps / 784×576 / H.264 állapot mérve igazolt; a 37 alakkulcs a Basis + 36 „Emelés” kulcs. Az ember, a rúd, a tárcsa és a fogantyú **egy hálóban** van, ezért a régi rúd/tárcsa nem újrahasználható merev eszközként; csak a hátsó talplemez + csapágybak, a padló, a 3 fény és a világ.
3. **Renderelő:** GPU nincs, ezért EEVEE/viewport helyett az első teszt is Cycles CPU (48 minta, adaptív + OIDN). 4 vCPU-n ~15 s/kocka 784×576-on.
4. **A (AI) út:** `BLOCKED` – nincs GPU, a Wan2.2-Animate-14B feltételei nem teljesülnek; fizetős GPU engedély nélkül nem indult. A B-driver és a karakter master képei saját renderek, így egy későbbi engedélyezett futás bemenete jogilag tiszta.
5. **Referencia:** a P0-01 YouTube-link oEmbed szerint nyilvános és beágyazható (szerző egyezik a `demo.credit`-tel), de lejátszani itt nem lehetett: `viewed=NO`, változat és időbélyeg nem igazolt. A változatot a katalógusjegyzet és a still (VISUAL_REVIEW #130 Pass) rögzíti.
6. **Geometriai korlát (új mérés):** V-fogantyúval a rúd alatt a mozgástartományt a tárcsa–áll és a rúd–comb/alhas távolság korlátozza. Ütközésmentesen 15 cm kézemelés (könyök 17°→92°) érhető el 3,6 cm legkisebb hézaggal; a fogantyú a felső helyzetben ~12 cm-re marad a mellkas alsó részétől. 5 kg-os (r = 0,115 m) tárcsával ~20 cm érhető el. Edzői döntés kell (lásd `pilot/pilot-report.md`).
7. **Karakter:** a jogtiszta, riggelt közös karakter elkészült (MakeHuman CC0, 163 csont), de stilizált. A fotószerű végleges látványhoz jogtiszta fotószerű karakter kell; ez nyitott döntés.
