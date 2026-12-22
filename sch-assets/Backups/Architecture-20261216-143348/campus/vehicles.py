"""Local-metre vehicle geometry for the school perimeter and district."""
from math import sin, cos, pi

def vehicle(origin,heading,paint,variant,frame,face,local=False):
    pt,_,_,_=frame(origin,heading)
    prefix='Campus ' if local else ''
    def emit(points,tone,kind='Bodywork'):
        face(points,tone,prefix+kind)
    length,height,rear,front=[(1.05,1.43,-1.31,.57),(.94,1.53,-1.68,.63),(1.04,1.72,-1.67,.75)][variant%3]
    def p(x,y,z):
        return pt(x*length,y,z)
    def contour(a,b,width,z):
        ring=[]
        for x,y,t in [(a+.24,width-.24,pi/2),(a+.24,.24-width,pi),
                      (b-.24,.24-width,1.5*pi),(b-.24,width-.24,0)]:
            for k in range(4):
                angle=t+k*pi/6
                ring.append(p(x+.24*cos(angle),y+.24*sin(angle),z))
        return ring
    # Bevelled belt line, sloping glasshouse and roof cap.
    shape=contour(-2.06,2.06,.84,.25)
    for a,b,w,h,c in [(-2.18,2.17,.90,.39,'282b2d'),(-2.19,2.18,.91,.54,paint),
                      (-2.15,2.14,.925,.77,paint),(-2.09,2.05,.895,.87,paint),
                      (-1.91,1.37,.87,.96,paint),(-1.89,1.32,.864,.995,'191e21'),
                      (rear,front,.733,height-.074,'324c59'),
                      (rear+.05,front-.05,.727,height-.024,paint),
                      (rear+.17,front-.14,.62,height,paint)]:
        top=contour(a,b,w,h)
        for i in range(len(shape)):
            emit([shape[i-1],shape[i],top[i],top[i-1]],c,'Auto glass' if c=='324c59' else 'Bodywork')
        shape=top
    emit(shape,paint)
    def end(x,y1,y2,z1,z2,c):
        emit([p(x,y1,z1),p(x,y2,z1),p(x,y2,z2),p(x,y1,z2)],c)
    # Grille, registration recesses, bumper inserts and hatch trim.
    end(2.19,-.52,.52,.39,.70,'14181a')
    for j in range(4):
        end(2.20,-.48,.48,.41+j*.07,.426+j*.07,'777c7d')
    end(-2.20,-.36,.36,.42,.62,'383837')
    end(-2.205,-.255,.255,.45,.57,'dddcd0')
    end(2.211,-.24,.24,.45,.565,'e4e1ce')
    end(-2.18,-.66,.66,.79,.82,'a5a8a7')
    end(-2.184,-.064,.064,.71,.788,'dadcd9')
    end(-2.196,-.74,.74,.33,.39,'1a1d1e')
    for side in [-1,1]:
        def panel(x1,x2,y,z1,z2,c):
            emit([p(x1,y*side,z1),p(x2,y*side,z1),p(x2,y*side,z2),p(x1,y*side,z2)],c)
        end(-2.196,.42*side,.78*side,.586,.773,'aa1013')
        end(-2.199,.469*side,.75*side,.68,.71,'f06549')
        end(2.173,.51*side,.744*side,.666,.781,'d6e4e8')
        end(2.179,.56*side,.736*side,.738,.768,'fffbda')
        panel(-1.08,1.08,.921,.32,.37,'21252b')
        panel(-.35,-.333,.93,.38,.82,'373737')
        for x in [-.91,-.16]:
            panel(x,x+.198,.928,.765,.802,'a5a6a1')
        for x in [-.33,rear+.32]:
            emit([p(x,.87*side,.98),p(x+.083,.87*side,.98),
                  p(x+.083,.74*side,height-.06),p(x,.74*side,height-.06)],'151d22')
        panel(.77,1.03,1.015,.995,1.097,paint)
        emit([p(.77,side*.84,1),p(.77,side*1.015,1),p(1.03,side*1.015,1),p(1.03,side*.84,1)],'272729')
        for x in [-1.37,1.38]:
            def wheel(r,y,t):
                return p(x+r*cos(t)/length,y*side,.417+r*sin(t))
            for r,y,c in [(.369,.933,'141516'),(.34,.959,'252729'),(.231,.967,'b2b8bd'),(.19,.972,'33383c'),(.066,.981,'9ea2a3')]:
                emit([wheel(r,y,i*pi/10) for i in range(20)],c)
            for i in range(20):
                a,b=i*pi/10,(i+1)*pi/10
                emit([wheel(.34,.959,a),wheel(.34,.959,b),wheel(.34,.70,b),wheel(.34,.70,a)],'1f2021')
            for i in range(6):
                a=i*pi/3
                emit([wheel(.058,.984,a-.25),wheel(.21,.984,a),wheel(.21,.984,a+.16),wheel(.058,.984,a+.25)],'c1c3c2')
    emit([p(x,y,.1) for x,y in [(-2,-.86),(2,-.86),(2,.86),(-2,.86)]],'212124')

def campus_cars(frame,face):
    # Match the original 14 vehicle centres and keep left-hand traffic.
    sites=[(-25,-74),(101,-70),(-14,-74),(119,13),(123,-40),(12,-70),(43,-74),
           (61,-70),(73,-74),(96,-29),(90,-29),(27,-27),(-86,-70),(-90,75)]
    for i,(x,y) in enumerate(sites):
        direction=(x,y+(1 if x==119 else -1)) if x in [119,123] else (x+(1 if y in [-70,-27] else -1),y)
        vehicle((x,y),direction,['c8c6bb','844332','365366','e2e1dd','42504b'][i%5],i,frame,face,True)
