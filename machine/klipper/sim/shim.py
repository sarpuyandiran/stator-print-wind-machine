import re
# test shim: pretends that the right tool is on the shuttle, and writes the shuttle path
p='/tmp/el/kl/klippy/extras/toolchanger.py';t=open(p).read()
t=t.replace("        actual = self.require_detected_tool(respond_info)\n","        actual = expected  # SIM\n")
t=t.replace("        if self.detected_tool is not None:\n            return self.detected_tool\n        detected = None","        return self.tools[int(__import__('os').environ.get('SIM_TOOL','0'))]  # SIM\n        detected = None",1)
open(p,'w').write(t)
p='/tmp/el/kl/klippy/toolhead.py';t=open(p).read()
if 'SIM' not in t:
    t=t.replace("    def move(self, newpos, speed):\n","    def move(self, newpos, speed):\n        global _F  # SIM\n        try: _F\n        except NameError: _F=open('/tmp/el/sim/trace.txt','w')\n        tc=self.printer.lookup_object('toolchanger',None);_F.write('%s %s %.1f\\n'%(tc.active_tool.name if tc and tc.active_tool else '-',' '.join('%.3f'%v for v in newpos),speed))\n",1)
    open(p,'w').write(t)
p='/tmp/el/kl/klippy/extras/tools_calibrate.py';t=open(p).read()
t=t.replace("        pos = self._get_target_position(axis, sense, max_distance)\n","        pos = self._get_target_position(axis, sense, max_distance)\n        PX,PY,PZ=eval(__import__('os').environ.get('SIM_PIN','(116,-18,6)'));c=[PX,PY,PZ][axis];pos[axis]=(c if axis==2 else c-sense*3)  # SIM\n",1)
open(p,'w').write(t)
p='/tmp/el/kl/klippy/extras/query_endstops.py';t=open(p).read()
if '# SIM' not in t:
    t=t.replace("{name: value for name, value in self.last_state}","{name: (value or __import__('os').environ.get('SIM_NOSTATOR')!='1') for name, value in self.last_state}").replace("        return {'last_query'","        # SIM\n        return {'last_query'");open(p,'w').write(t)
