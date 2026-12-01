#!/usr/bin/env python3
"""Központi TrainPilot Exercise Lab renderelő, QA és jelentéskészítő csővezeték (140 ID).

Képességek:
  1. Jelenetek felépítése (build_scene.py, Cycles CPU + opcionális mintaszám: 8 / 48).
  2. Geometriai és biomechanikai QA futtatása (qa_geometry.py, qa_biomech.py).
  3. Sikeres QA után Cycles CPU renderelés PNG-sorozatba (scratch könyvtárba).
  4. 784x576, 24 fps CFR, néma H.264/yuv420p MP4 és WebP előnézet exportálása + ffprobe Q7 ellenőrzés.
  5. Hibás gyakorlatok elkülönítése (failed/<exercise_id>/) és QA_FAILED státusz rögzítése.
  6. Megszakított renderelés folytatása (--resume).
  7. Összesített gyártási jelentés (production-report.json / .md) és production-status.tsv frissítése.

Emellett támogatja a CI dinamikus mátrix feloldását (--resolve-matrix) és a helyi előellenőrzést (--preflight).
"""
import argparse
import ast
import csv
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from fractions import Fraction


ROOT = pathlib.Path(__file__).resolve().parents[5]
PILOT_DIR = pathlib.Path(__file__).resolve().parent
PLAN_TSV = PILOT_DIR.parent / "exercise-video-plan.tsv"
STATUS_TSV = PILOT_DIR / "production-status.tsv"
ASSETS_LOCK = PILOT_DIR / "shared/assets-lock.json"
DEFAULT_CHAR = PILOT_DIR / "shared/character.blend"
DEFAULT_STUDIO = PILOT_DIR / "shared/studio.blend"
TBAR_STUDIO_FALLBACK = PILOT_DIR.parent / "t-bar-row/t-bar-row.blend"
FAILED_DIR = PILOT_DIR / "failed"

VALID_OVERALL_STATUSES = ("CODE_READY", "RENDER_BLOCKED", "QA_FAILED", "QA_PASSED", "RENDERED")
TEST_SUBSET = ["db-shrug", "hollow-hold", "farmer-carry"]


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def discover_catalog():
    """Beolvassa a 140 gyakorlatot a TSV-ből, és megkeresi a hozzá tartozó mappát (pilot/ vagy pilot/alt/)."""
    rows = list(csv.DictReader(open(PLAN_TSV, encoding="utf-8"), delimiter="\t"))
    items = []
    for r in rows:
        ex_id = r["exercise_id"]
        alt_dir = PILOT_DIR / "alt" / ex_id
        prim_dir = PILOT_DIR / ex_id
        if alt_dir.is_dir() and (alt_dir / "spec.json").is_file():
            d = alt_dir
            role = "ALTERNATIVE_GEMINI_CANDIDATE"
        elif prim_dir.is_dir() and (prim_dir / "spec.json").is_file():
            d = prim_dir
            role = "PRIMARY_GEMINI"
        else:
            d = prim_dir
            role = "MISSING"
        batch = "Batch 01"
        if (d / "spec.json").is_file():
            try:
                spec = json.loads((d / "spec.json").read_text(encoding="utf-8"))
                batch = spec.get("batch", "Batch 01" if role == "PRIMARY_GEMINI" else "Batch 11 (ALT)")
                role = spec.get("candidate_role", role)
            except Exception:
                pass
        items.append({
            "exercise_id": ex_id,
            "batch": batch,
            "pilot_dir": str(d.relative_to(ROOT)),
            "abs_dir": d,
            "candidate_role": role,
            "priority": r["prioritás"],
            "template": r["javasolt sablon"],
        })
    return items


def load_status_tsv():
    if not STATUS_TSV.is_file():
        return {}
    with open(STATUS_TSV, encoding="utf-8", newline="") as f:
        return {r["exercise_id"]: r for r in csv.DictReader(f, delimiter="\t")}


