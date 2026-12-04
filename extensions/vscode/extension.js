const vscode = require('vscode');
const {spawn} = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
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
    const child = spawn('code-council', ['review', editor.document.uri.fsPath, '--config', config[0].fsPath, '--out', out], {shell:false});
    const channel = vscode.window.createOutputChannel('Code Council');
    context.subscriptions.push(channel);
    child.stdout.on('data', d => channel.append(String(d)));
    child.stderr.on('data', d => channel.append(String(d)));
    child.on('error', e => vscode.window.showErrorMessage(e.message));
    child.on('close', async code => {
      if (code === 0) await vscode.window.showTextDocument(vscode.Uri.file(path.join(out,'report.md')));
      else channel.show();
    });
  }));
}
module.exports = {activate};
