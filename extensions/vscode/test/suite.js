const assert = require('node:assert/strict');
const vscode = require('vscode');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const {reviewFile} = require('../extension');
exports.run = async function () {
  const extension = vscode.extensions.all.find(e => e.packageJSON.contributes?.commands?.some(c => c.command === 'codeCouncil.review'));
  assert.ok(extension, 'Code Council extension installed');
  await extension.activate();
  assert.ok((await vscode.commands.getCommands(true)).includes('codeCouncil.review'));
  const temp = fs.mkdtempSync(path.join(os.tmpdir(), 'council-test-'));
  try {
    const file = path.join(temp, 'sample.py');
    fs.writeFileSync(file, 'print(1)\n');
    const config = path.resolve(__dirname, '../../../examples/agents.mock.toml');
    const report = await reviewFile(file, config, path.join(temp, 'out'));
    assert.ok(fs.readFileSync(report, 'utf8').includes('Mock judge'));
  } finally { fs.rmSync(temp, {recursive:true, force:true}); }
};
