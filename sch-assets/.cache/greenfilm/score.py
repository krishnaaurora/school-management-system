import numpy as np, wave
sr=44100
mix=np.zeros((sr*40,2))
rng=np.random.default_rng(56)
def note(at,key,vel,length,pan,kind):
 start=round(at*sr)
 t=np.arange(min(int(length*sr),len(mix)-start))/sr
 if len(t)==0:return
 w=t*(2*np.pi*440*2**((key-69)/12))
 if kind=='pad':
    a=(1-np.exp(-t*2))*np.sin(np.pi*t/length)**1.2
    v=(np.sin(w)+np.sin(w*1.002)+.3*np.sin(w*2.001))*.34*a
 else:
    v=0
    for h,level in [(1,.79),(2,.245),(3,.114),(4,.052),(6,.022)]:
        v+=level*(.59*np.sin(w*h*(1+.00008*h*h))+.41*np.sin(w*h*1.0018))*np.exp(-t*(1+.46*h))
    v*=(-np.expm1(-t*108))*np.minimum(1,(length-t)*7)
 mix[start:start+len(t)]+=vel*v[:,None]*np.sqrt([1-pan,pan])
chords=[[38,50,57,61,66],[33,49,52,57,64],[35,50,54,59,62],[31,47,50,57,62],[38,45,54,61,64],[42,49,54,57,64],[31,47,50,57,62],[33,45,52,59,62],[35,47,54,57,62],[30,45,49,54,57],[31,47,50,57,62],[38,45,50,57,66],[31,47,50,54,62],[33,49,52,57,64],[38,45,52,57,66],[38,45,54,57,62]]
mel=[[74,76,78],[76,73],[71,69,66],[67,69],[74,76,78],[81,76],[74,71,69],[69,73],[78,81,83],[81,78],[79,78,74],[76,74],[71,74,78],[76,73],[74,69],[74]]
for i,ch in enumerate(chords):
 at=2.5*i
 for j,k in enumerate(ch):
    note(at+j*.023,k,.13 if j else .32,4.65,.2+j*.15,'pad')
 note(at,ch[0],.44,3.6,.45,'key')
 if i<15:
    for j,k in enumerate([1,2,3,4,2,3,4,3]):
        note(at+j*.3125,ch[k],(.15 if j%2 else .205)*rng.uniform(.85,1.05),2.25,.23+.12*k,'key')
 for j,key in enumerate(mel[i]):
    note(at+[.02,.96,1.59][j],key,.29 if j==0 else .22,3.25,.38,'key')
for i in range(12):
 delay=int(sr*(.045+.031*i))
 mix[delay:]+=.085*np.exp(-i*.16)*mix[:-delay,::-1]
mix*=np.minimum(1,np.arange(len(mix))[::-1]/(1.95*sr))[:,None]
a=np.tanh(mix*1.17);a*=.81/np.abs(a).max()
with wave.open('.cache/greenfilm/score.wav','wb') as out:
 out.setparams((2,2,sr,0,'NONE','NONE'))
 out.writeframes((a*32767).astype('<i2').tobytes())
