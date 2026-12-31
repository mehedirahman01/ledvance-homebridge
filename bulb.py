"""Local TinyTuya backend for compatible LEDVANCE RGB+CCT DP 20–24 bulbs."""
import json
import sys
import time
from math import isfinite

REQUIRED = {"20", "21", "22", "23", "24"}
COLOURS = {"red": 0, "green": 120, "blue": 240}

def bounded(x, lo, hi):
    x = float(x)
    if not isfinite(x):
        raise ValueError("Invalid light setting")
    return min(hi, max(lo, round(x)))

def decode_colour(value):
    if not isinstance(value, str) or len(value) != 12:
        raise ValueError("Unexpected RGB data format")
    h, s, v = (int(value[i:i+4], 16) for i in (0, 4, 8))
    return h % 360, bounded(s, 0, 1000), bounded(v, 0, 1000)

def encode_colour(h, s, v):
    return f"{round(float(h))%360:04x}{bounded(s,0,1000):04x}{bounded(v,10,1000):04x}"

def white_targets(low, high):
    return {"warmWhite": high, "neutralWhite": bounded(250,low,high),
            "coolWhite": low, "nightLight": high}

def mired_to_dp(t, low, high):
    return bounded((high-bounded(t,low,high))*1000/(high-low),0,1000)

def preset_level(preset, levels=None):
    default=10 if preset=="nightLight" else 100
    return bounded((levels or {}).get(preset,default),1,100)

def normalized(dps, low, high, levels=None):
    h, s, v = decode_colour(dps["24"])
    mode = dps["21"]
    brightness = bounded((v if mode=="colour" else dps["22"])/10,0,100)
    temp = bounded(high-(high-low)*dps["23"]/1000, low, high)
    on = bool(dps["20"])
    night = on and mode=="white" and abs(temp-high)<=2 and brightness==preset_level("nightLight",levels)
    presets = {k: on and mode=="white" and abs(temp-t)<=2 and not night
               for k,t in white_targets(low,high).items() if k!="nightLight"}
    presets["nightLight"] = night
    presets.update({k: on and mode=="colour" and min(abs(h-target),360-abs(h-target))<=2 and s>=990
                    for k,target in COLOURS.items()})
    return {"on":on,"brightness":brightness,"mode":mode,"hue":h,
            "saturation":bounded(s/10,0,100),"temperature":temp,"presets":presets}

def changes_for(dps, field, value, low, high, levels=None):
    h,s,v=decode_colour(dps["24"])
    mode=dps["21"]
    brightness=dps["22"] if mode!="colour" else v
    if field=="on":
        return {"20":bool(value)}
    if field=="brightness":
        b=bounded(float(value)*10,0,1000)
        if b==0: return {"20":False}
        b=max(10,b)
        if mode=="colour": return {"20":True,"24":encode_colour(h,s,b)}
        if mode=="white": return {"20":True,"22":b}
        return {"20":True,"21":"white","22":b}
    if field=="hue":
        return {"21":"colour","24":encode_colour(value,s if mode=="colour" else max(10,s),brightness)}
    if field=="saturation":
        return {"21":"colour","24":encode_colour(h,bounded(float(value)*10,0,1000),brightness)}
    if field=="temperature":
        return {"21":"white","23":mired_to_dp(value,low,high),"22":bounded(brightness,10,1000)}
    if field.startswith("preset:"):
        preset=field.split(":",1)[1]
        whites=white_targets(low,high)
        if preset not in whites and preset not in COLOURS:
            raise ValueError("Unsupported preset")
        if not value:
            return {"20":False} if normalized(dps,low,high,levels)["presets"][preset] else {}
        if preset in whites:
            b=preset_level(preset,levels)*10
            return {"20":True,"21":"white","23":mired_to_dp(whites[preset],low,high),"22":b}
        return {"20":True,"21":"colour","24":encode_colour(COLOURS[preset],1000,preset_level(preset,levels)*10)}
    raise ValueError("Unsupported operation")

