'use strict';
const assert=require('node:assert/strict');
const EventEmitter=require('node:events');
class FakeService{
  constructor(name,subtype){this.name=name;this.subtype=subtype;this.chars=new Map();}
  setCharacteristic(){return this;}
  setPrimaryService(v){this.primary=v;}
  getCharacteristic(id){
    if(!this.chars.has(id))this.chars.set(id,{
      setProps(p){this.props=p;return this;},
      onGet(fn){this.get=fn;return this;},
      onSet(fn){this.set=fn;return this;}
    });
    return this.chars.get(id);
  }
  updateCharacteristic(id,v){this.getCharacteristic(id).value=v;}
}
const api=new EventEmitter();
api.hap={Service:{AccessoryInformation:FakeService,Lightbulb:FakeService,Switch:FakeService},
  Characteristic:Object.fromEntries(['Manufacturer','Model','SerialNumber','On','Brightness','Hue','Saturation','ColorTemperature'].map(x=>[x,x]))};
let registered;
api.registerAccessory=(plugin,name,ctor)=>{assert.equal(plugin,'homebridge-ledvance-tinytuya');assert.equal(name,'LedvanceTinyTuya');registered=ctor;};
require('../index.js')(api);
function buildInstance(){
  return new registered({info(){},warn(){}},{id:'test',ip:'10.0.0.1',key:'fake',pythonPath:'/fake/python'});
}
function state(brightness){return {on:true,mode:'white',brightness,temperature:250,hue:0,saturation:0,presets:{}};}
const wait=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{
  const defaultPython=new registered({info(){},warn(){}},{id:'test',ip:'10.0.0.1',key:'fake'});
  assert.equal(defaultPython.config.pythonPath,require('node:path').join(require('node:os').homedir(),'.local','share','ledvance-homebridge','venv','bin','python'));
  let instance=buildInstance();
  assert.equal(instance.getServices().length,6);
  assert.equal(instance.light.primary,true);
  assert.equal(typeof instance.light.getCharacteristic('On').set,'function');
  assert.equal(typeof instance.light.getCharacteristic('On').get,'function');
  assert.equal(instance.light.getCharacteristic('ColorTemperature').props.minValue,153);
  assert.equal(instance.presetServices.get('nightLight').subtype,'ledvance-preset-nightLight');
  assert.equal(typeof instance.presetServices.get('nightLight').getCharacteristic('On').set,'function');
  let batches=[];
  instance.backend=async ops=>{batches.push(ops);return state(50);};
  await Promise.all([instance.write('hue',240),instance.write('saturation',100),instance.write('brightness',50)]);
  assert.equal(batches.length,1);assert.equal(batches[0].length,3);
  assert.equal(batches[0][0].field,'hue');

  // Observed Apple Home swatch commands from the original hardware tests.
  const mappings=[[222,20,154],[251,5,200],[28,23,250],[30,48,313],[30,67,370]];
  for(const [h,s,t] of mappings){
    assert.deepEqual(instance.normalizeWhiteOps([{field:'hue',value:h},{field:'saturation',value:s}]),
      [{field:'temperature',value:t}]);
  }
  const realPurple=[{field:'hue',value:255},{field:'saturation',value:68}];
  assert.deepEqual(instance.normalizeWhiteOps(realPurple),realPurple);
  const saturatedRed=[{field:'hue',value:0},{field:'saturation',value:100}];
  assert.deepEqual(instance.normalizeWhiteOps(saturatedRed),saturatedRed);
  const mixed=[{field:'on',value:true},{field:'hue',value:30},{field:'brightness',value:80},{field:'saturation',value:48}];
  assert.deepEqual(instance.normalizeWhiteOps(mixed),
    [{field:'on',value:true},{field:'brightness',value:80},{field:'temperature',value:313}]);
  instance.config.whiteAliases=[];
  const orange=[{field:'hue',value:30},{field:'saturation',value:67}];
  assert.deepEqual(instance.normalizeWhiteOps(orange),orange);
  instance.config.whiteAliases=[{hue:30,saturation:67,kelvin:3000}];
  assert.deepEqual(instance.normalizeWhiteOps(orange),[{field:'temperature',value:333}]);
  // Simulate HAP's white palette with a known approximate warm-white pair.
  // High saturation RGB must not be rerouted.
  const palette=api.hap.ColorUtils;
  // Create a separate API instance, because the plugin captures HAP exports.
  api.hap.ColorUtils={colorTemperatureToHueAndSaturation:t=>({hue:30,saturation:(t-153)*50/217})};
  require('../index.js')(api);
  let matcher=buildInstance();
  assert.deepEqual(matcher.normalizeWhiteOps([{field:'hue',value:30},{field:'saturation',value:50}]),[{field:'temperature',value:370}]);
  const brightBlue=[{field:'hue',value:240},{field:'saturation',value:100}];
  assert.deepEqual(matcher.normalizeWhiteOps(brightBlue),brightBlue);
  matcher.config.whitePaletteMatch=false;
  const whitePair=[{field:'hue',value:30},{field:'saturation',value:50}];
  assert.deepEqual(matcher.normalizeWhiteOps(whitePair),whitePair);
  // A slow device receives 10% first; slider updates to 20–100% while busy.
  // Only 100% should be sent next; the display must not publish the stale 10%.
  instance=buildInstance();batches=[];
  let completions=[],publishes=[],concurrent=0,maxConcurrent=0;
  instance.backend=ops=>new Promise(resolve=>{
    batches.push(ops);concurrent++;maxConcurrent=Math.max(concurrent,maxConcurrent);
    completions.push(b=>{concurrent--;resolve(state(b));});
  });
  instance.publish=s=>publishes.push(s.brightness);
  const old=instance.write('brightness',10);
  await wait(130);assert.equal(batches.length,1);
  const newer=[];
  for(const n of [20,30,40,50,60,70,80,90,100])newer.push(instance.write('brightness',n));
  const read=instance.read(false);
  await wait(130);assert.equal(batches.length,1);
  completions.shift()(10);
  await old;await wait(5);
  assert.equal(batches.length,2);
  assert.deepEqual(batches[1],[{field:'brightness',value:100}]);
  assert.deepEqual(publishes,[]);
  completions.shift()(100);
  await Promise.all(newer);
  assert.equal((await read).brightness,100);
  assert.deepEqual(publishes,[100]);assert.equal(maxConcurrent,1);
  assert.equal(batches.length,2);
  // Failure must not poison future updates.
  instance=buildInstance();let fail=true;
  instance.backend=async()=>{if(fail)throw new Error('test failure');return state(70);};
  await assert.rejects(instance.write('brightness',40));
  fail=false;assert.equal((await instance.write('brightness',70)).brightness,70);
  // The manual-controls package should not instantiate any sync controller.
  assert.equal(instance.sync,undefined);
  assert.equal(instance.syncServer,undefined);
  console.log('Mock Homebridge registration, white aliases, slider coalescing, fresh reads and recovery: passed');
})().catch(err=>{console.error(err);process.exitCode=1;});
