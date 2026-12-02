# Közös sportoló – pilot karakter (TP_Athlete)

- **Forrás:** MakeHuman CC0 alapháló, `default` csontváz (163 csont) és súlyok, commit `a8bc2d54`; makró: fiatal férfi, 45% átlagos + 55% maximális izom, átlagos súly; 1,80 m-re skálázva. Építő: `scripts/tp_character.py` (determinisztikus, ugyanabból a bemenetből bitre azonos jelenetet ad).
- **Megjelenés:** egyszínű sötét petrol póló és sötétszürke rövidnadrág, szürke cipő, rövid sötét haj, márkajel és felirat nélkül; procedurális anyagok, külső textúra nincs. QA-nézetek: `character-front.png`, `character-3q.png`, `character-profile.png`.
- **Rig:** `athlete` gyűjtemény; kar: 4 csontos IK (`lowerarm02` → csukló a fogantyún), csukló forgatása célponthoz (semleges fogás); láb: 4 csontos IK a padlón fix bokacélponthoz, talp forgatása a célponthoz; pólusszög a nyugalmi pózból számolva (térd előre, könyök hátra). Ujjak: rögzített fogási hajlítás.
- **Korlát (nyitott):** stilizált, nem fotószerű (nincs bőrtextúra, valódi haj, ruhaszimuláció, arcrészletek). A §5 szerint ez **nem végleges látvány**; a mozgás- és geometriakapukhoz megfelel, a Q2 (azonos fotószerű edző) végleges döntéséhez jogtiszta fotószerű karakter kell (lásd pilot-report.md, nyitott döntés).
- **Hozzájárulás:** nem szükséges, szintetikus karakter, nem valós személyről mintázva.

## Texturált változat (`character-textured.blend`)

- **Építő:** `scripts/tp_texture_character.py` (az alap `character.blend`-ből, sha256 6630a6c9…), képek: `scripts/prep_textures.py`; források, licencek: `textures/SOURCES.md` (csak MakeHuman CC0 + saját procedurális csomópont).
- **Változatlan:** TP_Athlete (163 csont), TP_Body/TP_Eyes csúcsai, lapjai, vertex-csoportjai, módosítói, anyagnevei és -indexei (építéskor ellenőrizve) → a QA-geometria azonos.
- **Új:** TP_Body UV + rest-attribútumok; a ruhahatár pixelenként (egyenes szegély, ugyanaz a petrol póló / sötétszürke nadrág); MH bőr-albedó (a régi bőrtónusra hangolva); `TP_Attire` gyűjtemény: TP_HairMesh (MH short02), TP_ShoesMesh (MH shoes06 háló, saját szürke/fehér talpú anyag, rövid fehér zokni); procedurális szem.
- **16 minta:** nincs pixel alatti minta, az alfa bináris küszöb (nincs sztochasztikus áttetszőség), bőr-SSS Christensen-Burley; OIDN albedó+normál előszűrővel (Blender alapértéke).
- **Workflow:** `character: textured` bemenet (strict-compare, contact-sheets, render-final), alap: `base`.
