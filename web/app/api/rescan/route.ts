import { spawn } from "child_process";
import fs from "fs";
import path from "path";

export const maxDuration = 180;

const ROOT = path.resolve(process.cwd(), "..");
const TIMEOUT_MS = 180_000;

function pythonBin(): string {
  const venv = path.join(ROOT, ".venv", "bin", "python");
  return fs.existsSync(venv) ? venv : "python";
}

function killGroup(pid: number | undefined): void {
  if (!pid) return;
  try {
    process.kill(-pid, "SIGKILL");
  } catch {
    try {
      process.kill(pid, "SIGKILL");
    } catch {
      /* already gone */
    }
  }
}

function runOnce(): Promise<unknown> {
  return new Promise((resolve, reject) => {
    const child = spawn(pythonBin(), ["-m", "sampler", "once"], {
      cwd: ROOT,
      detached: true,
      env: { ...process.env, PYTHONUNBUFFERED: "1" },
    });
    let stdout = "";
    let settled = false;
    const timer = setTimeout(() => {
      killGroup(child.pid);
      finish(new Error("timeout"));
    }, TIMEOUT_MS);
    const finish = (error: Error | null, value?: unknown) => {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      if (error) reject(error);
      else resolve(value);
    };
    child.stdout.on("data", (chunk) => {
      stdout += chunk.toString();
    });
    child.on("error", (error) => finish(error));
    child.on("close", (code) => {
      if (code !== 0) {
        finish(new Error("rescan failed"));
        return;
      }
      try {
        finish(null, JSON.parse(stdout));
      } catch (error) {
        finish(error instanceof Error ? error : new Error("rescan failed"));
      }
    });
  });
}

export async function POST() {
  try {
    return Response.json(await runOnce());
  } catch {
    return Response.json({ error: "rescan failed" }, { status: 500 });
  }
}