def apply_ops(dps, ops, low, high, levels=None, white_threshold=10):
    desired=dict(dps)
    writes={}
    explicit_mode=None
    for op in ops:
        field=op["field"]
        value=op["value"]
        updates=changes_for(desired,field,value,low,high,levels)
        desired.update(updates)
        writes.update(updates)
        if field=="temperature":
            explicit_mode="white"
        elif field.startswith("preset:") and value:
            explicit_mode=updates.get("21",explicit_mode)
    # A bulb has independent RGB and white LED channels. Do not mix their DPs.
    # An explicit temperature selection wins over same-batch mirrored HSV writes.
    # Near-neutral RGB selections use the white LEDs at the stored white temperature.
    mode=desired["21"]
    if mode=="colour":
        _,sat,b=decode_colour(desired["24"])
        light_intent=any(op["field"] in ("hue","saturation","temperature") or
                         (op["field"] in ("brightness","on") and op["value"]) or
                         (op["field"].startswith("preset:") and op["value"]) for op in ops)
        if explicit_mode=="white" or (explicit_mode!="colour" and light_intent and sat<=white_threshold*10):
            white={"21":"white","22":bounded(b,10,1000),"23":desired["23"]}
            desired.update(white);writes.update(white)
    if desired["21"]=="white":
        writes.pop("24",None)
    elif desired["21"]=="colour":
        writes.pop("22",None)
        writes.pop("23",None)
    explicit_power=None
    for op in ops:
        if op["field"]=="on":
            explicit_power=bool(op["value"])
        elif op["field"].startswith("preset:"):
            explicit_power=None  # preset owns its own power behavior
    if explicit_power is not None:
        writes["20"]=explicit_power
    return writes, {k:v for k,v in writes.items() if not same(k,dps.get(k),v)}

def same(k,a,b):
    if k=="24" and isinstance(a,str) and isinstance(b,str):
        return a.lower()==b.lower()
    return a==b

def reply_dps(reply):
    if not isinstance(reply,dict) or "Error" in reply or "Err" in reply:
        return {}
    data=reply.get("dps")
    return {str(k):v for k,v in data.items() if v is not None} if isinstance(data,dict) else {}

def read_status(device, expected=None, baseline=None):
    """Retry reads, never writes. Confirm all changed DPs using fresh read responses."""
    seen={}
    expected=expected or {}
    for attempt in range(3):
        if attempt:
            device.close()  # discard queued reports and negotiate a new session
            time.sleep(0.15)
        try:
            seen.update(reply_dps(device.status()))
        except (OSError, TimeoutError):
            continue
        merged={**(baseline or {}),**seen}
        if REQUIRED.issubset(merged) and all(k in seen and same(k,seen[k],v) for k,v in expected.items()):
            # For a read without a prior baseline, every required field must be observed.
            return merged
    if expected:
        raise RuntimeError("Bulb did not confirm every requested change after retries")
    raise RuntimeError("Incomplete status from bulb after retries; check Wi-Fi and local key")

def execute(request):
    import tinytuya
    config=request["config"]
    device=tinytuya.BulbDevice(config["id"],config["ip"],config["key"])
    version=float(config.get("version",3.5))
    if version not in (3.3,3.4,3.5): raise ValueError("Unsupported Tuya protocol version")
    device.set_version(version)
    device.set_socketTimeout(2)
    device.set_socketRetryLimit(1)
    if hasattr(device,"set_socketRetryDelay"): device.set_socketRetryDelay(0.15)
    device.set_socketPersistent(True)
    try:
        low=int(config.get("minMired",153))
        high=int(config.get("maxMired",370))
        if not 140<=low<high<=500:
            raise ValueError("Invalid white temperature limits")
        levels=config.get("presetBrightness") or {}
        if not isinstance(levels,dict): raise ValueError("presetBrightness must be an object")
        dps=read_status(device)
        ops=request.get("ops") or ([{"field":request["field"],"value":request["value"]}] if request.get("field") else [])
        if ops:
            writes,expected=apply_ops(dps,ops,low,high,levels,bounded(config.get("whiteSaturationThreshold",10),0,100))
            if expected:
                # The command ACK can be empty or a partial DPS report.
                # Verify actual state with subsequent reads, even if the ACK was not useful.
                # Avoid re-sending unchanged power/mode for every slider tick.
                # When actually switching modes, keep the relevant batch intact.
                payload=writes if "21" in expected else expected
                if len(payload)==1:
                    k,v=next(iter(payload.items()))
                    device.set_value(int(k),v)
                else:
                    device.set_multiple_values(payload)
                dps=read_status(device,expected=expected,baseline=dps)
        return normalized(dps,low,high,levels)
    finally:
        device.close()

def main():
    try:
        print(json.dumps({"ok":True,"state":execute(json.load(sys.stdin))}))
    except Exception as e:
        msg=str(e) if isinstance(e,(RuntimeError,ValueError)) else type(e).__name__
        print(json.dumps({"ok":False,"error":msg}))
        sys.exit(1)

if __name__=="__main__":
    main()
