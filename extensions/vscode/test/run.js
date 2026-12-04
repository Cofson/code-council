const path = require('node:path');
const {runTests} = require('@vscode/test-electron');
runTests({extensionDevelopmentPath: path.resolve(__dirname, '..'), extensionTestsPath: path.join(__dirname, 'suite.js'), launchArgs: ['--disable-extensions']}).catch(e => {console.error(e); process.exitCode = 1;});
