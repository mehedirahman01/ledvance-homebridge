'use strict';
const { spawn } = require('node:child_process');
const path = require('node:path');
const os = require('node:os');
const PLUGIN = 'homebridge-ledvance-tinytuya';
const NAME = 'LedvanceTinyTuya';
const DEFAULT_PRESETS = ['warmWhite','neutralWhite','coolWhite','nightLight'];
// Five exact HSV swatches observed in Apple Home white-light row.
// Their nominal temperatures span the bulb's assumed warm-to-cool white range.
const DEFAULT_WHITE_ALIASES = [
  {hue:222,saturation:20,kelvin:6500},
  {hue:251,saturation:5,kelvin:5000},
  {hue:28,saturation:23,kelvin:4000},
  {hue:30,saturation:48,kelvin:3200},
  {hue:30,saturation:67,kelvin:2700}
];
const PRESETS = {warmWhite:'Warm White',neutralWhite:'Neutral White',coolWhite:'Cool White',
  nightLight:'Night Light',red:'Red Light',green:'Green Light',blue:'Blue Light'};

function callPython(config,ops) {
  return new Promise((resolve,reject) => {
    const child=spawn(config.pythonPath,[path.join(__dirname,'bulb.py')],{
      stdio:['pipe','pipe','ignore'],shell:false
    });
    let stdout='',settled=false;
    const finish=(err,state)=>{
      if(settled)return;
      settled=true;clearTimeout(timer);
      err?reject(err):resolve(state);
    };
    const timer=setTimeout(()=>{
      child.kill('SIGKILL');finish(new Error('Local bulb command timed out'));
    },14000);
    child.stdout.on('data',b=>{
      stdout+=b;
      if(stdout.length>65536){child.kill('SIGKILL');finish(new Error('Unexpected backend output'));}
    });
    child.on('error',()=>finish(new Error('Cannot start configured Python interpreter')));
    child.stdin.on('error',()=>finish(new Error('Python backend input failed')));
    child.on('close',code=>{
      try{
        const r=JSON.parse(stdout);
        if(!r.ok||code!==0||!r.state)return finish(new Error(r.error||'Local bulb request failed'));
        finish(null,r.state);
      }catch{finish(new Error('Invalid backend response'));}
    });
    child.stdin.end(JSON.stringify({config:{
      id:config.id,ip:config.ip,key:config.key,version:config.version,minMired:config.minMired,maxMired:config.maxMired,presetBrightness:config.presetBrightness,whiteSaturationThreshold:config.whiteSaturationThreshold
    },ops}));
  });
}

