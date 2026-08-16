#!/usr/bin/env node
/**
 * Copyright (c) 2026 Rithul Basil and Inkpress Contributors
 * SPDX-License-Identifier: Apache-2.0
 */

const fs = require('fs');
const path = require('path');

console.log('==> Verifying Inkpress package integrity for npm publishing...');

const requiredFiles = [
  'LICENSE',
  'NOTICE',
  'README.md',
  'package.json',
  'pyproject.toml',
  'src/inkpress/__init__.py',
  'src/inkpress/cli.py',
  'src/inkpress/server.py',
  'src/inkpress/converter.py',
  'src/inkpress/parsers.py',
  'src/inkpress/images.py',
  'bin/inkpress.js',
  'bin/inkpress-server.js',
];

const root = path.resolve(__dirname, '..');
let missing = 0;

for (const file of requiredFiles) {
  const fullPath = path.join(root, file);
  if (!fs.existsSync(fullPath)) {
    console.error(`  ❌ Missing required file: ${file}`);
    missing++;
  } else {
    console.log(`  ✓ Found: ${file}`);
  }
}

if (missing > 0) {
  console.error(`\nFailed: ${missing} required files are missing.`);
  process.exit(1);
}

console.log('\n✓ Inkpress npm package validation passed successfully!\n');
