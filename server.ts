import express from 'express';
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import {
  mergeExerciseRecords,
  parseAssignments,
  parseTsv,
  summarizeLab,
  type CatalogExercise,
  type ManifestExercise,
} from './src/lib/labData.ts';

const ROOT = process.cwd();
const PORT = Number(process.env.PORT || 3000);

function readUtf8(relPath: string): string {
  return fs.readFileSync(path.join(ROOT, relPath), 'utf-8');
}

function checkBinary(cmd: string, args: string[]): { available: boolean; detail: string } {
  try {
    const out = execFileSync(cmd, args, { encoding: 'utf-8', stdio: ['ignore', 'pipe', 'pipe'] });
    const firstLine = out.split(/\r?\n/).find((l) => l.trim().length > 0) ?? 'elérhető';
    return { available: true, detail: firstLine.trim() };
  } catch {
    return { available: false, detail: 'Nincs telepítve ebben a környezetben' };
  }
}

const SCRIPT_PATHS = [
  'docs/design/468/video/inventory.py',
  'docs/design/468/video/pilot/scripts/tp_character.py',
  'docs/design/468/video/pilot/scripts/tp_studio.py',
  'docs/design/468/video/pilot/scripts/build_studio.py',
  'docs/design/468/video/pilot/scripts/build_tbar_scene.py',
  'docs/design/468/video/pilot/scripts/qa_biomech.py',
  'docs/design/468/video/pilot/scripts/qa_geometry.py',
  'docs/design/468/video/pilot/scripts/qa_technical.sh',
  'docs/design/468/video/pilot/scripts/render_character_views.py',
  'docs/design/468/video/pilot/scripts/render_export.sh',
  'docs/design/468/video/pilot/scripts/render_frames.py',
] as const;

const ALLOWED_SCRIPTS = new Set<string>(SCRIPT_PATHS);

function loadRepositoryData() {
  const assignmentsText = readUtf8('assignments.tsv');
  const assignments = parseAssignments(assignmentsText);

  const manifest = JSON.parse(readUtf8('docs/design/468/manifest.json')) as {
    catalog: string;
    catalogRevision: string;
    status: string;
    exercises: Record<string, ManifestExercise>;
  };

  const catalog = JSON.parse(readUtf8(manifest.catalog)) as {
    source?: { commit?: string };
    exercises: CatalogExercise[];
  };

  const tsvText = readUtf8('docs/design/468/video/exercise-video-plan.tsv');
  const tsvRows = parseTsv(tsvText);

  const presentStills = new Set<string>();
  for (const ex of Object.values(manifest.exercises)) {
    const abs = path.join(ROOT, 'docs/design/468', ex.file);
    if (fs.existsSync(abs)) {
      presentStills.add(ex.file);
    }
  }

  const catIds = new Set(catalog.exercises.map((e) => e.raw.id));
  const manIds = new Set(Object.keys(manifest.exercises));
  const tsvIds = new Set(tsvRows.map((r) => r.exercise_id));
  const idsMatch =
    catIds.size === manIds.size &&
    catIds.size === tsvIds.size &&
    [...catIds].every((id) => manIds.has(id) && tsvIds.has(id));

  const exercises = mergeExerciseRecords(tsvText, catalog.exercises, manifest.exercises, presentStills);
  const summary = summarizeLab(
    exercises,
    tsvRows.length,
    Object.keys(manifest.exercises).length,
    idsMatch,
  );

  return {
    assignments,
    manifest,
    exercises,
    summary,
  };
}

const TOOL_AUDIT = {
  python3: checkBinary('python3', ['--version']),
  ffmpeg: checkBinary('ffmpeg', ['-version']),
  ffprobe: checkBinary('ffprobe', ['-version']),
  blender: checkBinary('blender', ['--version']),
  nvidiaSmi: checkBinary('nvidia-smi', ['--query-gpu=name', '--format=csv,noheader']),
};

async function createServer() {
  const app = express();

  app.get('/api/health', (_req, res) => {
    res.json({ ok: true });
  });

  app.get('/api/overview', (_req, res) => {
    const data = loadRepositoryData();
    const sharedDir = path.join(ROOT, 'docs/design/468/video/pilot/shared');
    const sharedArtifacts = {
      characterBlend: fs.existsSync(path.join(sharedDir, 'character.blend')),
      studioBlend: fs.existsSync(path.join(sharedDir, 'studio.blend')),
      characterViews: ['character-front.png', 'character-3q.png', 'character-profile.png'].map((name) => ({
        name,
        present: fs.existsSync(path.join(sharedDir, name)),
      })),
      legacyTbarDir: fs.existsSync(path.join(ROOT, 'docs/design/468/video/t-bar-row')),
    };

    res.json({
      assignments: data.assignments,
      summary: data.summary,
      catalogRevision: data.manifest.catalogRevision,
      tools: TOOL_AUDIT,
      sharedArtifacts,
      docs: {
        agents: readUtf8('AGENTS.md').trim(),
        gemini: readUtf8('GEMINI.md').trim(),
        handoff: readUtf8('HANDOFF.md').trim(),
      },
    });
  });

  app.get('/api/exercises', (_req, res) => {
    const data = loadRepositoryData();
    res.json({
      summary: data.summary,
      exercises: data.exercises,
    });
  });

  app.get('/api/shared', (_req, res) => {
    const characterSpec = readUtf8('docs/design/468/video/pilot/shared/character-spec.md');
    const assetsLock = JSON.parse(readUtf8('docs/design/468/video/pilot/shared/assets-lock.json')) as Record<
      string,
      unknown
    >;
    const scripts = SCRIPT_PATHS.filter((p) => fs.existsSync(path.join(ROOT, p))).map((p) => ({
      path: p,
      name: path.basename(p),
      bytes: fs.statSync(path.join(ROOT, p)).size,
    }));
    res.json({
      characterSpec,
      assetsLock,
      scripts,
    });
  });

  app.get('/api/script', (req, res) => {
    const rel = typeof req.query.path === 'string' ? req.query.path : '';
    if (!ALLOWED_SCRIPTS.has(rel)) {
      res.status(404).json({ error: 'Ismeretlen vagy nem engedélyezett szkriptútvonal' });
      return;
    }
    const content = readUtf8(rel);
    res.json({
      path: rel,
      content,
    });
  });

  if (process.env.NODE_ENV === 'production') {
    const distDir = path.join(ROOT, 'dist');
    app.use(express.static(distDir));
    app.get('/{*splat}', (_req, res) => {
      res.sendFile(path.join(distDir, 'index.html'));
    });
  } else {
    const { createServer: createViteServer } = await import('vite');
    const vite = await createViteServer({
      server: { middlewareMode: true, hmr: false },
      appType: 'spa',
    });
    app.use(vite.middlewares);
  }

  app.listen(PORT, '0.0.0.0', () => {
    console.log(`TrainPilot Exercise Lab inspector listening on http://0.0.0.0:${PORT}`);
  });
}

createServer().catch((err) => {
  console.error('Failed to start server:', err);
  process.exit(1);
});
