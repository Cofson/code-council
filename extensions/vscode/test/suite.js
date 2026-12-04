const assert = require('node:assert/strict');
const vscode = require('vscode');
exports.run = async function () {
  const extension = vscode.extensions.all.find(e => e.packageJSON.contributes?.commands?.some(c => c.command === 'codeCouncil.review'));
  assert.ok(extension, 'Code Council extension installed');
  await extension.activate();
  assert.ok((await vscode.commands.getCommands(true)).includes('codeCouncil.review'));
};
