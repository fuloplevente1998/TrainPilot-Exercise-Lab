# AI-videócsomag · leadási manifest

A minta mezői. A példában szereplő üres mezőket a tényleges kimenet és ellenőrzés adataival kell kitölteni.

```json
{
  "exercises": [
    {
      "exercise_id": "bench-press",
      "reference_url": "https://www.youtube.com/watch?v=rT7DgCr-3pg",
      "reference_rights": "link_only_ai_use_not_cleared",
      "generation_inputs": [
        {
          "source": "",
          "sha256": "",
          "rights_evidence": ""
        }
      ],
      "generation_model": "",
      "video_sha256": "",
      "poster_sha256": "",
      "review": {
        "full_clip": false,
        "grip_and_support_closeup": false,
        "loop_boundary": false,
        "equipment_and_identity": false,
        "result": "pending"
      }
    }
  ]
}
```

A generálás tényleges bemeneteinek forrása és jogbizonyítéka külön mező. A mozgásreferencia URL-je lehet külső lejátszó, amelynek az AI-felhasználási joga nincs igazolva. Csak a ténylegesen végignézett és ellenőrzött klip kapjon `pass` eredményt és `true` értékeket. Az ellenőrző eszköz a manifest és a médiafájlok egyezését és dekódolhatóságát igazolja. A mozdulat minősítése az emberi ellenőrzés feladata.