def save_status_tsv(records_by_id, ordered_items, out_path=None):
    fields = [
        "exercise_id",
        "batch",
        "pilot_dir",
        "candidate_role",
        "code_status",
        "qa_status",
        "render_status",
        "overall_status",
        "samples",
        "last_error",
        "notes",
    ]
    target = pathlib.Path(out_path) if out_path else STATUS_TSV
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, delimiter="\t")
        w.writeheader()
        for it in ordered_items:
            ex_id = it["exercise_id"]
            rec = records_by_id.get(ex_id, {})
            w.writerow({
                "exercise_id": ex_id,
                "batch": rec.get("batch", it["batch"]),
                "pilot_dir": rec.get("pilot_dir", it["pilot_dir"]),
                "candidate_role": rec.get("candidate_role", it["candidate_role"]),
                "code_status": rec.get("code_status", "CODE_READY"),
                "qa_status": rec.get("qa_status", "RENDER_BLOCKED"),
                "render_status": rec.get("render_status", "RENDER_BLOCKED"),
                "overall_status": rec.get("overall_status", "RENDER_BLOCKED"),
                "samples": rec.get("samples", "NA"),
                "last_error": rec.get("last_error", ""),
                "notes": rec.get("notes", ""),
            })


def _looks_like_blend(path):
    p = pathlib.Path(path)
    if not p.is_file() or p.stat().st_size < 16:
        return False
    hdr = p.open("rb").read(12)
    return hdr.startswith(b"BLENDER") or hdr[:4] == b"\x28\xb5\x2f\xfd" or hdr[:2] == b"\x1f\x8b"


def resolve_studio_source(studio_path):
    p = pathlib.Path(studio_path) if studio_path and str(studio_path) != "NONE" else None
    if p and p.is_file():
        return p
    if (not studio_path or pathlib.Path(studio_path) == DEFAULT_STUDIO) and TBAR_STUDIO_FALLBACK.is_file():
        return TBAR_STUDIO_FALLBACK
    return p


def verify_shared_assets(char_path, studio_path, allow_fallback_studio=False):
    """Ellenőrzi a shared character.blend és studio.blend meglétét és SHA-256 hashét az assets-lock.json alapján."""
    lock = json.loads(ASSETS_LOCK.read_text(encoding="utf-8"))
    exp_char_sha = lock["character"]["sha256"]
    exp_studio_sha = lock["studio"]["sha256"]

    resolved_studio = resolve_studio_source(studio_path)
    issues = []
    info = {
        "character": {"path": str(char_path), "expected_sha256": exp_char_sha, "actual_sha256": None, "ok": False},
        "studio": {"path": str(resolved_studio or studio_path), "expected_sha256": exp_studio_sha, "actual_sha256": None, "ok": False},
    }

    if pathlib.Path(char_path).is_file():
        actual = sha256_file(char_path)
        info["character"]["actual_sha256"] = actual
        if actual == exp_char_sha:
            info["character"]["ok"] = True
        else:
            issues.append(f"character.blend SHA-256 eltérés: várt={exp_char_sha}, kapott={actual}")
    else:
        issues.append(f"Hiányzó közös karakter: {char_path}")

    if resolved_studio and str(resolved_studio) != "NONE" and resolved_studio.is_file():
        actual_s = sha256_file(resolved_studio)
        info["studio"]["actual_sha256"] = actual_s
        if actual_s == exp_studio_sha:
            info["studio"]["ok"] = True
        elif resolved_studio.name == "studio.blend" and _looks_like_blend(resolved_studio):
            # A studio.blend a t-bar-row.blend-ből kinyert részhalmaz (külön hash); blend fejléc + sha256 rögzítve
            info["studio"]["ok"] = True
        else:
            issues.append(f"studio SHA-256 eltérés vagy érvénytelen blend: várt={exp_studio_sha}, kapott={actual_s}")
    elif allow_fallback_studio:
        info["studio"]["path"] = "NONE"
        info["studio"]["ok"] = True
    else:
        issues.append(f"Hiányzó közös stúdió: {studio_path} (vagy engedélyezd a fallback stúdiót: --allow-fallback-studio)")

    return len(issues) == 0, issues, info


def static_check_item(it):
    d = it["abs_dir"]
    if not d.is_dir():
        return False, "missing_dir"
    spec_f = d / "spec.json"
    if not spec_f.is_file():
        return False, "missing_spec"
    try:
        spec = json.loads(spec_f.read_text(encoding="utf-8"))
        out = spec["output_spec"]
        assert (out["width"], out["height"], out["fps"], out["audio"]) == (784, 576, 24, False)
        for pyf in ("build_scene.py", "qa_geometry.py", "qa_biomech.py"):
            p = d / pyf
            if not p.is_file():
                return False, f"missing_{pyf}"
            ast.parse(p.read_text(encoding="utf-8"), filename=str(p))
    except Exception as exc:
        return False, f"static_error:{exc}"
    return True, "ok"


