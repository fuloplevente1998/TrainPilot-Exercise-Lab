# Texturált karakter – források és licencek

Csak CC0 (MakeHuman) és saját készítésű anyag. Tiltott: NC/ND/CC-BY-SA, YouTube/MuscleWiki, ismeretlen eredetű kép.

## A repóban lévő képek (becsomagolva a `../character-textured.blend`-be is)

| fájl | forrás (MakeHuman system assets) | forrás sha256 | feldolgozás | licenc |
|---|---|---|---|---|
| `skin_albedo.jpg` (1024², 113 602 B, sha256 `14f021de8ac8a1948a4db5052f1a4c72dabbdfaed788f8e0be9253d3c7773acb`) | `skins/young_caucasian_male/young_lightskinned_male_diffuse.png` | `862a26e335e958b70534cb5f0d7c47ef30ab148a56c42b3e9da969cf76f12963` | `scripts/prep_textures.py`: 2048→1024 LANCZOS, Gauss 0,6 px, átlagszín (lineáris) a régi TP_Skin színére (0.42, 0.25, 0.17); a „PUBLICDOMAIN MAKEHUMAN.ORG” jelzés (UV-n kívül) kitakarva | CC0 1.0 |
| `hair_short02_albedo.png` (1024² RGBA, 903 307 B, sha256 `ab9d350debda747473bbbc6648d6dfc336168bfa84c4e29f55e8e748076878ce`) | `hair/short02/short02_diffuse.png` | `47fe33831a3929567c733356dd66243116e05df2ace1f884ddca0080b728229f` | 2048→1024 LANCZOS, sötétbarnára hangolva (lineáris átlag 0.040/0.027/0.018), alfa változatlan (renderben bináris 0,5-küszöb) | CC0 1.0 |

## Csak a karakterfájl építéséhez használt hálók (nem kerültek a repóba külön fájlként)

| forrás | használat | licenc |
|---|---|---|
| MakeHuman `makehuman/data/3dobjs/base.obj`, `targets/macrodetails/universal-male-young-{average,max}muscle-averageweight.target`, `rigs/default_weights.mhw` (commit `a8bc2d54`, hash-ek: `../assets-lock.json`) | TP_Body UV-térkép (vt), morfolt csúcsok a proxy-illesztéshez, haj-súlyok | CC0 1.0 |
| system assets `hair/short02/short02.{obj,mhclo}` | TP_HairMesh háló + illesztés | CC0 1.0 |
| system assets `clothes/shoes06/shoes06.{obj,mhclo,mhw}` | TP_ShoesMesh háló, illesztés, súlyok, `delete_verts` (a cipő alatti lábfej elrejtése anyaggal) | CC0 1.0 |

A shoes06 gyári diffúz textúrája (márkajel-szerű csíkok) **nincs** használva; a cipő, zokni, póló, nadrág, szem és a
ruhahatárok saját procedurális Cycles-csomópontok (`scripts/tp_texture_character.py`).

System assets csomag: `makehuman_system_assets_cc0.zip`, sha256 `b542127a8e25547c7c29c19f2d1d2adb9a664c80396ecd694095dbc8028a0107`;
a csomag `packs/makehuman_system_assets.json` minden itt használt elemnél `"license": "CC0"`, a fájlfejlécek:
„This asset was explicitly released as CC0 in september 2020” (Data Collection AB, Joel Palmius, Jonas Hauquier).

A korábbi, félbemaradt kísérlet ambientCG-szövettextúrái (Fabric030/070, Rubber004) **nem** kerültek be: nem a
megengedett forráslistán vannak, és 784×576-on a finom szövetminta pixel alatti (16 mintán villogna).

## Karakter

Szintetikus, nem valós személyről mintázott (MakeHuman makró-karakter, általános bőrtextúra). Hozzájárulás nem szükséges.
