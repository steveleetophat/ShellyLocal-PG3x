import hashlib
import udi_interface


class AdaptiveShellyNode(udi_interface.Node):
    """Node base that tolerates capability-filtered dynamic driver lists."""
    def _supports_driver(self, driver_id):
        return any(
            isinstance(item, dict) and item.get("driver") == driver_id
            for item in (getattr(self, "drivers", None) or [])
        )

    def _set_driver(self, driver_id, value, **kwargs):
        if not self._supports_driver(driver_id):
            return False
        self.setDriver(driver_id, value, **kwargs)
        return True

def make_address(device_id, component):
    raw=f"{device_id}:{component}".lower().encode("utf-8")
    prefix={"switch":"sw","input":"in","light":"lt","pm1":"pm"}.get(component.split(":")[0],"sh")
    return (prefix+hashlib.sha1(raw).hexdigest()[:11])[:14]

class ShellySwitchNode(AdaptiveShellyNode):
    id="shellyswitch"
    drivers=[{"driver":"ST","value":0,"uom":78},{"driver":"GV0","value":0,"uom":73},{"driver":"GV1","value":0,"uom":72},{"driver":"GV2","value":0,"uom":1},{"driver":"GV3","value":0,"uom":119}]
    def __init__(self,polyglot,primary,address,name,controller,host,component_id):
        super().__init__(polyglot,primary,address,name); self.controller=controller; self.host=host; self.component_id=int(component_id)
    def cmd_on(self,command): self.controller.rpc.call(self.host,"Switch.Set",{"id":self.component_id,"on":True}); self.controller.refresh_host(self.host)
    def cmd_off(self,command): self.controller.rpc.call(self.host,"Switch.Set",{"id":self.component_id,"on":False}); self.controller.refresh_host(self.host)
    def cmd_query(self,command=None): self.controller.refresh_host(self.host)
    def update_from_status(self,s):
        if s.get("output") is not None: self._set_driver("ST",100 if s["output"] else 0,report=True)
        if s.get("apower") is not None: self._set_driver("GV0",float(s["apower"]),report=True)
        if s.get("voltage") is not None: self._set_driver("GV1",float(s["voltage"]),report=True)
        if s.get("current") is not None: self._set_driver("GV2",float(s["current"]),report=True)
        e=s.get("aenergy")
        if isinstance(e,dict) and e.get("total") is not None: self._set_driver("GV3",float(e["total"]),report=True)
    commands={"DON":cmd_on,"DOF":cmd_off,"QUERY":cmd_query}

class ShellyInputNode(AdaptiveShellyNode):
    id="shellyinput"
    drivers=[{"driver":"ST","value":0,"uom":78}]
    def __init__(self,polyglot,primary,address,name,controller,host,component_id):
        super().__init__(polyglot,primary,address,name); self.controller=controller; self.host=host; self.component_id=int(component_id)
    def cmd_query(self,command=None): self.controller.refresh_host(self.host)
    def update_from_status(self,s):
        if s.get("state") is not None: self._set_driver("ST",100 if s["state"] else 0,report=True)
    commands={"QUERY":cmd_query}

class ShellyLightNode(AdaptiveShellyNode):
    id="shellylight"
    drivers=[{"driver":"ST","value":0,"uom":51}]
    def __init__(self,polyglot,primary,address,name,controller,host,component_id):
        super().__init__(polyglot,primary,address,name); self.controller=controller; self.host=host; self.component_id=int(component_id)
    def cmd_on(self,command): self.controller.rpc.call(self.host,"Light.Set",{"id":self.component_id,"on":True}); self.controller.refresh_host(self.host)
    def cmd_off(self,command): self.controller.rpc.call(self.host,"Light.Set",{"id":self.component_id,"on":False}); self.controller.refresh_host(self.host)
    def cmd_set_level(self,command):
        v=command.get("value") if command else None
        if v in (None,""): return
        level=max(0,min(100,int(float(v))))
        self.controller.rpc.call(self.host,"Light.Set",{"id":self.component_id,"on":level>0,"brightness":level}); self.controller.refresh_host(self.host)
    def cmd_query(self,command=None): self.controller.refresh_host(self.host)
    def update_from_status(self,s):
        output=s.get("output"); brightness=s.get("brightness")
        if output is False: self._set_driver("ST",0,report=True)
        elif brightness is not None: self._set_driver("ST",float(brightness),report=True)
        elif output is True: self._set_driver("ST",100,report=True)
    commands={"DON":cmd_on,"DOF":cmd_off,"SET_LEVEL":cmd_set_level,"QUERY":cmd_query}