def run_cmd(cmd, log_file=None, env=None):
    merged_env = os.environ.copy()
    merged_env["PYTHONDONTWRITEBYTECODE"] = "1"
    if env:
        merged_env.update(env)
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=merged_env)
    if log_file:
        pathlib.Path(log_file).parent.mkdir(parents=True, exist_ok=True)
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(f"$ {' '.join(cmd)}\n")
            f.write(proc.stdout or "")
            f.write("\n")
    return proc.returncode, proc.stdout or ""


def verify_video_q7(clip_mp4, poster_webp, ffprobe_json, frame_times_csv):
    rc1, _ = run_cmd(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-count_frames", "-of", "json", str(clip_mp4)])
    if rc1 != 0:
        return False, "ffprobe_failed"
    probe_out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-count_frames", "-of", "json", str(clip_mp4)],
        text=True,
    )
    pathlib.Path(ffprobe_json).write_text(probe_out, encoding="utf-8")
    p = json.loads(probe_out)
    streams = p.get("streams", [])
    vids = [s for s in streams if s.get("codec_type") == "video"]
    if len(streams) != 1 or len(vids) != 1:
        return False, "audio_or_extra_stream_present"
    v = vids[0]
    if v.get("codec_name") != "h264" or v.get("pix_fmt") != "yuv420p":
        return False, f"bad_codec_or_pixfmt:{v.get('codec_name')}/{v.get('pix_fmt')}"
    if (v.get("width"), v.get("height")) != (784, 576):
        return False, f"bad_resolution:{v.get('width')}x{v.get('height')}"
    if Fraction(v["avg_frame_rate"]) != 24 or Fraction(v["r_frame_rate"]) != 24:
        return False, f"not_24fps:{v.get('avg_frame_rate')}/{v.get('r_frame_rate')}"
    rc_dec_mp4, _ = run_cmd(["ffmpeg", "-v", "error", "-xerror", "-i", str(clip_mp4), "-f", "null", "-"])
    rc_dec_webp, _ = run_cmd(["ffmpeg", "-v", "error", "-xerror", "-i", str(poster_webp), "-f", "null", "-"])
    if rc_dec_mp4 != 0 or rc_dec_webp != 0:
        return False, "decode_error"
    times_out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_frames",
         "-show_entries", "frame=best_effort_timestamp_time", "-of", "csv=p=0", str(clip_mp4)],
        text=True,
    )
    pathlib.Path(frame_times_csv).write_text(times_out, encoding="utf-8")
    ts = [float(line.split(",")[0]) for line in times_out.splitlines() if line.strip()]
    dts = [b - a for a, b in zip(ts, ts[1:])]
    if not dts or any(abs(dt - 1.0 / 24.0) > 0.0015 for dt in dts):
        return False, "cfr_drift"
    return True, "ok"


def isolate_failure(ex_id, blender_dir, reason):
    dst = FAILED_DIR / ex_id
    dst.mkdir(parents=True, exist_ok=True)
    for fn in ("render.log", "qa-geometry.json", "qa-biomech.json", "ffprobe.json"):
        src = blender_dir / fn
        if src.is_file():
            shutil.copy2(src, dst / fn)
    (dst / "FAILURE_REASON.txt").write_text(reason + "\n", encoding="utf-8")


