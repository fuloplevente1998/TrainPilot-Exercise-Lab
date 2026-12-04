# #494 · Öt gyakorlatvideó AI-próbája

A próba adatai a [pilot-inputs.json](pilot-inputs.json) fájlban vannak. A 140 gyári ID és a [mozgásreferencia-leltár](../468/video/exercise-video-plan.tsv) 140 sora egyezik. Az első sorozat öt klipre korlátozódik, és az eredmény teljes ciklusos ellenőrzése után bővíthető.

## Generálási bemenet

A `db-curl.webp` a közös arckarakter, testalkat és öltözék referenciája. Az öt gyakorlat képe azonosítja a gyakorlatot és a megjelenést. A képek sötét stúdióját ne vedd át. A fekvenyomás képén a rúd helyzete a biztosítóállványhoz képest bizonytalan, ezért csak az öltözék és a karakter referenciája. A bird dog mozdulatában külön ellenőrizd az ellenoldali végtagokat. A mozgás referenciája a saját Blender-jelenet. A letöltött [kontaktlapokon](https://github.com/fuloplevente1998/TrainPilot-Exercise-Lab/actions/runs/47409935370) ellenőrizhetők a támaszok és a fázisok. A külső linkek ellenőrzési támpontok, AI-bemeneti joguk nincs igazolva.

### Közös prompt

> Create a realistic, silent exercise demonstration with the same adult instructor as the supplied TrainPilot identity reference: same face, haircut, build, fitted teal T-shirt, dark shorts and light trainers. Use a matte warm off-white studio with a continuous floor and soft even light. Use a locked-off, eye-neutral lens in a three-quarter side view. Frame the whole athlete, all contact points, and the complete equipment path. Keep fixed framing, lighting, body proportions and clothing across every frame. Give hips, hands and feet anatomically coherent motion. No cuts, zoom, camera motion, captions, logos, sound, morphing or extra people. Begin and end on the same exercise phase and posture with continuous speed across the loop boundary. Follow the specific motion below.

Ha a szolgáltató több képet elfogad, a közös arcreferencia csak az identitást, a gyakorlatspecifikus kontroll pedig csak a mozdulatot és az eszközt vezérelje. Első képkockát kérő modellhez először olyan saját indítóképet kell választani, amelynek a testhelyzete és törtfehér háttere is helyes. Az alábbi mozgásleírások a generálás közös promptját egészítik ki.

| ID | Mozgás a promptban | Közeliben ellenőrizendő |
| --- | --- | --- |
| `bench-press` | Flat bench, steel barbell and safety rack. Begin with the working bar clear of its hooks, above the chest, both feet planted. Lower the bar toward the lower chest under control and press back to the same working position. No racking during the repetition. | Öt ujj kézenként, zárt fogás és a hüvelykujj körbezárása. A fogásszélesség, csukló, pad, talpak és tárcsák a teljes pályán stabilak. |
| `cable-curl` | Standing low-pulley biceps curl with a short straight handle and supinated hands. From near-straight elbows, bend both elbows without moving the upper arms or swaying the torso, then return slowly. The taut cable stays attached from the fixed low pulley to the handle. | Mindkét kéz ugyanazt a fogantyút tartja. Látszik a kábel, a csiga és a folytonos, feszes kapcsolat. |
| `bird-dog` | Begin on both palms and both knees. Extend left arm forward and right leg backward, return to all fours, then extend right arm and left leg and return again. Keep the pelvis level and the supporting palm and knee planted during each half-cycle. | A kar és a nyújtott láb ellenoldali. A támasztenyér lapos, az ellenoldali térd végig a padlón marad. A két oldal között látható a négykézláb középhelyzet. |
| `bulgarian-split-squat` | Rear-foot-elevated split squat, one dumbbell held at each side. Front foot stays flat, rear instep stays on the bench, hips descend under control and rise to the same start stance. One side in the clip; no side switch. Show the bench, front foot and both knees clearly. | A hátsó lábfej a padon, az elülső talp a padlón marad. A hátsó térd a mélyponton érdemben hajlik. A két súlyzó külön marad. |
| `pushup` | Standard floor push-up on both palms and toes. Start in a straight high plank, lower chest and hips together, then press to the same plank. Keep hand width and foot placement fixed. | Mindkét tenyér és lábujjtámasz végig érintkezik a talajjal. A törzs nem esik be, a tenyér nem fordul vagy úszik. |

## Leadás és ellenőrzés

Néma H.264 MP4, 24 fps CFR, yuv420p, kiindulásként 784 × 576. A poszter a jóváhagyott klip egy azonosított képkockája. A bird dog klip hosszát a két teljes oldalhoz kell igazítani. A hurokhatárt legalább három egymás utáni ismétlésben nézd meg. A végleges klipet teljes időtartamban ellenőrizd, a fogást és támaszt külön nagyításban.

A [Q1–Q7](../468/video/CLAUDE-EXECUTION.md) ellenőrzésben rögzítsd a változatot és forrást, a támaszokat, a biomechanikát, az eszköz és kéz alakját, az időbeli folytonosságot, az identitást és a technikai exportot. A Blender-kontaktlap vizuális támpont. Az új videók minősítéséhez az új fájlt kell végignézni.

A leadási mappában `manifest.json`, `videos/<exercise_id>.mp4` és `posters/<exercise_id>.webp` legyen. A manifest mintasora a [kimeneti sémában](OUTPUT.md) van. A gépi ellenőrzéshez futtasd `python3 tools/verify_ai_video_pack.py <csomag-mappa> --pilot` az öt próbafájlpárra, majd `--pilot` nélkül a teljes készletre.

## Állapot

A hat saját állókép SHA-256 értéke egyezik a Native AI Studio manifestjével. Ellenőriztük az öt gyakorlat saját Blender-kontaktlapjait és a pilot pontos katalógus-ID-it. Az issue-ban megadott videóplugin ebben a Codex-munkamenetben nem volt elérhető. Új AI-videó, végleges poszter és videós Q1–Q7 eredmény még nincs.
