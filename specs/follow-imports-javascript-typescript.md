---
id: follow-imports-javascript-typescript
title: Extend --follow-imports to JavaScript and TypeScript
status: locked
version: 1
started_at_time: 2026-12-15T15:03:07+01:00
locked_at: 2026-12-15
locked_at_time: 2026-12-15T17:02:52+01:00
branch: spec/follow-imports-javascript-typescript
locked_hash: b9e7a89bede65fec
---

# Extend --follow-imports to JavaScript and TypeScript

## Goal
Today `--follow-imports` follows only local Python imports (`python_imports` in `inputs.py`), so users of JS/TS projects do not get the same context. This change adds the same behaviour for relative `import` and `require` expressions in `.js`, `.ts`, `.tsx`, `.mjs` and `.cjs` files, with the same depth levels and the same rules as for Python. It covers only the JS/TS part of item 3 in `ROADMAP.md`.

## Non-goals
- Go imports from item 3 in `ROADMAP.md`.
- Following packages from `node_modules` and other non-relative imports (e.g. `react`).
- Following files outside the project root.
- Changing the existing Python behaviour or the existing tests.
- Following imports from or to `.jsx`, `.mts` and `.cts` files.
- Including other file types (e.g. `./data.json`, `./style.css`).
- Changing folder review: `.mjs` and `.cjs` files are still not collected from folders, and are followed only when given directly or imported.
- New dependencies (e.g. a JS parser).

## Requirements
- REQ-001: When `--follow-imports` is on, the system must follow relative `import` expressions in `.js`, `.ts`, `.tsx`, `.mjs` and `.cjs` files.
  - For each of the five extensions, a file with `import x from './x'` adds the existing local file the import points to.
  - The path `'../y'` is resolved from the directory of the file that contains the import.
  - The same applies to `import './x'`, `import type { T } from './x'`, `export ... from './x'` and dynamic `import('./x')` with a literal path.
- REQ-002: The system must follow relative `require` expressions in the same file types.
  - `const x = require('./x')` and `require('../y')` add the matching local files.
- REQ-003: The system must resolve relative paths written without an extension.
  - `'./x'` resolves to an existing file `x` with any of the five supported extensions.
  - A path with an extension, e.g. `'./x.js'`, resolves to that file if it exists.
  - The priority is: exact path, then `.ts`, `.tsx`, `.js`, `.mjs`, `.cjs`, then the index file; `x.ts` wins over `x.js` and over `x/index.ts`.
  - When `x.js` does not exist, `'./x.js'` resolves to `x.ts`, or to `x.tsx` if that does not exist either.
  - A path to an unsupported file type, e.g. `'./data.json'`, adds no file.
- REQ-004: The system must resolve relative paths to a directory to its index file.
  - `'./lib'` resolves to `lib/index` with a supported extension when `lib` is a directory containing such a file, in the same extension order as REQ-003.
- REQ-005: The system must add only files inside the project root.
  - A relative import that resolves outside the root adds no file.
- REQ-006: The system must not follow packages from `node_modules`.
  - `import React from 'react'` and `require('lodash')` add no file, even when those packages exist in `node_modules`.
- REQ-007: The same depth levels and rules must apply to JS/TS as to Python imports.
  - For a chain of JS/TS imports, each supported depth value adds the same number of levels as for an equivalent chain of Python imports.
  - Unresolvable imports, cyclic imports, duplicates and existing limits are handled the same way as for Python.
- REQ-008: Existing behaviour must stay unchanged.
  - All existing tests pass without changes.
  - Without `--follow-imports`, JS/TS imports are not followed.
- REQ-009: The new functionality must be covered by tests in the existing style.
  - Tests cover `import`, `require`, extension and index file resolution, the root boundary, ignoring packages, and depth.
- REQ-010: `README.md` and `ROADMAP.md` must be briefly updated.
  - The README says that `--follow-imports` supports relative JS/TS imports and lists the extensions.
  - The ROADMAP lists the JS/TS part under "In progress", and only Go remains in item 3 of "Next".
- REQ-011: The system must ignore imports inside comments and strings.
  - `// import x from './x'`, `/* require('./x') */` and `"import x from './x'"` add no file.
  - An import after a string that contains `//`, e.g. a URL, is still followed.