class ShellyPM1Node(AdaptiveShellyNode):
    id="shellypm1"
    drivers=[{"driver":"ST","value":0,"uom":73},{"driver":"GV0","value":0,"uom":72},{"driver":"GV1","value":0,"uom":1},{"driver":"GV2","value":0,"uom":90},{"driver":"GV3","value":0,"uom":119}]
    def __init__(self,polyglot,primary,address,name,controller,host,component_id):
        super().__init__(polyglot,primary,address,name); self.controller=controller; self.host=host; self.component_id=int(component_id)
    def cmd_query(self,command=None): self.controller.refresh_host(self.host)
    def update_from_status(self,s):
        if s.get("apower") is not None: self._set_driver("ST",float(s["apower"]),report=True)
        if s.get("voltage") is not None: self._set_driver("GV0",float(s["voltage"]),report=True)
        if s.get("current") is not None: self._set_driver("GV1",float(s["current"]),report=True)
        if s.get("freq") is not None: self._set_driver("GV2",float(s["freq"]),report=True)
        e=s.get("aenergy")
        if isinstance(e,dict) and e.get("total") is not None: self._set_driver("GV3",float(e["total"]),report=True)
    commands={"QUERY":cmd_query}


class ShellyRGBNode(AdaptiveShellyNode):
    id = "shellyrgb"
    drivers = [
        {"driver":"ST","value":0,"uom":51},
        {"driver":"GV0","value":0,"uom":56},
        {"driver":"GV1","value":0,"uom":56},
        {"driver":"GV2","value":0,"uom":56},
    ]
    def __init__(self, polyglot, primary, address, name, controller, host, component_id):
        super().__init__(polyglot, primary, address, name)
        self.controller=controller; self.host=host; self.component_id=int(component_id)
    def cmd_on(self,c): self.controller.rpc.call(self.host,"RGB.Set",{"id":self.component_id,"on":True}); self.controller.refresh_host(self.host)
    def cmd_off(self,c): self.controller.rpc.call(self.host,"RGB.Set",{"id":self.component_id,"on":False}); self.controller.refresh_host(self.host)
    def cmd_level(self,c):
        v=max(0,min(100,int(float(c.get("value",0)))))
        self.controller.rpc.call(self.host,"RGB.Set",{"id":self.component_id,"on":v>0,"brightness":v}); self.controller.refresh_host(self.host)
    def _set_rgb(self,idx,value):
        st=self.controller.rpc.call(self.host,"RGB.GetStatus",{"id":self.component_id})
        rgb=list(st.get("rgb") or [0,0,0])
        while len(rgb)<3: rgb.append(0)
        rgb[idx]=max(0,min(255,int(float(value))))
        self.controller.rpc.call(self.host,"RGB.Set",{"id":self.component_id,"on":True,"rgb":rgb}); self.controller.refresh_host(self.host)
    def cmd_red(self,c): self._set_rgb(0,c.get("value",0))
    def cmd_green(self,c): self._set_rgb(1,c.get("value",0))
    def cmd_blue(self,c): self._set_rgb(2,c.get("value",0))
    def cmd_query(self,c=None): self.controller.refresh_host(self.host)
    def update_from_status(self,s):
        if s.get("output") is False: self._set_driver("ST",0,report=True)
        elif s.get("brightness") is not None: self._set_driver("ST",float(s["brightness"]),report=True)
        rgb=s.get("rgb") or []
        if len(rgb)>0: self._set_driver("GV0",float(rgb[0]),report=True)
        if len(rgb)>1: self._set_driver("GV1",float(rgb[1]),report=True)
        if len(rgb)>2: self._set_driver("GV2",float(rgb[2]),report=True)
    commands={"DON":cmd_on,"DOF":cmd_off,"SET_LEVEL":cmd_level,"SET_RED":cmd_red,"SET_GREEN":cmd_green,"SET_BLUE":cmd_blue,"QUERY":cmd_query}