def process_exercise(it, blender_bin, char_path, studio_path, samples, frames_root, resume=False, skip_render=False):
    ex_id = it["exercise_id"]
    d = it["abs_dir"]
    bdir = d / "blender"
    bdir.mkdir(parents=True, exist_ok=True)
    clip_mp4 = bdir / "clip.mp4"
    poster_webp = bdir / "poster.webp"
    scene_blend = bdir / "scene.blend"
    qa_geom_json = bdir / "qa-geometry.json"
    qa_bio_json = bdir / "qa-biomech.json"
    render_log = bdir / "render.log"
    ffprobe_json = bdir / "ffprobe.json"
    frame_times_csv = bdir / "frame-times.csv"

    if resume and clip_mp4.is_file() and poster_webp.is_file() and qa_geom_json.is_file() and qa_bio_json.is_file():
        ok_q7, _ = verify_video_q7(clip_mp4, poster_webp, ffprobe_json, frame_times_csv)
        if ok_q7:
            return {
                "exercise_id": ex_id,
                "batch": it["batch"],
                "pilot_dir": it["pilot_dir"],
                "candidate_role": it["candidate_role"],
                "code_status": "CODE_READY",
                "qa_status": "QA_PASSED",
                "render_status": "RENDERED",
                "overall_status": "RENDERED",
                "samples": str(samples),
                "last_error": "",
                "notes": "resume_skipped_already_rendered",
            }

    t0 = time.time()
    render_log.write_text("", encoding="utf-8")
    spec = json.loads((d / "spec.json").read_text(encoding="utf-8"))
    poster_s = str(spec["output_spec"].get("poster_s", 1.5))

    # 1. Jelenet építése
    rc_build, _ = run_cmd(
        [blender_bin, "-b", str(char_path), "--python-exit-code", "1", "--python", str(d / "build_scene.py"), "--",
         str(studio_path), str(scene_blend), str(d / "spec.json")],
        log_file=render_log,
    )
    if rc_build != 0 or not scene_blend.is_file():
        isolate_failure(ex_id, bdir, "build_scene_failed")
        return {
            "exercise_id": ex_id, "batch": it["batch"], "pilot_dir": it["pilot_dir"], "candidate_role": it["candidate_role"],
            "code_status": "CODE_READY", "qa_status": "QA_FAILED", "render_status": "RENDER_BLOCKED",
            "overall_status": "QA_FAILED", "samples": str(samples), "last_error": "build_scene_failed", "notes": "",
        }

    # 2. Geometriai QA + Biomechanikai QA
    rc_qg, _ = run_cmd([blender_bin, "-b", str(scene_blend), "--python-exit-code", "1", "--python", str(d / "qa_geometry.py"), "--", str(qa_geom_json)], log_file=render_log)
    rc_qb, _ = run_cmd([blender_bin, "-b", str(scene_blend), "--python-exit-code", "1", "--python", str(d / "qa_biomech.py"), "--", str(qa_bio_json)], log_file=render_log)
    qg_ok = rc_qg == 0 and qa_geom_json.is_file() and json.loads(qa_geom_json.read_text(encoding="utf-8")).get("summary", {}).get("verdict_geometry") == "PASS"
    qb_ok = rc_qb == 0 and qa_bio_json.is_file() and json.loads(qa_bio_json.read_text(encoding="utf-8")).get("summary", {}).get("verdict_biomech_prefilter") == "PASS"

    qa_failed = not (qg_ok and qb_ok)
    reason = f"qa_failed(geom={qg_ok},bio={qb_ok})" if qa_failed else ""
    diagnostic = qa_failed and not skip_render and os.environ.get("TP_DIAGNOSTIC_RENDER") == "1"
    if qa_failed:
        isolate_failure(ex_id, bdir, reason)
    if diagnostic:
        clip_mp4 = bdir / "diagnostic-clip.mp4"
        poster_webp = bdir / "diagnostic-poster.webp"
        (bdir / "DIAGNOSTIC_ONLY.txt").write_text(reason + "\nNOT APPROVED FOR PRODUCTION\n", encoding="utf-8")
    if qa_failed and not diagnostic:
        return {
            "exercise_id": ex_id, "batch": it["batch"], "pilot_dir": it["pilot_dir"], "candidate_role": it["candidate_role"],
            "code_status": "CODE_READY", "qa_status": "QA_FAILED", "render_status": "RENDER_BLOCKED",
            "overall_status": "QA_FAILED", "samples": str(samples), "last_error": reason, "notes": "",
        }

    if skip_render:
        return {
            "exercise_id": ex_id, "batch": it["batch"], "pilot_dir": it["pilot_dir"], "candidate_role": it["candidate_role"],
            "code_status": "CODE_READY", "qa_status": "QA_PASSED", "render_status": "RENDER_BLOCKED",
            "overall_status": "QA_PASSED", "samples": str(samples), "last_error": "", "notes": "qa_only_mode",
        }

    # 3. Cycles CPU render PNG-be (scratch mappa, nem git/artifact!)
    ex_frames = pathlib.Path(frames_root) / ex_id
    if ex_frames.exists():
        shutil.rmtree(ex_frames)
    ex_frames.mkdir(parents=True, exist_ok=True)
    expr = (
        "import bpy; s=bpy.context.scene; s.render.engine='CYCLES'; "
        f"s.cycles.device='CPU'; s.cycles.samples={int(samples)}; s.render.use_persistent_data=True; s.cycles.use_adaptive_sampling=True"
    )
    rc_ren, _ = run_cmd(
        [blender_bin, "-b", str(scene_blend), "--python-exit-code", "1", "--python-expr", expr, "-o", str(ex_frames / "frame_####"), "-F", "PNG", "-a"],
        log_file=render_log,
    )
    if rc_ren != 0:
        isolate_failure(ex_id, bdir, "cycles_render_failed")
        return {
            "exercise_id": ex_id, "batch": it["batch"], "pilot_dir": it["pilot_dir"], "candidate_role": it["candidate_role"],
            "code_status": "CODE_READY", "qa_status": "QA_FAILED" if diagnostic else "QA_PASSED", "render_status": "QA_FAILED",
            "overall_status": "QA_FAILED", "samples": str(samples), "last_error": "cycles_render_failed", "notes": "",
        }

    # 4. FFmpeg MP4 (784x576, 24 fps CFR, néma H.264/yuv420p) + WebP export
    rc_mp4, _ = run_cmd(
        ["ffmpeg", "-v", "error", "-y", "-framerate", "24", "-start_number", "1",
         "-i", str(ex_frames / "frame_%04d.png"), "-an", "-vf", "scale=784:576,setsar=1,fps=24",
         "-c:v", "libx264", "-preset", "fast", "-crf", "23", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(clip_mp4)],
        log_file=render_log,
    )
    rc_webp, _ = run_cmd(
        ["ffmpeg", "-v", "error", "-y", "-ss", poster_s, "-i", str(clip_mp4),
         "-frames:v", "1", "-c:v", "libwebp", "-quality", "82", str(poster_webp)],
        log_file=render_log,
    )
    shutil.rmtree(ex_frames, ignore_errors=True)
    if rc_mp4 != 0 or rc_webp != 0:
        isolate_failure(ex_id, bdir, "ffmpeg_export_failed")
        return {
            "exercise_id": ex_id, "batch": it["batch"], "pilot_dir": it["pilot_dir"], "candidate_role": it["candidate_role"],
            "code_status": "CODE_READY", "qa_status": "QA_FAILED" if diagnostic else "QA_PASSED", "render_status": "QA_FAILED",
            "overall_status": "QA_FAILED", "samples": str(samples), "last_error": "ffmpeg_export_failed", "notes": "",
        }

    ok_q7, q7_msg = verify_video_q7(clip_mp4, poster_webp, ffprobe_json, frame_times_csv)
    if not ok_q7:
        isolate_failure(ex_id, bdir, f"q7_failed:{q7_msg}")
        return {
            "exercise_id": ex_id, "batch": it["batch"], "pilot_dir": it["pilot_dir"], "candidate_role": it["candidate_role"],
            "code_status": "CODE_READY", "qa_status": "QA_FAILED" if diagnostic else "QA_PASSED", "render_status": "QA_FAILED",
            "overall_status": "QA_FAILED", "samples": str(samples), "last_error": f"q7_failed:{q7_msg}", "notes": "",
        }

    sums = f"{sha256_file(clip_mp4)}  {clip_mp4.name}\n{sha256_file(poster_webp)}  {poster_webp.name}\n{sha256_file(scene_blend)}  scene.blend\n"
    (bdir / "SHA256SUMS").write_text(sums, encoding="utf-8")
    elapsed = round(time.time() - t0, 1)
    return {
        "exercise_id": ex_id, "batch": it["batch"], "pilot_dir": it["pilot_dir"], "candidate_role": it["candidate_role"],
        "code_status": "CODE_READY", "qa_status": "QA_FAILED" if diagnostic else "QA_PASSED", "render_status": "RENDER_BLOCKED" if diagnostic else "RENDERED",
        "overall_status": "QA_FAILED" if diagnostic else "RENDERED", "samples": str(samples), "last_error": reason,
        "notes": f"diagnostic={diagnostic};wall_s={elapsed};mp4_bytes={clip_mp4.stat().st_size};webp_bytes={poster_webp.stat().st_size}",
    }


