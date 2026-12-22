"""Export local vehicle prototypes using the original street generator."""
import json
from pathlib import Path
from vehicles import vehicle

def frame(a,b):
    return (lambda x,y,z: (round(x,4),round(z,4),round(y,4))),None,None,None

cars=[]
for variant in range(3):
    faces=[]
    def face(points,tone,kind):
        faces.append([tone,points])
    vehicle((0,0),(1,0),'paint',variant,frame,face)
    cars.append(faces)
out=Path(__file__).resolve().parents[2]/'frontend/public/landscape/traffic.json'
street=json.loads((Path(__file__).resolve().parents[3]/'.cache/street-mesh.json').read_text())
lamps=[[round(sum(a)/len(a),2) for a in list(zip(*pts))[:2]]
       for tint,pts in street['Details'] if tint=='f7ebbf' and pts[0][2]==6]
out.write_text(json.dumps(dict(cars=cars,lamps=lamps),separators=(',',':')))