class ShellyRGBWNode(AdaptiveShellyNode):
    id = "shellyrgbw"
    drivers = [
        {"driver":"ST","value":0,"uom":51},
        {"driver":"GV0","value":0,"uom":56},
        {"driver":"GV1","value":0,"uom":56},
        {"driver":"GV2","value":0,"uom":56},
        {"driver":"GV3","value":0,"uom":56},
        {"driver":"GV4","value":0,"uom":73},
        {"driver":"GV5","value":0,"uom":72},
        {"driver":"GV6","value":0,"uom":1},
    ]
    def __init__(self, polyglot, primary, address, name, controller, host, component_id):
        super().__init__(polyglot, primary, address, name)
        self.controller=controller; self.host=host; self.component_id=int(component_id)
    def cmd_on(self,c): self.controller.rpc.call(self.host,"RGBW.Set",{"id":self.component_id,"on":True}); self.controller.refresh_host(self.host)
    def cmd_off(self,c): self.controller.rpc.call(self.host,"RGBW.Set",{"id":self.component_id,"on":False}); self.controller.refresh_host(self.host)
    def cmd_level(self,c):
        v=max(0,min(100,int(float(c.get("value",0)))))
        self.controller.rpc.call(self.host,"RGBW.Set",{"id":self.component_id,"on":v>0,"brightness":v}); self.controller.refresh_host(self.host)
    def _status(self): return self.controller.rpc.call(self.host,"RGBW.GetStatus",{"id":self.component_id})
    def _set_rgb_idx(self,idx,value):
        st=self._status(); rgb=list(st.get("rgb") or [0,0,0])
        while len(rgb)<3: rgb.append(0)
        rgb[idx]=max(0,min(255,int(float(value))))
        self.controller.rpc.call(self.host,"RGBW.Set",{"id":self.component_id,"on":True,"rgb":rgb}); self.controller.refresh_host(self.host)
    def cmd_red(self,c): self._set_rgb_idx(0,c.get("value",0))
    def cmd_green(self,c): self._set_rgb_idx(1,c.get("value",0))
    def cmd_blue(self,c): self._set_rgb_idx(2,c.get("value",0))
    def cmd_white(self,c):
        v=max(0,min(255,int(float(c.get("value",0)))))
        self.controller.rpc.call(self.host,"RGBW.Set",{"id":self.component_id,"on":True,"white":v}); self.controller.refresh_host(self.host)
    def cmd_query(self,c=None): self.controller.refresh_host(self.host)
    def update_from_status(self,s):
        if s.get("output") is False: self._set_driver("ST",0,report=True)
        elif s.get("brightness") is not None: self._set_driver("ST",float(s["brightness"]),report=True)
        rgb=s.get("rgb") or []
        if len(rgb)>0: self._set_driver("GV0",float(rgb[0]),report=True)
        if len(rgb)>1: self._set_driver("GV1",float(rgb[1]),report=True)
        if len(rgb)>2: self._set_driver("GV2",float(rgb[2]),report=True)
        if s.get("white") is not None: self._set_driver("GV3",float(s["white"]),report=True)
        if s.get("apower") is not None: self._set_driver("GV4",float(s["apower"]),report=True)
        if s.get("voltage") is not None: self._set_driver("GV5",float(s["voltage"]),report=True)
        if s.get("current") is not None: self._set_driver("GV6",float(s["current"]),report=True)
    commands={"DON":cmd_on,"DOF":cmd_off,"SET_LEVEL":cmd_level,"SET_RED":cmd_red,"SET_GREEN":cmd_green,"SET_BLUE":cmd_blue,"SET_WHITE":cmd_white,"QUERY":cmd_query}


