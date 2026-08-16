#!/usr/bin/env node
/**
 * Copyright (c) 2026 Rithul Basil and Inkpress Contributors
 * SPDX-License-Identifier: Apache-2.0
 *
 * Inkpress Server — Node.js / npx Web Server Launcher.
 * Enables zero-config execution via `npx inkpress-server`
 * or `npm start`.
 */

const { spawn, spawnSync } = require('child_process');
const path = require('path');

const rootDir = path.resolve(__dirname, '..');
const srcDir = path.join(rootDir, 'src');

function findPython() {
  const candidates = process.platform === 'win32'
    ? ['python', 'py', 'python3']
    : ['python3', 'python'];

  for (const cmd of candidates) {
    const res = spawnSync(cmd, ['--version'], { encoding: 'utf-8' });
    if (res.status === 0) {
      return cmd;
    }
  }
  return null;
}

const pythonCmd = findPython();
if (!pythonCmd) {
  console.error('\x1b[31m[Inkpress Error]\x1b[0m Python 3.9+ is required to run Inkpress Server, but was not found on your PATH.');
  console.error('Please install Python from https://www.python.org/downloads/ or your package manager.');
  process.exit(1);
}

const args = process.argv.slice(2);
const pythonScript = path.join(srcDir, 'inkpress', 'server.py');

const env = {
  ...process.env,
  PYTHONPATH: srcDir + (process.env.PYTHONPATH ? path.delimiter + process.env.PYTHONPATH : ''),
};

console.log('\x1b[36m==> Launching Inkpress Server...\x1b[0m');

const child = spawn(pythonCmd, [pythonScript, ...args], {
  stdio: 'inherit',
  env,
  cwd: rootDir,
});

child.on('close', (code) => {
  process.exit(code ?? 0);
});

child.on('error', (err) => {
  console.error('\x1b[31m[Inkpress Error]\x1b[0m Failed to spawn Inkpress server:', err.message);
  process.exit(1);
});
