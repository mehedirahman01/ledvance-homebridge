import pathlib, sys, types, unittest
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import bulb

class FakeDevice:
    state={}
    reads=[]
    writes=[]
    closes=0
    def __init__(self,*args): pass
    def set_version(self,v): self.__class__.version=v
    def set_socketTimeout(self,t): pass
    def set_socketRetryLimit(self,t): pass
    def set_socketPersistent(self,t): pass
    def status(self):
        if self.reads:
            value=self.reads.pop(0)
            return {"dps":value} if value is not None else {"Error":"mock"}
        return {"dps":dict(self.state)}
    def set_value(self,k,v):
        self.writes.append({str(k):v}); self.state[str(k)]=v
        return None # ACK may be empty
    def set_multiple_values(self,changes):
        self.writes.append(dict(changes)); self.state.update(changes)
        return {"dps":dict(changes)}
    def close(self): FakeDevice.closes+=1

class TestBulb(unittest.TestCase):
    def setUp(self):
        FakeDevice.state={"20":True,"21":"white","22":1000,"23":0,"24":"000003e803e8"}
        FakeDevice.reads=[];FakeDevice.writes=[];FakeDevice.closes=0;FakeDevice.version=None
        sys.modules["tinytuya"]=types.SimpleNamespace(BulbDevice=FakeDevice)
        self.cfg={"id":"example","ip":"10.0.0.1","key":"fake"}
        self.sleep=patch.object(bulb.time,"sleep").start()
        self.addCleanup(patch.stopall)
    def run_ops(self,*ops):
        return bulb.execute({"config":self.cfg,"ops":[{"field":k,"value":v} for k,v in ops]})
    def test_version_33_with_same_layout(self):
        self.cfg["version"]="3.3"
        self.assertTrue(self.run_ops()["on"]);self.assertEqual(FakeDevice.version,3.3)
    def test_default_version(self):
        self.run_ops();self.assertEqual(FakeDevice.version,3.5)
    def test_on_off(self):
        self.assertFalse(self.run_ops(("on",False))["on"])
        self.assertTrue(self.run_ops(("on",True))["on"])
    def test_white_brightness(self):
        self.assertEqual(self.run_ops(("brightness",50))["brightness"],50)
        self.assertEqual(FakeDevice.state["22"],500)
    def test_rgb_mode_preserves_brightness(self):
        state=self.run_ops(("brightness",50),("hue",240),("saturation",100))
        self.assertEqual(state["hue"],240)
        self.assertEqual(state["brightness"],50)
        self.assertEqual(FakeDevice.state["24"],"00f003e801f4")
        self.assertEqual(len(FakeDevice.writes),1)
    def test_temperature_preserves_colour_brightness(self):
        self.run_ops(("brightness",30),("hue",240))
        s=self.run_ops(("temperature",250))
        self.assertEqual(s["temperature"],250);self.assertEqual(s["brightness"],30)
        self.assertEqual(s["mode"],"white")
    def test_warm_preset_resets_brightness(self):
        s=self.run_ops(("brightness",40),("preset:warmWhite",True))
        self.assertTrue(s["presets"]["warmWhite"]);self.assertEqual(s["brightness"],100)
    def test_neutral_preset(self):
        s=self.run_ops(("preset:neutralWhite",True))
        self.assertTrue(s["presets"]["neutralWhite"]);self.assertEqual(s["temperature"],250)
    def test_cool_preset(self):
        s=self.run_ops(("preset:coolWhite",True))
        self.assertTrue(s["presets"]["coolWhite"]);self.assertEqual(s["temperature"],153)
    def test_night_preset(self):
        s=self.run_ops(("on",False),("preset:nightLight",True))
        self.assertTrue(s["on"]);self.assertEqual(s["brightness"],10);self.assertTrue(s["presets"]["nightLight"])
    def test_non_active_preset_off_does_not_turn_light_off(self):
        s=self.run_ops(("preset:coolWhite",False))
        self.assertTrue(s["on"]);self.assertEqual(len(FakeDevice.writes),0)
    def test_active_preset_off_turns_light_off(self):
        s=self.run_ops(("preset:warmWhite",False))
        self.assertFalse(s["on"])
    def test_optional_rgb_presets(self):
        s=self.run_ops(("preset:blue",True))
        self.assertTrue(s["presets"]["blue"]);self.assertEqual(s["saturation"],100)
    def test_leave_night_for_all_daytime_presets(self):
        for preset in ("warmWhite","neutralWhite","coolWhite"):
            night=self.run_ops(("preset:nightLight",True))
            self.assertEqual(night["brightness"],10);self.assertFalse(night["presets"]["warmWhite"])
            day=self.run_ops(("preset:"+preset,True))
            self.assertEqual(day["brightness"],100);self.assertTrue(day["presets"][preset])
    def test_slider_after_night(self):
        self.run_ops(("preset:nightLight",True))
        s=self.run_ops(("brightness",65))
        self.assertEqual(s["brightness"],65)
        self.assertFalse(s["presets"]["nightLight"])
        self.assertTrue(s["presets"]["warmWhite"])
        self.assertEqual(FakeDevice.writes[-1],{"22":650})
    def test_slider_after_cool(self):
        self.run_ops(("preset:coolWhite",True))
        for value in (25,50,100):
            s=self.run_ops(("brightness",value))
            self.assertEqual(s["brightness"],value);self.assertEqual(s["temperature"],153)
    def test_positive_slider_turns_on(self):
        self.run_ops(("on",False))
        s=self.run_ops(("brightness",60))
        self.assertTrue(s["on"]);self.assertEqual(s["brightness"],60)
    def test_explicit_off_and_brightness_scene(self):
        s=self.run_ops(("on",False),("brightness",60))
        self.assertFalse(s["on"]);self.assertEqual(s["brightness"],60)
    def test_custom_levels(self):
        self.cfg["presetBrightness"]={"warmWhite":75,"nightLight":5}
        self.assertEqual(self.run_ops(("preset:warmWhite",True))["brightness"],75)
        self.assertTrue(self.run_ops(("preset:nightLight",True))["presets"]["nightLight"])
        self.assertEqual(self.run_ops(("preset:warmWhite",True))["brightness"],75)
    def test_users_low_saturation_rgb_status_routes_to_white(self):
        FakeDevice.state.update({"21":"colour","22":1000,"23":400,"24":"00fb003203e8"})
        result=self.run_ops(("brightness",100))
        self.assertEqual(result["mode"],"white")
        self.assertEqual(result["brightness"],100)
        self.assertEqual(FakeDevice.state["22"],1000)
        self.assertEqual(FakeDevice.state["23"],400)
        self.assertNotIn("24",FakeDevice.writes[-1])
    def test_near_neutral_hsv_uses_white(self):
        result=self.run_ops(("hue",251),("saturation",5),("brightness",100))
        self.assertEqual(result["mode"],"white")
        self.assertEqual(result["brightness"],100)
        self.assertEqual(len(FakeDevice.writes),0)  # already in full warm white
    def test_explicit_white_wins_over_hsv_mirror(self):
        FakeDevice.state.update({"21":"colour","24":"00fb003203e8"})
        result=self.run_ops(("temperature",300),("hue",30),("saturation",50),("brightness",100))
        self.assertEqual(result["mode"],"white")
        self.assertEqual(result["temperature"],300)
        self.assertNotIn("24",FakeDevice.writes[-1])
    def test_rgb_after_white_preset_batch(self):
        result=self.run_ops(("preset:warmWhite",True),("preset:blue",True))
        self.assertEqual(result["mode"],"colour")
        self.assertNotIn("22",FakeDevice.writes[-1])
        self.assertNotIn("23",FakeDevice.writes[-1])
    def test_saturated_rgb_full_brightness(self):
        result=self.run_ops(("hue",0),("saturation",100),("brightness",100))
        self.assertEqual(result["mode"],"colour")
        self.assertEqual(result["brightness"],100)
        self.assertEqual(FakeDevice.state["24"],"000003e803e8")
    def test_custom_neutral_threshold(self):
        self.cfg["whiteSaturationThreshold"]=0
        result=self.run_ops(("hue",251),("saturation",5))
        self.assertEqual(result["mode"],"colour")
    def test_partial_post_write_confirmed(self):
        FakeDevice.reads=[dict(FakeDevice.state),{"23":1000}]
        s=self.run_ops(("temperature",153))
        self.assertEqual(s["temperature"],153);self.assertEqual(len(FakeDevice.writes),1)
    def test_partial_status_retry(self):
        FakeDevice.reads=[{"20":True},{"21":"white","22":1000,"23":0,"24":"000003e803e8"}]
        s=self.run_ops()
        self.assertTrue(s["on"]);self.assertGreaterEqual(FakeDevice.closes,2)
    def test_stale_status_retry(self):
        FakeDevice.reads=[dict(FakeDevice.state),{"23":0},{"23":1000}]
        self.assertEqual(self.run_ops(("temperature",153))["temperature"],153)
        self.assertEqual(len(FakeDevice.writes),1)
    def test_unconfirmed_write_is_error(self):
        FakeDevice.reads=[dict(FakeDevice.state),{"23":0},{"23":0},{"23":0}]
        with self.assertRaisesRegex(RuntimeError,"did not confirm"):
            self.run_ops(("temperature",153))
        self.assertEqual(len(FakeDevice.writes),1)
    def test_unreachable(self):
        FakeDevice.reads=[None,None,None]
        with self.assertRaisesRegex(RuntimeError,"Incomplete status"):
            self.run_ops()

if __name__=="__main__": unittest.main()