class ShellyCCTNode(AdaptiveShellyNode):
    id = "shellycct"
    drivers = [{"driver":"ST","value":0,"uom":51},{"driver":"GV0","value":0,"uom":26},{"driver":"GV1","value":0,"uom":73},{"driver":"GV2","value":0,"uom":72},{"driver":"GV3","value":0,"uom":1}]
    def __init__(self,polyglot,primary,address,name,controller,host,component_id):
        super().__init__(polyglot,primary,address,name); self.controller=controller; self.host=host; self.component_id=int(component_id)
    def cmd_on(self,c): self.controller.rpc.call(self.host,"CCT.Set",{"id":self.component_id,"on":True}); self.controller.refresh_host(self.host)
    def cmd_off(self,c): self.controller.rpc.call(self.host,"CCT.Set",{"id":self.component_id,"on":False}); self.controller.refresh_host(self.host)
    def cmd_level(self,c):
        v=max(0,min(100,int(float(c.get("value",0)))))
        self.controller.rpc.call(self.host,"CCT.Set",{"id":self.component_id,"on":v>0,"brightness":v}); self.controller.refresh_host(self.host)
    def cmd_ct(self,c):
        v=int(float(c.get("value",3000)))
        self.controller.rpc.call(self.host,"CCT.Set",{"id":self.component_id,"on":True,"ct":v}); self.controller.refresh_host(self.host)
    def cmd_query(self,c=None): self.controller.refresh_host(self.host)
    def update_from_status(self,s):
        if s.get("output") is False: self._set_driver("ST",0,report=True)
        elif s.get("brightness") is not None: self._set_driver("ST",float(s["brightness"]),report=True)
        if s.get("ct") is not None: self._set_driver("GV0",float(s["ct"]),report=True)
        if s.get("apower") is not None: self._set_driver("GV1",float(s["apower"]),report=True)
        if s.get("voltage") is not None: self._set_driver("GV2",float(s["voltage"]),report=True)
        if s.get("current") is not None: self._set_driver("GV3",float(s["current"]),report=True)
    commands={"DON":cmd_on,"DOF":cmd_off,"SET_LEVEL":cmd_level,"SET_CT":cmd_ct,"QUERY":cmd_query}


class ShellyCoverNode(AdaptiveShellyNode):
    id="shellycover"
    drivers=[{"driver":"ST","value":0,"uom":51},{"driver":"GV0","value":0,"uom":73}]
    def __init__(self,polyglot,primary,address,name,controller,host,component_id):
        super().__init__(polyglot,primary,address,name); self.controller=controller; self.host=host; self.component_id=int(component_id)
    def cmd_open(self,c): self.controller.rpc.call(self.host,"Cover.Open",{"id":self.component_id}); self.controller.refresh_host(self.host)
    def cmd_close(self,c): self.controller.rpc.call(self.host,"Cover.Close",{"id":self.component_id}); self.controller.refresh_host(self.host)
    def cmd_stop(self,c): self.controller.rpc.call(self.host,"Cover.Stop",{"id":self.component_id}); self.controller.refresh_host(self.host)
    def cmd_pos(self,c):
        v=max(0,min(100,int(float(c.get("value",0)))))
        self.controller.rpc.call(self.host,"Cover.GoToPosition",{"id":self.component_id,"pos":v}); self.controller.refresh_host(self.host)
    def cmd_query(self,c=None): self.controller.refresh_host(self.host)
    def update_from_status(self,s):
        if s.get("current_pos") is not None: self._set_driver("ST",float(s["current_pos"]),report=True)
        p=s.get("apower",s.get("power"))
        if p is not None: self._set_driver("GV0",float(p),report=True)
    commands={"OPEN":cmd_open,"CLOSE":cmd_close,"STOP":cmd_stop,"SET_POS":cmd_pos,"QUERY":cmd_query}


class ShellyEM1Node(AdaptiveShellyNode):
    id="shellyem1"
    drivers=[{"driver":"ST","value":0,"uom":73},{"driver":"GV0","value":0,"uom":72},{"driver":"GV1","value":0,"uom":1},{"driver":"GV2","value":0,"uom":90},{"driver":"GV3","value":0,"uom":56}]
    def __init__(self,polyglot,primary,address,name,controller,host,component_id):
        super().__init__(polyglot,primary,address,name); self.controller=controller; self.host=host; self.component_id=int(component_id)
    def cmd_query(self,c=None): self.controller.refresh_host(self.host)
    def update_from_status(self,s):
        p=s.get("act_power",s.get("apower"))
        if p is not None: self._set_driver("ST",float(p),report=True)
        if s.get("voltage") is not None: self._set_driver("GV0",float(s["voltage"]),report=True)
        if s.get("current") is not None: self._set_driver("GV1",float(s["current"]),report=True)
        if s.get("freq") is not None: self._set_driver("GV2",float(s["freq"]),report=True)
        if s.get("pf") is not None: self._set_driver("GV3",float(s["pf"]),report=True)
    commands={"QUERY":cmd_query}
