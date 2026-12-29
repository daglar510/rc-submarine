"""Follow every copper track and wire pin to pin and compare with the wanted connections."""
import json, os
D=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S={'__file__':os.path.join(D,'cable_spec.py')}; exec(open(os.path.join(D,'cable_spec.py')).read(),S)
row=S['row']; P={}
def f(a):
    P.setdefault(a,a)
    while P[a]!=a: a=P[a]
    return a
def j(a,b): P[f(a)]=f(b)
XL=['D0','D1','D2','D3','D4','D5','D6']; XR=['5V','GND','3V3','D10','D9','D8','D7']
TL=['GND2','BO1','BO2','AO2','AO1','GND','VCC','VM']; TR=['GND3','PWMB','BIN2','BIN1','STBY','AIN1','AIN2','PWMA']   # TB6612 turned 180 deg
for q in S['PCB']:                      # copper: make_pcb.py already proved each net is one piece and clear of the others
    x,y=q['x'],q['y']; net='cu:'+q['net']+('' if q['net'][:2]!='nc' else str((x,y)))
    f(net)
    if x in (-8.89,6.35):
        n=next(k for k in range(1,17) if abs(row(k)-y)<.1); L=x<0
        j(net,('XIAO.'+(XL if L else XR)[n-1]) if n<=7 else ('TB.'+(TL if L else TR)[n-9]))
pt={}
for q in S['PCB']:
    if q['label']: pt[(q['x'],q['y'])]='cu:'+q['net']
for b,pads in (('DRV',S['DR']),('MP',S['MP']),('CH',S['CH'])):
    for k,v in pads.items(): pt[v]=b+'.'+k
pt.update({(7.0,-70.5):'bat+',(-7.0,-70.5):'bat-',(-5.0,-126.0):'bat+',(-11.0,-126.0):'bat-',(-5.0,-147.0):'bat+',(-11.0,-147.0):'bat-',
 S['FUSE'][1][:2]:'bat+',S['FUSE'][0][:2]:'fused',(-9.5,-153.0):'Np.a',(-6.5,-153.0):'Np.b',(6.5,-153.0):'Ns.b',(9.5,-153.0):'Ns.a',
 (-9.0,-352.5):'M.a',(9.0,-352.5):'M.b',(-2.0,-317.0):'sv.sig',(0.0,-317.0):'sv.5V',(2.0,-317.0):'sv.G',(4.8,-38.2):'ant',(-15.5,-403.0):'float',
 S['REED'][0][:2]:'reed.1',S['REED'][1][:2]:'reed.2',S['RXP']['+'][:2]:'rx+',S['RXP']['-'][:2]:'rx-',(9.0,-72.0):'bal.r',(9.0,-74.2):'bal.w',(9.0,-76.4):'bal.b'})
bad=[]
for w in S['WIRES']:
    a,b=pt.get(w[4][0][:2]),pt.get(w[5][0][:2])
    if not a or not b: bad.append(('wire to nowhere',w[0],a,b)); continue
    j(a,b)
j('MP.IN-','MP.OUT-'); j('TB.GND','TB.GND2'); j('TB.GND','TB.GND3')   # the module ties its GND pins together
W={'battery -/GND':'bat- MP.IN- MP.OUT- DRV.GND TB.GND TB.GND2 TB.GND3 XIAO.GND sv.G cu:GND cu:GNDM',
 'battery +':'bat+','fused +':'fused DRV.VM TB.VM cu:BAT reed.2','switched +':'cu:VSW MP.IN+','gate':'cu:GATE reed.1','sense':'cu:VBAT XIAO.D3',
 '5 V':'MP.OUT+ sv.5V cu:V5','5 V after diode':'XIAO.5V cu:V5X','3.3 V':'XIAO.3V3 TB.VCC TB.STBY TB.PWMA TB.PWMB',
 'D0':'XIAO.D0 DRV.IN1','D1':'XIAO.D1 DRV.IN2','D2':'XIAO.D2 sv.sig','D7':'XIAO.D7 TB.BIN2','D8':'XIAO.D8 TB.BIN1','D9':'XIAO.D9 TB.AIN1','D10':'XIAO.D10 TB.AIN2',
 'port a':'TB.AO1 Np.a','port b':'TB.AO2 Np.b','stbd a':'TB.BO1 Ns.a','stbd b':'TB.BO2 Ns.b','prop a':'DRV.OUT1 M.a','prop b':'DRV.OUT2 M.b','antenna':'ant float',
 'charge +':'rx+ CH.IN+','charge -':'rx- CH.IN-','bal red':'bal.r CH.B+','bal mid':'bal.w CH.BM','bal black':'bal.b CH.B-','D4 free':'XIAO.D4','D5 free':'XIAO.D5','D6 free':'XIAO.D6'}
seen={}
for n,pins in W.items():
    r={f(p) for p in pins.split()}
    if len(r)>1: bad.append(('not joined',n))
    for x in r:
        if x in seen: bad.append(('SHORT',n,seen[x]))
        seen[x]=n
print(len(S['WIRES']),'wires,',len(W),'connections:', bad or 'all correct, no shorts')
