import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { join } from "node:path";

const repoRoot = process.cwd();
const serviceDir = join(repoRoot, "services", "api");
const windowsPython = join(serviceDir, ".venv", "Scripts", "python.exe");
const posixPython = join(serviceDir, ".venv", "bin", "python");
const python = existsSync(windowsPython) ? windowsPython : existsSync(posixPython) ? posixPython : "python";
const args = process.argv.slice(2);

const result = spawnSync(python, ["-m", "alembic", ...args], {
  cwd: serviceDir,
  stdio: "inherit",
  shell: false,
});

process.exit(result.status ?? 1);
