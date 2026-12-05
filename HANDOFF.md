# HANDOFF – TrainPilot Exercise Lab (#468, 140 edzésklip)

Állapot 2026-12-05. A Blender-pilot folytatódik a **`codex/anatomy-studio-pilot`** ágon. A fordított evezés `f058690` állapotán a teljes GitHub strict QA és a célzott kontaktlap elkészült. [Exercise Lab draft PR](https://github.com/fuloplevente1998/TrainPilot-Exercise-Lab/pull/2)

## A 140 klipes újraellenőrzés utáni javítási kör

A texturált pilot 840 kontaktlap-kockáján 61 OK, 54 javítandó, 21 bizonytalan és 4 súlyos besorolás született. Ez a besorolás a `9f4a839` alapállapoté. A lentiek célzott javítások, az összesített vizuális számok újramérése nyitott. [Alap kontaktlapfutás](https://github.com/fuloplevente1998/TrainPilot-Exercise-Lab/actions/runs/47467894918)

- `seated-cable-row` · Stabil törzs, a csigafogantyú az alsó bordákhoz érkezik, a talp a láblemez felületéhez igazodik. Könyökhajlítás az első kockán 74,26° → 19,77°, a 44. kockán 80,34° → 104,50°. Helyi strict QA **PASS**, fogási rés 14,9 mm.
- `single-leg-db-rdl` · Magasabban maradó medence, közel nyújtott hátsó láb és lazán nyújtott kar. A 44. kockán a támasztérd 87,19° → 30,22°, a hátsó térd 91,78° → 21,99°, a súlyt fogó kar könyöke 80,92° → 22,79°. Helyi strict QA **PASS**, fogási rés 14,8 mm.
- `inverted-row` · A rögzített saroktámasz körül fordul a nyújtottabb test. A rúd az alsó mellkas fölött van. A 108 kockás helyi strict QA **PASS**, 0 rúdátfedéssel és 0 mm hurokeltéréssel. A bal térd hajlítása az első képkockán 69,26° → 17,75°, a csúcspózban 49,38° → 17,45°. A csúcspózban a rúd alsó felületétől az alatta levő testhálóig mért függőleges távolság körülbelül 52 mm. Az oldalnézeti próba a helyi Blender-csomaggal, denoiser nélkül készült.
- `kb-halo` · Az arc előtt távolabb halad a súly, oldalt lejjebb kerül a fogás, és az átellenes könyök pályája változott. A helyi 96 kockás hálómérésben **20 → 6** az érintett képkockák száma az előző, `4768da4` változathoz képest. A kéz–fej metszés megszűnt. Két kockán maradt felkar–fej, négyen pedig alkar–törzs vagy kar–kar metszés. A helyi strict QA **PASS**, a legnagyobb fogási rés 11,0 mm a 30 mm-es határ mellett. A súly legnagyobb képkockánkénti lépése 18,34 mm. A könyök legnagyobb képkockánkénti elmozdulása 347 → 194 mm, így az oldalsó átfordulás még finomítandó.

Érintett sablonok a `tp_benches.py`, a `tp_templates.py` és a `tp_kettlebell.py`. A teljes strict-compare eredmény az alapállapoton, a két korábbi javítás után és a fordított evezés javítása után is 140/140 PASS, azonos gyakorlat-ID-kkel. A változatlan `db-chest-fly` jelenet képmargója az összesítésekben 0,1211 és 0,1212 között változott, 0 kieső képkockával. [Alapfutás](https://github.com/fuloplevente1998/TrainPilot-Exercise-Lab/actions/runs/47462031872) · [28ae8fd strict-compare](https://github.com/fuloplevente1998/TrainPilot-Exercise-Lab/actions/runs/47472183191) · [f058690 strict-compare](https://github.com/fuloplevente1998/TrainPilot-Exercise-Lab/actions/runs/47473451859) · [Fordított evezés kontaktlap](https://github.com/fuloplevente1998/TrainPilot-Exercise-Lab/actions/runs/47473454626)

## Halo – ütközés részjavítása

- A 96 képkockára futó hálómérés a felkart, az alkart, a kezet, a fejet, a törzset, a hajat és a kettlebell részeit vizsgálja. Az eredeti klipen 69 kockán talált metszést. A 15-15 kockás kezdeti kar–fej találatot a pontosított csoportosítás felkar–fej metszésnek mutatta.
- A súlyt 31 mm-rel kifelé helyeztük a fogantyúszár tengelyében, a kézcél közben az eredeti pályáján marad. Az átellenes könyök az elölről oldalra fordulás fázisában előrefelé kerül. A teljes ciklusban 69 → 31 az érintett képkockák száma. A karakter és a kettlebell között 49 → 0, a kar és a fej között 32 → 31, az alkar és a törzs között 4 → 4, a kar és a haj között 0 → 1 kocka érintett.
- A halo továbbra is javítandó. A megmaradt ütközések közül a 24. és 74. kockán van a legtöbb metsző hálólap. A hurokhatáron a súly elmozdulása 8,09 → 9,10 mm, a ciklus legnagyobb kockánkénti lépése 22,04 → 28,69 mm.
- A célzott kör **2/2 PASS**, a teljes szigorú QA **140/140 → 140/140 PASS**, 139 egyező nyers kliperedménnyel. A külön hálómérés eredményei az anatómiai JSON-ban vannak. A vizuális minta hat GitHub-kocka és a 96 kockás, dekódolásra ellenőrzött próba. [Célzott QA és hálómérés](https://github.com/fuloplevente1998/TrainPilot-Exercise-Lab/actions/runs/47461826068) · [Teljes QA](https://github.com/fuloplevente1998/TrainPilot-Exercise-Lab/actions/runs/47462031872) · [Kontaktlap](https://github.com/fuloplevente1998/TrainPilot-Exercise-Lab/actions/runs/47461825907)

Módosított fájlok a `tp_kettlebell.py`, a `tools/anatomy_diagnostics.py` és a `tools/halo_mesh_diagnostics.py`. A korábbi képi átnézésből négy súlyos, külön javítandó klip maradt nyitva. Ezek a `machine-chest-press`, a `seated-cable-row`, az `inverted-row` és a `single-leg-db-rdl`.

## Előző javítások – kettlebell

- `kb-swing` · A súly pályája a tényleges karhosszhoz igazodik. A 34–51. képkockán a könyökhajlítás mindkét kart együtt számolva 88,99–103,85°-ról 21,92–29,50°-ra csökkent. A kontaktlapon a hátulról induló csípőmozgás és a felső hosszú kar elkülönül.
- `kb-deadlift` · A csípő magasabbról és hátrébbról indul. Az első kockán a bal térdhajlítás 106,07° → 70,36°, a bal könyökhajlítás 23,56° → 22,29°. A súly alja a kezdőkockán 0,00 mm-re van a padlótól.
- `kb-halo` · Alacsonyabb íven fordul a súly, a két kézcél a saját fogantyúszárát követi. A kézcélok legnagyobb eltérése a megfelelő szár tengelyétől 168,66 → 10,96 mm. A hurokhatáron a súly elmozdulása 5,09 → 8,09 mm. A vizuális és anatómiai vizsgálat szerint a fogáson még van részlethiba. A 960 ujjhegy-mérésből 16 kisebb a 15 mm-es szársugárnál.
- A célzott kör **6/6 PASS**, a teljes regresszió **140/140 → 140/140 PASS**, 137 egyező nyers kliperedménnyel és 0 kieséssel. A lebegéskapu 41/41, a többi kapu egyenként 140/140. Szemmel ellenőriztem a három módosított klip és a goblet guggolás kontrolljának hat mintakockáját. A helyi H.264-próbák 24 fps mellett 96, 108 és 108 képkockásak, mind dekódolható. A készülékes ellenőrzés még nyitott. [Célzott QA és nyers anatómiai adatok](https://github.com/fuloplevente1998/TrainPilot-Exercise-Lab/actions/runs/47458776326) · [Teljes QA](https://github.com/fuloplevente1998/TrainPilot-Exercise-Lab/actions/runs/47459169979) · [Kontaktlapok](https://github.com/fuloplevente1998/TrainPilot-Exercise-Lab/actions/runs/47458776186)

A kör érintett fájljai a `tp_kettlebell.py`, `tp_templates_fix.py` és a `tools/anatomy_diagnostics.py`.

## Előző javítások – rúdfogás és tenyértámasz

- Hét rúdfogás változott. A fekvenyomás négy változata, a fej fölé nyomás és a két bicepszhajlítás ujjai hosszuktól függő hajlítást kaptak. A fekvenyomás felső mintapózában, az 53. képkockán a bal mutatóujj hegye 39,37 helyett 23,36 mm-re, a középső ujj hegye 34,72 helyett 25,07 mm-re van a rúd tengelyétől. A hüvelykujj egész klipen 23,32–24,41 mm között marad.
- A hegymászó mindkét tenyere végig 2,24 mm-re van a padlótól, a korábbi legnagyobb rés 18,66 mm volt. A padon tolódzkodásnál a szélesebb párna és a korrigált kartartás után mindkét tenyér a párna fölé kerül. A teljes ciklusban 1,74–3,47 mm a tenyérrés.
- A `kb-halo` utolsó és első képkockája között 102,04 mm-ről 5,09 mm-re csökkent a súly elmozdulása. A cikluson belüli legnagyobb lépés 132,59 mm helyett 17,55 mm. A helyi 96 képkockás próbavideó H.264, 24 fps és végig dekódolható. A javítás a hurokra vonatkozik. A fej körüli pálya magassága és a kétkezes fogás további vizuális ellenőrzést igényel.
- Célzott QA **11/11 PASS**, 1116 kocka anatómiai méréssel. A teljes geometriai QA **140/140 → 140/140 PASS**, kieső klip nélkül. A lebegéskapu 41/41, a többi kapu egyenként 140/140. A QA-kód és a küszöbök változatlanok. Az új kontaktlapokon mind a tíz módosított klip és az elöl guggolás kontrolljának hat mintakockáját ellenőriztem. Az elkészült teljes próbavideó a halo. [Célzott QA](https://github.com/fuloplevente1998/TrainPilot-Exercise-Lab/actions/runs/47452603748) · [Teljes QA](https://github.com/fuloplevente1998/TrainPilot-Exercise-Lab/actions/runs/47453039284) · [Kontaktlapok](https://github.com/fuloplevente1998/TrainPilot-Exercise-Lab/actions/runs/47452603896)

A kör érintett fájljai a `tp_benches.py`, `tp_floor_hold.py`, `tp_hand_pose.py`, `tp_templates.py` és `tools/anatomy_diagnostics.py`. A megjelenés finomítása a gyakorlatok jóváhagyása után kerül sorra.

## Első Blender-pilot

- A jobb kéz ujjhajlításának tükrözését, a két bicepszhajlítás csuklóját és hét egyenes rúdfogás hüvelykujjpózát módosítottuk. Fekvenyomásnál a hüvelykujj hegye mindkét kézen 23,32–24,41 mm-re került a rúd tengelyétől. A felhasználói próba szerint a körbezáró ujjak formája továbbra is javítandó. A tengelytávolság csak a hüvelykujj helyzetét méri.
- A sima fekvőtámasz tenyérrése 6,24–7,27 mm-ről 2,24–3,25 mm-re csökkent. A tíz fekvőtámasz-változat mért támaszfázisaiban 2,23–3,70 mm a tartomány. Az egykezes evezés és a tricepsz-kickback támasztenyere 1,74 mm-re került a padtól. A hegymászónál a jobb tenyér legfeljebb 18,66 mm-re emelkedik a padló fölé, 45 képkockán jelzett a mérés. A padon tolódzkodásnál a tenyérközép vetülete mindkét oldalon kívül esett a pad mérési területén, ezért a rés nincs megmérve.
- A bird dog két nyújtott oldali csúcspózában a bokacsavarás 180°-ról 0°-ra csökkent. A bolgár guggolás hátsó térde az 53. képkockán 28,20° helyett 83,47°-ra hajlik. A hátsó lábfejet padra helyeztük, a térdet oldalnézet mutatja. A pilot matt, törtfehér stúdiót használ.
- A szigorú QA alapja **140/140 PASS**, az első teljes pilot **138/140 PASS** az evezés és a kickback 40,7 mm-es támaszrése miatt. A támaszkéz helyreállítása után a legutóbbi célzott kör **26/26 PASS**, minden kapun kiesés nélkül. A legutóbbi commit teljes regressziós futása az átadásig nem indult el. A szigorú QA fájljai és küszöbei változatlanok. [Alapfutás](https://github.com/fuloplevente1998/TrainPilot-Exercise-Lab/actions/runs/47274669679) · [Első teljes pilot](https://github.com/fuloplevente1998/TrainPilot-Exercise-Lab/actions/runs/47406699123) · [Legutóbbi célzott QA és 2688 képkocka nyers anatómiai adatai](https://github.com/fuloplevente1998/TrainPilot-Exercise-Lab/actions/runs/47409935559)
- Vizuálisan ellenőriztük a két curl, a bird dog és a bolgár guggolás első pilotlapját, a két padon támaszkodó klip javítását és a fekvenyomás, illetve a sima fekvőtámasz közelijeit. A legfrissebb kontaktlapfutás ellenőrzése és a módosított klipek teljes hosszúságú visszanézése nyitva maradt. [Első pilotlapok](https://github.com/fuloplevente1998/TrainPilot-Exercise-Lab/actions/runs/47406026017) · [Padon támaszkodó klipek](https://github.com/fuloplevente1998/TrainPilot-Exercise-Lab/actions/runs/47407604891) · [Legfrissebb kontaktlapfutás](https://github.com/fuloplevente1998/TrainPilot-Exercise-Lab/actions/runs/47409935370)

A Gemini-pilot módosított fájljai a `tp_hand_pose.py`, `tp_rig.py`, `tp_templates.py`, `tp_templates_fix.py`, `tp_floor_support.py`, `tp_floor_hold.py`, `tp_lunge.py` és `tp_backdrop.py`. A `tools/anatomy_diagnostics.py` a `strict-compare.yml` opcionális, képkockánkénti mérését adja.

## Jelenlegi teszt-APK és Play-beküldés

Az alkalmazásban az öt elkészült animációs csomag korábbi, 140/140 szigorú QA-val ellenőrzött renderje van. A #492 továbbra is draft. A telefonos jóváhagyás nyitott. Készüléken az elöl guggolás rúdtartását a mélyponton és a `kb-halo` jelzett hurokugrását kell visszanézni. [Teszt-APK és videólejátszó](https://github.com/fuloplevente1998/Native-AI-Studio/pull/492)

A következő Play-beküldés előtt ellenőrizendő az **Alkalmazástartalom → Helyengedélyek** nyilatkozat. A telefonos és órás kültéri GPS-követés pontos helyet kér. A Console állapota nyitott, a Google határideje 2027. január 27. [Külön Play Console issue](https://github.com/fuloplevente1998/Native-AI-Studio/issues/493)

## Felfüggesztett kísérlet – 140 AI-generált videó

Az AI-videós próba időigénye miatt a Blender-videók javítása folytatódik. Az AI-kísérlet terve a Native AI Studio külön issue-jában marad. [AI-videók #494](https://github.com/fuloplevente1998/Native-AI-Studio/issues/494)

1. Az Exercise Lab `main` ágáról induljon külön munkaág és külön PR. A cél 140 új, AI-generált edzésvideó. A Blender-sablonok és specifikációk a mozgás leírásához szolgálnak. A végleges klipeket videógeneráló modell készíti.
2. A katalógus 140 `exercise_id`-jához készítsünk egy-egy mozgásleírást a sablonokból és internetes videóreferenciákból. Rögzítsük az eszközt, a nézetet, a támaszokat, az indító, szélső és záró pózt, valamint a forrás URL-jét. Képkockát vagy videót generálási bemenetként csak saját vagy igazoltan erre engedélyezett anyagból adjunk át.
3. Az első próba a Codexben telepített `@app-6a1f42809af88191ae3055304a69523a` videópluginnal készüljön. A meglévő saját gyakorlatképek referenciát adnak az egységes archoz, testalkathoz és öltözékhez. A kiválasztott matt törtfehér stúdióban gyakorlatonként fix nézet mutassa a fontos ízületeket és az eszközt. Az öt próbaklip a fekvenyomás, a csigás bicepszhajlítás, a bird dog, a bolgár guggolás és a sima fekvőtámasz. Az elfogadott próbabeállítással készülhet el a teljes katalógus.
4. Mind a 140 kész klipet nézzük végig mozgásban. A fogáshoz és a támaszhoz vizsgáljunk közelit is. Ellenőrizzük a variánst, a mozgástartományt, az ujjak és ízületek helyzetét, az eszköz stabil alakját, a tenyér- és lábtámaszt, a képkivágást és a hurok átmenetét. A Blender jeleneteken futó geometriai QA eredménye nem terjed ki az új MP4-ekre.
5. A külön PR-ban 140 egyedi ID-hoz tartozó, offline lejátszható MP4 (H.264), 140 poszter és egy forrás- és ellenőrzési jegyzék legyen. A jegyzékben szerepeljen a referencialink, a felhasználási státusz, a modell, a jóváhagyott fájl és az ellenőrzés eredménye. Ellenőrizzük a teljes darabszámot, a dekódolhatóságot és az SHA256-ot. Az appba kerülés az AI-videók elfogadása után következik.

## A fix/coach-review alapról örökölt munka
- Gemini-sablonok (`gemini-src/docs/design/468/video/pilot/scripts/`), szigorú QA (`tools/strict_qa.py`): **140/140 PASS** (run 47104724274).
- Texturált közös karakter `docs/design/468/video/pilot/shared/character-textured.blend` (CC0, forrás: `shared/textures/SOURCES.md`); workflowk alapja `character=textured`.
- Semleges szürke stúdióháttér: `scripts/tp_backdrop.py`.
- Automatikus kamera (`tp_camera.py`), gumiszalag (`tp_band.py`), kerékpár (`tp_bike.py`), támasz-deklaráció (`tp_support.py`).
- Edzői átnézés javító csomagjai: **1. guggolás/kitörés** (`tp_squat.py`, `tp_lunge.py`, `tp_limbs.py` – térdpálya, egyenes sípcsont/alkar), **2. fekvőtámasz/plank** (`tp_floor_support.py`, `tp_floor_hold.py`), **3. gépek/padok** (`tp_machines.py`, `tp_benches.py`). Bekötés: `tp_templates_fix.py` OVERRIDES.

## A 4. és 5. csomag eredménye

Az alap `fix/coach-review` ága a `95b17a013fdc96cb1446162fe536ff349e8bc361` commitnál 140/140 szigorú PASS-t adott texturált karakterrel. Az érintett klipekről és három kontrollról készült kiinduló kontaktlap. [Alap QA](https://github.com/fuloplevente1998/TrainPilot-Exercise-Lab/actions/runs/47126855851) · [Alap kontaktlap](https://github.com/fuloplevente1998/TrainPilot-Exercise-Lab/actions/runs/47127060190)

| Csomag | Ellenőrzött kód | Célzott szigorú QA | Teljes szigorú QA | Kontaktlap |
|---|---|---|---|---|
| 4. Fogás és súlyirány | `35c08c068d4a15d533a5c6dbb1c30e463ce98d75` | [47209294237](https://github.com/fuloplevente1998/TrainPilot-Exercise-Lab/actions/runs/47209294237) · 20/20 → 19/20 a próbaváltozaton | [47210210899](https://github.com/fuloplevente1998/TrainPilot-Exercise-Lab/actions/runs/47210210899) · 140/140 → 140/140 a visszaállítás után | [47211034892](https://github.com/fuloplevente1998/TrainPilot-Exercise-Lab/actions/runs/47211034892) |
| 5. Variánsok, járás, ugrások | `666885300d6ad3d735ddb350d9258141c30b4b16` | [47211330900](https://github.com/fuloplevente1998/TrainPilot-Exercise-Lab/actions/runs/47211330900) · 18/18 → 18/18 | [47211898266](https://github.com/fuloplevente1998/TrainPilot-Exercise-Lab/actions/runs/47211898266) · 140/140 → 140/140 | [47212817890](https://github.com/fuloplevente1998/TrainPilot-Exercise-Lab/actions/runs/47212817890) |
| 5. Kocogás finomítása | `4bb382efdf3959f064a93b066d9a86571e2a9679` | [47213321559](https://github.com/fuloplevente1998/TrainPilot-Exercise-Lab/actions/runs/47213321559) · 1/1 → 1/1 | [47213557666](https://github.com/fuloplevente1998/TrainPilot-Exercise-Lab/actions/runs/47213557666) · 140/140 → 140/140 | [47214306144](https://github.com/fuloplevente1998/TrainPilot-Exercise-Lab/actions/runs/47214306144) |

### 4. csomag

Módosított modulok · `tp_barbell_grip.py`, `tp_benches.py`, `tp_cables.py`, `tp_kettlebell.py`, `tp_templates.py`, `tp_templates_fix.py`.

| Klip | Javítás |
|---|---|
| `kb-press` | A kettlebell az alkar külső oldalára kerül a vállnál és fej fölött is. |
| `kb-clean` | A golyó a vállhoz kerül, a fogás fordulása követi a felvételt. A fogási rés 26,4 → 15,8 mm, a kézcél eltérése 101,3 → 59,8 mm. |
| `kb-goblet-squat` | Középen tartott kettlebell, biztosabb kétkezes fogás. A kézcél eltérése 116,3 → 15,0 mm. |
| `kb-swing` | A súly a csípőhajlítás során a lábak közé lendül, majd a nyújtás viszi előre. |
| `kb-deadlift` | Kétkezes fogásból, a lábak között a talajról indul a kettlebell. |
| `barbell-floor-press` | Zárt, tükrözött rúdfogás és az alkarhoz igazított csukló. A földi támasz megmarad. |
| `bench-press` | A kéztartás követi az alkar vonalát, a két kéz zárt. |
| `incline-bench-press` | Zárt fogás a ferdepados nyomáspályán. |
| `close-grip-bench` | Zárt fogás a szűk kézszélesség megtartásával. |
| `barbell-overhead-press` | Az alkar irányát követő zárt fogás állva. A maximális kézcél-eltérés változatlanul 118,6 mm. |
| `cable-crunch` | A főkábel a kötél elágazásához, a két ág a fogott véghez kapcsolódik. |
| `cable-curl` | A kábel vége a fogott rúd közepét követi. |
| `cable-fly` | Két csigaváz, két vezetett markolat és közelítő kezek. |
| `cable-lateral-raise` | A kéz markolatot fog, a kábel a markolat szeméhez kapcsolódik. |
| `cable-pallof-press` | Mellkas magasságába került oldalcsiga és kézpálya. |
| `cable-triceps` | A két kötélvég a kézzel együtt mozog a csigától. |
| `face-pull` | A csiga az archoz húzás magasságába került. Mindkét kötélág a kézhez fut. |
| `lat-pulldown` | A főkábel a lehúzórúdhoz kapcsolódik a teljes pályán. |
| `seated-cable-row` | A főkábel az ülő evező markolatához kapcsolódik a teljes pályán. |
| `barbell-front-squat` | Az új front rack beállításoknál a rúdtengely 68, majd 82 kockán érintette a test hálóját. Az Actions 22. kockától 82 átfedő kockát jelzett az utolsó jelöltön. A 140/140-et tartó korábbi póz került az ágra. |

A teljes futások kapunkénti eredménye 140/140 a kontaktus, padló, test–eszköz átfedés, hurok, fogási rés, alátámasztási rés, megoldó-eltérés és keretezés esetén. A lebegés 41/41 alkalmazható klipen felelt meg, 99 klipnél nem alkalmazható.

A 4. csomag mind a 20 érintett klipjét és a három kontrollt vizuálisan összevetettem az alaplapokkal. A kontrollok `db-curl`, `bodyweight-squat`, `pushup`. A csigás jelenetekben külön, helyi geometriai mérés is készült a kiértékelt kábelvégekről. A kilenc klip összes kockáján a legnagyobb eltérés a horgonytól vagy a kiértékelt végponttól 0,0004 mm volt.

### 5. csomag

Módosított modulok · `tp_benches.py`, `tp_gait.py`, `tp_jumps.py`, `tp_lunge.py`, `tp_machine_finish.py`, `tp_machines.py`, `tp_templates_fix.py`, `tp_variants.py`.

| Klip | Javítás |
|---|---|
| `pendlay-row` | A tárcsák a talajon állnak az indító és a visszaengedett pózban. |
| `rdl` | A rúd hosszú karon marad, hajlítottabb térddel és hátrafelé vezetett csípővel. |
| `stiff-leg-deadlift` | Nyújtottabb térd és hosszabb csípődöntés különbözteti meg a román változattól. |
| `dip` | Felső támaszból indul, a kéz a korláton marad, a könyök hátrafelé hajlik. |
| `hanging-leg-raise` | Közel nyújtott, szimmetrikus lábak fordulnak előre a csípőből. |
| `inline-skating` | Saját négykerekű korcsolya, oldalra-hátra tolás, váltott sikló támasz. |
| `walking` | Profilközeli nézet, saroktól az előlábig gördülő támasz és laza ellenoldali karlendítés. |
| `hiking` | A sétától elkülönített lépésmagasság és karlendítés. |
| `jogging` | Rövidebb lépés és rövid, váltott repülőfázis. |
| `running` | Hosszabb lépés, kifejezettebb repülőfázis és kontrollált ellenoldali karlendítés. |
| `box-jump` | Kétlábas felugrás, mélyebb tompítás, felállás, majd külön lábakkal lelépés. |
| `lunge-jump` | Oldalibb nézet teszi láthatóvá a meglévő lábcserét és a kitörésbe érkezést. |
| `squat-jump` | Külön talajfogási és tompítási póz, folyamatosabb felállás, oldalibb kamera. |
| `jumping-jacks` | Külön repülős nyitás és zárás, hajlított térdű érkezés. |
| `plyo-pushup` | A 2. csomagban szereplő elrugaszkodás és hajlított könyökű érkezés ellenőrző klipje. |
| `preacher-curl` | A Scott-párna lejtő alja 45 mm-rel hosszabb, hogy a könyök felé is legyen támasz. |
| `hack-squat` | Mélyebb alsó szánhelyzet és oldalibb nézet. |
| `hip-abduction-machine` | A combpárnához látható fém konzollal csatlakozik a gépkar. |

Az 5. csomag 18 érintett klipjét és ugyanazt a három kontrollt hasonlítottam össze a kiinduló kontaktlapokkal. A dobozra ugrásnál látható a kétlábas érkezés és a külön lábakkal történő lelépés. A guggolásból felugrás 36. kockáján külön pózmérésben mindkét talp 267,7 mm-re volt a padlótól. A Pendlay tárcsái a kezdő- és végponti mintán a talajt érték. A kocogásnál a rövidebb támaszfázis a levegőben alacsonyabban lévő talp legnagyobb padlótávolságát 8,7-ről 18,7 mm-re emelte. A 18 klipes kontaktlap után csak a kocogás változott. A friss kocogáslapon a 95%-os mintán mindkét cipő elemelkedik, és a futó- és gyaloglópóztól eltérő lépés jól olvasható. A két utolsó teljes QA nyers összesítőjében a másik 139 klip eredménysora azonos. Az ismétlés tempója és a mozgó hurok képi folytonossága teljes videós ellenőrzésre vár.

## Elülső guggolás – lezárt javítás

A `barbell-front-squat` rúdtartását a `tp_barbell_grip.py` és a `tp_squat.py` állítja be. A két könyök előremutat, a rúd a vállöv előtt halad, az ujjak tükrözetten fogják. A guggolás alján az áll és a rúd között megmarad a hely. A teljes helyi pózmérésben a felkar a vízszinteshez képest 21,6–39,7° felfelé tartott az alapon, most 9,9–10,7°-kal lefelé tart. Az előrenyúlás 134–161 mm-ről 230–231 mm-re nőtt.

A célzott szigorú QA mind a 108 kockán átment, a rúd–test átfedés 0, a fogási rés 13,9 mm, a hurok eltérése 0,0 mm. A kézcél legnagyobb eltérése 38,0 → 15,0 mm. A teljes texturált QA 140/140 → 140/140, kieső klip nélkül. Az alap és az új kontaktlapon összevetettem az indulást, a mélypontot és a visszatérést, a `bodyweight-squat` és a `pushup` kontrolljával. A fogás felvétele az elölről nézett lapon jól elkülönül a korábbi póztól, az alkar modellje oldalra nyílik a rúdnál. A teljes QA nyers összesítőjében a másik 139 klip eredménye azonos. A mozgás ritmusát és a hurok képi folytonosságát teljes videón nem ellenőriztem. [Célzott QA](https://github.com/fuloplevente1998/TrainPilot-Exercise-Lab/actions/runs/47274525461) · [Teljes QA](https://github.com/fuloplevente1998/TrainPilot-Exercise-Lab/actions/runs/47274669679) · [Kontaktlapok](https://github.com/fuloplevente1998/TrainPilot-Exercise-Lab/actions/runs/47275159131)

## Hátra van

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

## Nyitott döntés
- `EQ_SeatHandleTube`, `EQ_CalfLeverBracket` (3. csomag új tárgyai) névválasztása a támasz-kapu miatt – felhasználói jóváhagyásra vár.