module.exports=api=>{
  const {Service,Characteristic:C,HapStatusError,HAPStatus,ColorUtils}=api.hap;
  function mappedFailure(e) {
    const status=HAPStatus?.SERVICE_COMMUNICATION_FAILURE ?? -70402;
    return HapStatusError ? new HapStatusError(status) : e;
  }
  class LedvanceTinyTuya {
    constructor(log,config){
      this.log=log;
      this.config={...config, pythonPath: config.pythonPath || path.join(os.homedir(),'.local','share','ledvance-homebridge','venv','bin','python')};
      for(const k of ['id','ip','key','pythonPath']){
        if(typeof this.config[k]!=='string'||!this.config[k])throw new Error('Missing config field: '+k);
      }
      this.information=new Service.AccessoryInformation();
      this.information.setCharacteristic(C.Manufacturer,'LEDVANCE')
        .setCharacteristic(C.Model,'SMART+ RGB+CCT (local)')
        .setCharacteristic(C.SerialNumber,config.id);
      // Keep exactly the same primary service as 0.1.0 to preserve its HomeKit identity.
      this.light=new Service.Lightbulb(config.name||'Bedroom Light');
      this.light.setPrimaryService?.(true);
      this.state=null;this.updated=0;this.failed=false;
      this.inFlight=null;this.writeBuffer=[];this.stopping=false;this.backend=ops=>callPython(this.config,ops);
      this.fields=[[C.On,'on'],[C.Brightness,'brightness'],[C.Hue,'hue'],
        [C.Saturation,'saturation'],[C.ColorTemperature,'temperature']];
      for(const [char,key] of this.fields){
        const c=this.light.getCharacteristic(char);
        if(key==='temperature')c.setProps({minValue:config.minMired||153,maxValue:config.maxMired||370});
        c.onGet(async()=>{try{return this.valueFor(await this.read(false),key);}catch(e){throw mappedFailure(e);}});
        c.onSet(async value=>{try{await this.write(key,value);}catch(e){throw mappedFailure(e);}});
      }
      this.presetServices=new Map();
      const names=Array.isArray(config.presets)?config.presets:DEFAULT_PRESETS;
      for(const key of new Set(names)){
        if(!Object.prototype.hasOwnProperty.call(PRESETS,key)) continue;
        const label=config.presetPrefix ? config.presetPrefix+' '+PRESETS[key] : PRESETS[key];
        const service=new Service.Switch(label,'ledvance-preset-'+key);
        service.getCharacteristic(C.On)
          .onGet(async()=>{try{return !!(await this.read(false)).presets[key];}catch(e){throw mappedFailure(e);}})
          .onSet(async value=>{try{await this.write('preset:'+key,value);}catch(e){throw mappedFailure(e);}});
        this.presetServices.set(key,service);
      }
      api.on('didFinishLaunching',()=>{
        this.refresh();
        const seconds=Math.min(120,Math.max(5,Number(config.pollSeconds)||15));
        this.poll=setInterval(()=>{if(!this.inFlight&&!this.writeBuffer.length)this.refresh();},seconds*1000);
        this.poll.unref();
      });
      api.on('shutdown',()=>{
        this.stopping=true;clearInterval(this.poll);clearTimeout(this.flushTimer);
        for(const entry of this.writeBuffer.splice(0))entry.reject(new Error('Homebridge stopping'));
      });
      log.info('LEDVANCE v'+require('./package.json').version+': local RGB/CCT and '+this.presetServices.size+' mode presets.');
    }
    getServices(){return [this.information,this.light,...this.presetServices.values()];}
    valueFor(state,key){
      // HomeKit should show the white-temperature colour in its colour picker,
      // not the old stored RGB colour. The actual bulb continues using white LEDs.
      if(state.mode==='white'&&(key==='hue'||key==='saturation')&&ColorUtils?.colorTemperatureToHueAndSaturation){
        const colour=ColorUtils.colorTemperatureToHueAndSaturation(state.temperature);
        return colour[key];
      }
      if(state.mode==='colour'&&key==='temperature') return this.config.minMired||153;
      return state[key];
    }
    publish(state){
      for(const [char,key] of this.fields){
        // While RGB is selected, keep HomeKit's colour temperature display neutral
        // without applying a white-mode write.
        if(key==='temperature'&&state.mode==='colour')continue;
        // Don't publish intermediate values over a newer in-flight slider input.
        if(this.writeBuffer.some(e=>e.field===key))continue;
        this.light.updateCharacteristic(char,this.valueFor(state,key));
      }
      for(const [key,service] of this.presetServices){
        if(!this.writeBuffer.some(e=>e.field==='preset:'+key))service.updateCharacteristic(C.On,!!state.presets[key]);
      }
    }
    refresh(){this.read(true).catch(()=>{});}
    async read(force){
      if(this.stopping)throw new Error('Homebridge stopping');
      // A GET arriving during a write waits for the current batch, including any
      // newer slider value, rather than inserting a network read between writes.
      if(this.writeBuffer.length&&!this.inFlight)this.flush();
      if(this.inFlight){
        try{await this.inFlight;}catch(e){
          if(!this.inFlight&&!this.writeBuffer.length)throw e;
        }
        if(this.inFlight||this.writeBuffer.length)return this.read(force);
        if(this.state&&this.updated)return this.state;
      }
      if(!force&&this.state&&Date.now()-this.updated<1800)return this.state;
      return this.startRequest([]);
    }
    write(field,value){
      if(this.stopping)return Promise.reject(new Error('Homebridge stopping'));
      return new Promise((resolve,reject)=>{
        this.writeBuffer.push({field,value,resolve,reject});
        // Keep only one request in flight. All slider events arriving while it
        // is busy remain buffered together, rather than forming a long queue.
        if(!this.inFlight&&!this.flushTimer)this.flushTimer=setTimeout(()=>this.flush(),100);
      });
    }
    flush(){
      clearTimeout(this.flushTimer);this.flushTimer=null;
      if(this.inFlight||this.stopping)return;
      const entries=this.writeBuffer.splice(0);
      if(!entries.length)return;
      const ops=[];
      for(const {field,value} of entries){
        // Coalesce consecutive slider events without reordering mode changes.
        const last=ops[ops.length-1];
        if(last&&last.field===field&&!field.startsWith('preset:'))last.value=value;
        else ops.push({field,value});
      }
      this.startRequest(ops).then(
        state=>entries.forEach(e=>e.resolve(state)),
        error=>entries.forEach(e=>e.reject(error))
      );
    }
    // Some HomeKit clients send an approximate HSV pair for a white-temperature
    // selection. Match tightly against HAP's own temperature-to-HSV palette.
    // Highly saturated RGB colours and colours off the white curve are untouched.
    normalizeWhiteOps(ops){
      // Do not change explicit white-temperature settings or virtual mode presets.
      if(ops.some(op=>op.field==='temperature'||op.field.startsWith('preset:')))return ops;
      const hue=ops.findLast(op=>op.field==='hue');
      const sat=ops.findLast(op=>op.field==='saturation');
      if(!hue||!sat||!Number.isFinite(Number(hue.value))||!Number.isFinite(Number(sat.value)))return ops;
      const h=Number(hue.value),s=Number(sat.value);
      const min=Number(this.config.minMired)||153;
      const max=Number(this.config.maxMired)||370;
      const toMired=kelvin=>Math.min(max,Math.max(min,Math.round(1000000/kelvin)));
      const aliases=Array.isArray(this.config.whiteAliases)?this.config.whiteAliases:DEFAULT_WHITE_ALIASES;
      const alias=aliases.find(a=>a&&Number(a.hue)===h&&Number(a.saturation)===s&&
        Number.isFinite(Number(a.kelvin))&&Number(a.kelvin)>0);
      let temperature=alias?toMired(Number(alias.kelvin)):null;
      // Only after checking explicit aliases, use the optional, close-match
      // white palette heuristic from 0.2.2. Aliases remain functional even
      // on HAP versions that do not export ColorUtils.
      if(temperature===null&&this.config.whitePaletteMatch!==false&&ColorUtils?.colorTemperatureToHueAndSaturation){
        const xy=(hh,ss)=>[ss*Math.cos(hh*Math.PI/180),ss*Math.sin(hh*Math.PI/180)];
        const target=xy(h,s);
        let best={dist:Infinity,t:0};
        for(let t=min;t<=max;t++){
          const c=ColorUtils.colorTemperatureToHueAndSaturation(t);
          const point=xy(c.hue,c.saturation);
          const dist=Math.hypot(point[0]-target[0],point[1]-target[1]);
          if(dist<best.dist)best={dist,t};
        }
        if(best.dist<=3&&best.t)temperature=best.t;
      }
      if(temperature===null)return ops;
      const lastColour=ops.findLastIndex(op=>op.field==='hue'||op.field==='saturation');
      return ops.flatMap((op,i)=>i===lastColour?[{field:'temperature',value:temperature}]:
        (op.field==='hue'||op.field==='saturation')?[]:[op]);
    }
    startRequest(ops){
      const controls=this.normalizeWhiteOps(ops);
      if(this.config.debugControls===true&&ops.length){
        this.log.info('LEDVANCE controls: '+JSON.stringify(ops)+' -> '+JSON.stringify(controls));
      }
      const task=Promise.resolve().then(()=>this.backend(controls)).then(state=>{
        if(this.config.debugControls===true&&ops.length){
          this.log.info('LEDVANCE confirmed: mode='+state.mode+' brightness='+state.brightness+' temperature='+state.temperature);
        }
        this.state=state;this.updated=Date.now();
        if(this.failed)this.log.info('Local bulb connection restored.');
        this.failed=false;
        // Never announce an older completed batch while newer input is waiting.
        if(!this.writeBuffer.length&&!this.stopping)this.publish(state);
        return state;
      }).catch(e=>{
        this.updated=0;
        if(!this.failed)this.log.warn('Local bulb unavailable: '+e.message);
        this.failed=true;throw e;
      }).finally(()=>{
        if(this.inFlight===task)this.inFlight=null;
        if(!this.stopping&&this.writeBuffer.length)this.flush();
      });
      this.inFlight=task;
      return task;
    }
  }
  api.registerAccessory(PLUGIN,NAME,LedvanceTinyTuya);
};
