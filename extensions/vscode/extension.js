const vscode = require('vscode');
const {spawn} = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
function reviewFile(file, config, out) {
  return new Promise((resolve, reject) => {
    const child = spawn('code-council', ['review', file, '--config', config, '--out', out], {shell:false});
    let output = '';
    child.stdout.on('data', d => output += String(d));
    child.stderr.on('data', d => output += String(d));
    child.on('error', reject);
    child.on('close', code => code === 0 ? resolve(path.join(out, 'report.md')) : reject(new Error(output || 'Review failed: ' + code)));
  });
}
function activate(context) {
  context.subscriptions.push(vscode.commands.registerCommand('codeCouncil.review', async () => {
    if (!vscode.workspace.isTrusted) return vscode.window.showErrorMessage('Trusted workspace required.');
    const editor = vscode.window.activeTextEditor;
    if (!editor || editor.document.uri.scheme !== 'file' || editor.document.isDirty)
      return vscode.window.showErrorMessage('Open and save a local file first.');
    const config = await vscode.window.showOpenDialog({canSelectMany:false, filters:{TOML:['toml']}});
    if (!config) return;
    if (await vscode.window.showWarningMessage('Review sends source to configured model providers. Continue?', {modal:true}, 'Review') !== 'Review') return;
    const out = fs.mkdtempSync(path.join(os.tmpdir(), 'council-'));
    try {
      const report = await reviewFile(editor.document.uri.fsPath, config[0].fsPath, out);
      await vscode.window.showTextDocument(vscode.Uri.file(report));
    } catch (e) { vscode.window.showErrorMessage(e.message); }
  }));
}
module.exports = {activate, reviewFile};
