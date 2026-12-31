'use strict';
const {spawnSync}=require('node:child_process');
const path=require('node:path');
const root=path.resolve(__dirname,'..');
const python=process.env.PYTHON || (process.platform==='win32'?'python':'python3');
const checks=[
  [python,['-m','unittest','discover','-s','tests','-p','test_*.py']],
  [process.execPath,['tests/test_plugin.js']],
  [process.execPath,['tests/test_backend_ipc.js']],
];
for(const [command,args] of checks){
  console.log('\n> '+command+' '+args.join(' '));
  const result=spawnSync(command,args,{cwd:root,stdio:'inherit',env:{...process.env,PYTHON:python}});
  if(result.error){console.error(result.error.message);process.exit(1);}
  if(result.status!==0)process.exit(result.status ?? 1);
}
console.log('\nAll hardware-free tests passed.');
