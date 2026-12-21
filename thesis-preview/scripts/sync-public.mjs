#!/usr/bin/env node
/**
 * Copy the static House View files into public/ for Wrangler Static Assets.
 * public/ is a generated deploy directory and is gitignored.
 */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const publicDir = path.join(root, "public");

function copyDir(src, dest) {
  fs.mkdirSync(dest, { recursive: true });
  for (const entry of fs.readdirSync(src, { withFileTypes: true })) {
    const from = path.join(src, entry.name);
    const to = path.join(dest, entry.name);
    if (entry.isDirectory()) copyDir(from, to);
    else fs.copyFileSync(from, to);
  }
}

fs.rmSync(publicDir, { recursive: true, force: true });
fs.mkdirSync(path.join(publicDir, "content"), { recursive: true });
fs.copyFileSync(path.join(root, "index.html"), path.join(publicDir, "index.html"));
copyDir(path.join(root, "css"), path.join(publicDir, "css"));
copyDir(path.join(root, "js"), path.join(publicDir, "js"));
fs.copyFileSync(
  path.join(root, "content", "archive.json"),
  path.join(publicDir, "content", "archive.json"),
);
console.log("synced thesis-preview/public");