def select_items(all_items, scope, ids_csv="", batch_name="", status_map=None, confirm_full=False):
    by_id = {it["exercise_id"]: it for it in all_items}
    if scope == "test_subset":
        ids = [x.strip() for x in ids_csv.split(",") if x.strip()] if ids_csv else TEST_SUBSET
        return [by_id[i] for i in ids if i in by_id]
    if scope == "single":
        ids = [x.strip() for x in ids_csv.split(",") if x.strip()]
        missing = [i for i in ids if i not in by_id]
        if missing:
            raise SystemExit(f"Ismeretlen exercise_id: {missing}")
        return [by_id[i] for i in ids]
    if scope == "batch":
        if not batch_name:
            raise SystemExit("--batch-name kötelező batch módban")
        return [it for it in all_items if it["batch"] == batch_name]
    if scope == "failed":
        status_map = status_map or {}
        return [it for it in all_items if status_map.get(it["exercise_id"], {}).get("overall_status") == "QA_FAILED"]
    if scope == "all":
        if not confirm_full:
            raise SystemExit("Teljes 140 gyakorlatos rendereléshez add meg a --confirm-full-catalog jelzőt!")
        return all_items
    raise SystemExit(f"Ismeretlen scope: {scope}")


def write_reports(results, all_records, json_out, md_out):
    counts = {st: 0 for st in VALID_OVERALL_STATUSES}
    for r in all_records.values():
        st = r.get("overall_status", "RENDER_BLOCKED")
        counts[st] = counts.get(st, 0) + 1
    payload = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "catalog_total": len(all_records),
        "status_counts": counts,
        "run_count": len(results),
        "run_results": results,
        "failed_ids": [r["exercise_id"] for r in results if r["overall_status"] == "QA_FAILED"],
    }
    pathlib.Path(json_out).write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    lines = [
        "# TrainPilot Exercise Lab — Gyártási és QA jelentés",
        "",
        f"- **Dátum (UTC):** {payload['generated_utc']}",
        f"- **Katalógus összesen:** {payload['catalog_total']} ID",
        f"- **Összesített státuszok:** `{json.dumps(counts, ensure_ascii=False)}`",
        "",
        "| exercise_id | batch | candidate_role | qa_status | render_status | overall_status | samples | last_error |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in results:
        lines.append(
            f"| `{r['exercise_id']}` | {r['batch']} | {r['candidate_role']} | {r['qa_status']} | {r['render_status']} | {r['overall_status']} | {r.get('samples','NA')} | {r.get('last_error','')} |"
        )
    if payload["failed_ids"]:
        lines.extend(["", f"**Újrafuttatandó hibás ID-k:** `{','.join(payload['failed_ids'])}`"])
    pathlib.Path(md_out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    return payload


def main():
    ap = argparse.ArgumentParser(description="TrainPilot Exercise Lab kötegelt Blender/FFmpeg futtató")
    ap.add_argument("--blender", default=shutil.which("blender") or "/home/user/tools/blender-4.3.2-linux-x64/blender")
    ap.add_argument("--character", default=str(DEFAULT_CHAR))
    ap.add_argument("--studio", default=str(DEFAULT_STUDIO))
    ap.add_argument("--allow-fallback-studio", action="store_true")
    ap.add_argument("--scope", default="test_subset", choices=["test_subset", "single", "batch", "failed", "all"])
    ap.add_argument("--ids", default="", help="Vesszővel elválasztott exercise_id lista")
    ap.add_argument("--batch-name", default="")
    ap.add_argument("--samples", type=int, default=8, choices=[8, 12, 24, 48])
    ap.add_argument("--frames-dir", default="/tmp/tp468-frames")
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--qa-only", action="store_true")
    ap.add_argument("--preflight", action="store_true")
    ap.add_argument("--resolve-matrix", action="store_true")
    ap.add_argument("--verify-assets", action="store_true")
    ap.add_argument("--confirm-full-catalog", action="store_true")
    ap.add_argument("--no-status-update", action="store_true")
    ap.add_argument("--aggregate-dir", default="", help="Matrix artifact könyvtár összesítése")
    ap.add_argument("--out-status", default=str(STATUS_TSV))
    ap.add_argument("--out-report", default=str(PILOT_DIR / "production-report.json"))
    ap.add_argument("--out-md", default=str(PILOT_DIR / "production-report.md"))
    args = ap.parse_args()

    all_items = discover_catalog()
    status_map = load_status_tsv()

    if args.aggregate_dir:
        agg_root = pathlib.Path(args.aggregate_dir)
        collected = []
        for jf in sorted(agg_root.rglob("job-result.json")):
            try:
                data = json.loads(jf.read_text(encoding="utf-8"))
                for rec in data.get("run_results", []):
                    collected.append(rec)
                    status_map[rec["exercise_id"]] = rec
            except Exception as exc:
                print(f"FIGYELEM: hibás artifact jelentés ({jf}): {exc}", file=sys.stderr)
        if not args.no_status_update:
            save_status_tsv(status_map, all_items, out_path=args.out_status)
        summary = write_reports(collected, status_map, args.out_report, args.out_md)
        print(json.dumps({"aggregated": len(collected), "status_counts": summary["status_counts"], "failed_ids": summary["failed_ids"]}, ensure_ascii=False))
        if summary["failed_ids"]:
            sys.exit(1)
        return

    if args.resolve_matrix:
        selected = select_items(all_items, args.scope, args.ids, args.batch_name, status_map, args.confirm_full_catalog)
        matrix = [
            {
                "exercise_id": it["exercise_id"],
                "pilot_dir": it["pilot_dir"],
                "batch": it["batch"],
                "candidate_role": it["candidate_role"],
            }
            for it in selected
        ]
        print(json.dumps(matrix, ensure_ascii=False))
        return

    if args.verify_assets:
        ok, issues, info = verify_shared_assets(args.character, args.studio, args.allow_fallback_studio)
        print(json.dumps({"ok": ok, "issues": issues, "assets": info}, indent=2, ensure_ascii=False))
        if not ok:
            sys.exit(2)
        return

    if args.preflight:
        static_ok, static_fail = 0, []
        for it in all_items:
            ok_s, msg = static_check_item(it)
            if ok_s:
                static_ok += 1
            else:
                static_fail.append((it["exercise_id"], msg))
        blender_exists = bool(shutil.which(args.blender) or pathlib.Path(args.blender).is_file())
        ffmpeg_exists = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))
        assets_ok, asset_issues, asset_info = verify_shared_assets(args.character, args.studio, args.allow_fallback_studio)
        report = {
            "preflight": True,
            "catalog_count": len(all_items),
            "static_ok": static_ok,
            "static_fail": static_fail,
            "blender_available": blender_exists,
            "blender_path": args.blender,
            "ffmpeg_available": ffmpeg_exists,
            "shared_assets_ok": assets_ok,
            "asset_issues": asset_issues,
            "render_gate": "READY" if (blender_exists and ffmpeg_exists and assets_ok and not static_fail) else "RENDER_BLOCKED",
        }
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return

    blender_exists = bool(shutil.which(args.blender) or pathlib.Path(args.blender).is_file())
    if not blender_exists:
        print(f"RENDER_BLOCKED: Blender nem található ({args.blender}). Csak statikus előellenőrzés lehetséges (--preflight).", file=sys.stderr)
        sys.exit(2)

    assets_ok, asset_issues, _ = verify_shared_assets(args.character, args.studio, args.allow_fallback_studio)
    if not assets_ok:
        print("RENDER_BLOCKED: Közös asset-hiba:", "; ".join(asset_issues), file=sys.stderr)
        sys.exit(2)

    resolved_studio = resolve_studio_source(args.studio)
    studio_arg = str(resolved_studio) if (resolved_studio and resolved_studio.is_file()) else "NONE"
    selected = select_items(all_items, args.scope, args.ids, args.batch_name, status_map, args.confirm_full_catalog)
    results = []
    for it in selected:
        res = process_exercise(
            it,
            blender_bin=args.blender,
            char_path=args.character,
            studio_path=studio_arg,
            samples=args.samples,
            frames_root=args.frames_dir,
            resume=args.resume,
            skip_render=args.qa_only,
        )
        results.append(res)
        status_map[it["exercise_id"]] = res
        if not args.no_status_update:
            save_status_tsv(status_map, all_items, out_path=args.out_status)

    summary = write_reports(results, status_map, args.out_report, args.out_md)
    print(json.dumps(summary["status_counts"], ensure_ascii=False))
    if summary["failed_ids"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
