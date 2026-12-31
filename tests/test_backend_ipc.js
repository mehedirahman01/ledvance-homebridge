'use strict';
// Exercise the real accessory's Node -> Python transport using a fake TinyTuya
// module. No physical bulb, network call, or installed Python package is needed.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const os=require('node:os');
const path=require('node:path');
const EventEmitter=require('node:events');
class FakeService {
  constructor(){this.chars=new Map();}
  setCharacteristic(){return this;}
  setPrimaryService(){}
  getCharacteristic(id){
    if(!this.chars.has(id))this.chars.set(id,{
      setProps(){return this;},onGet(fn){this.get=fn;return this;},
      onSet(fn){this.set=fn;return this;}
    });
    return this.chars.get(id);
  }
  updateCharacteristic(id,value){this.getCharacteristic(id).value=value;}
}
(async()=>{
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'ledvance-ipc-'));
  const previous=process.env.PYTHONPATH;
  try {
    fs.writeFileSync(path.join(dir,'tinytuya.py'),`
import os
class BulbDevice:
    def __init__(self,*args):
        self.dps={"20":True,"21":"white","22":880,"23":400,"24":"00fb003203e8"}
    def set_version(self,*args): pass
    def set_socketTimeout(self,*args): pass
    def set_socketRetryLimit(self,*args): pass
    def set_socketRetryDelay(self,*args): pass
    def set_socketPersistent(self,*args): pass
    def close(self): pass
    def status(self): return {"dps":dict(self.dps)}
    def set_value(self,k,v): return self.set_multiple_values({str(k):v})
    def set_multiple_values(self,changes):
        if not os.environ.get("TEST_IGNORE_WRITE"):
            self.dps.update(changes)
        return {"dps":dict(self.dps)}
`);
    process.env.PYTHONPATH=dir;
    const api=new EventEmitter();
    api.hap={Service:{AccessoryInformation:FakeService,Lightbulb:FakeService,Switch:FakeService},
      Characteristic:Object.fromEntries(['Manufacturer','Model','SerialNumber','On','Brightness','Hue','Saturation','ColorTemperature'].map(x=>[x,x]))};
    let Accessory;
    api.registerAccessory=(plugin,name,ctor)=>{Accessory=ctor;};
    require('../index.js')(api);
    const device=new Accessory({info(){},warn(){}},{
      name:'Test light',id:'example',ip:'192.0.2.10',key:'fake',
      pythonPath:process.env.PYTHON||(process.platform==='win32'?'python':'python3')
    });
    const baseline=await device.read(true);
    assert.equal(baseline.brightness,88);
    const changed=await device.write('brightness',65);
    assert.equal(changed.brightness,65);
    assert.equal(changed.mode,'white');
    assert.equal(device.light.getCharacteristic('Brightness').value,65);
    process.env.TEST_IGNORE_WRITE='1';
    await assert.rejects(device.write('brightness',23),/did not confirm every requested change/);
    delete process.env.TEST_IGNORE_WRITE;
    assert.equal((await device.write('brightness',40)).brightness,40);
    console.log('Actual Node → Python IPC: read, write, confirmation failure and recovery passed');
  } finally {
    delete process.env.TEST_IGNORE_WRITE;
    if(previous===undefined)delete process.env.PYTHONPATH;
    else process.env.PYTHONPATH=previous;
    fs.rmSync(dir,{recursive:true,force:true});
  }
})().catch(error=>{console.error(error);process.exitCode=1;});
