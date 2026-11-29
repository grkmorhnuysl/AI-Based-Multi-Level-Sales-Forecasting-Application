import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";

const repository = fileURLToPath(new URL("../", import.meta.url));
const evidence = "docs/evidence";
const composeManifest = `${evidence}/f12-demo-manifest.json`;
const nativeManifest = `${evidence}/f12-native-demo-manifest.json`;
const locks = ["backend/uv.lock", "frontend/package-lock.json"];
const hash = (bytes) => createHash("sha256").update(bytes).digest("hex");
const git = (...args) => execFileSync("git", args, { cwd: repository });
const readRevision = (revision, path) => git("show", `${revision}:${path}`);

function check(ref, bundle, requireCompose) {
  const revision = git("rev-parse", "--verify", "--end-of-options", `${ref}^{commit}`).toString().trim();
  const useNative = !requireCompose && git("ls-tree", "--name-only", revision, nativeManifest).length > 0;
  const manifestPath = useNative ? nativeManifest : composeManifest;
  const snapshot = JSON.parse(readRevision(revision, manifestPath));
  if (useNative && (
    snapshot.validation_environment !== "native-windows-postgresql" ||
    snapshot.compose_verified !== false ||
    !Array.isArray(snapshot.runs) ||
    snapshot.runs.map((run) => run.scope).sort().join(",") !== "company,country,customer,product" ||
    snapshot.runs.some((run) => run.restore_points !== 12)
  )) {
    throw new Error("Native demo evidence requires restoration and regeneration in all four scopes.");
  }
  if (!/^[a-f0-9]{40}$/.test(snapshot.source_revision)) {
    throw new Error("Invalid demo source revision.");
  }
  git("merge-base", "--is-ancestor", snapshot.source_revision, revision);
  const runtimePaths = [
    "backend/app", "backend/Dockerfile", "backend/pyproject.toml", "compose.yaml",
    "frontend/src", "frontend/index.html", "frontend/package.json", "frontend/tsconfig.json",
    "frontend/vite.config.ts", "scripts/compose-snapshot.py",
  ];
  try {
    git("diff", "--quiet", snapshot.source_revision, revision, "--", ...runtimePaths);
  } catch {
    throw new Error("Runtime files differ from the demo source. Regenerate the demo evidence.");
  }

  for (const path of ["F10.md", "F11.md", "F12.md"]) {
    readRevision(revision, `${evidence}/${path}`);
  }
  const lockSha256 = Object.fromEntries(locks.map((path) => {
    const digest = hash(readRevision(revision, path));
    if (hash(readRevision(snapshot.source_revision, path)) !== digest ||
      snapshot.lock_sha256[path] !== digest) {
      throw new Error(`Demo and candidate dependency locks differ for ${path}.`);
    }
    return [path, digest];
  }));

  if (bundle) {
    for (const path of ["postgres.dump", "models.tar.gz"]) {
      const bytes = readFileSync(resolve(bundle, path));
      const expected = snapshot.snapshot.files[path];
      if (bytes.length !== expected.bytes || hash(bytes) !== expected.sha256) {
        throw new Error(`Demo backup does not match the committed manifest for ${path}.`);
      }
    }
  }
  return {
    ref,
    revision,
    lock_sha256: lockSha256,
    evidence_directory: evidence,
    demo_manifest: manifestPath,
    demo_manifest_sha256: hash(readRevision(revision, manifestPath)),
    demo_source_revision: snapshot.source_revision,
    demo_backup_verified: Boolean(bundle),
    validation_environment: useNative ? snapshot.validation_environment : "docker-compose",
    compose_verified: !useNative,
  };
}

try {
  const args = process.argv.slice(2);
  const requireCompose = args[0] === "--require-compose";
  if (requireCompose) args.shift();
  const [ref = "HEAD", bundle] = args;
  if (args.length > 2) {
    throw new Error("Usage: node scripts/check-release.mjs [--require-compose] [ref] [bundle]");
  }
  console.log(JSON.stringify(check(ref, bundle, requireCompose), null, 2));
} catch (error) {
  console.error(`Release evidence check failed: ${error.message}`);
  process.exitCode = 1;
}
