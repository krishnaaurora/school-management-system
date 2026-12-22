const fs=require('fs'), {spawnSync}=require('child_process');
const list=[
[0,120,'A CAMPUS TOUR','Greenfield International School'],
['Main-Gate',90,'01    /    ARRIVAL','Main entrance',1.01,1.105,.51,.46],
['Interior---Reception',90,'02    /    WELCOME','Admissions reception',1.085,1.01,.51,.43],
['Interior---Corridor',60,'03    /    ACADEMICS','The gallery',1.01,1.138,.58,.44],
['Interior---English',75,'04    /    CLASSROOMS','English',1.09,1.015,.32,.43],
['Interior---Science-lab',75,'05    /    LABORATORIES','Science',1.008,1.105,.69,.55],
['Interior---Computing-lab',90,'06    /    LABORATORIES','Computing',1.12,1.005,.33,.54],
[1,120,'07    /    OUTDOORS','Courtyard garden'],
['02---Sports-grounds',120,'08    /    SPORT','Cricket, football and athletics',1.045,1.0,.42,.61],
[2,120,'GREENFIELD INTERNATIONAL SCHOOL','Dream. Learn. Grow. Lead.']
];
let ass='[Script Info]\nScriptType: v4.00+\nPlayResX: 1280\nPlayResY: 720\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\nStyle: Main,Georgia,35,&H00F2F8FF,&H00FFFFFF,&H00000000,&H40000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n';
const time=n=>'0:00:'+('00'+(n/24).toFixed(2)).slice(-5);
let args=['-y','-loglevel','error','-filter_complex_threads','2'],filters=[],cursor=0;
list.forEach(([src,len,small,big,from,to,x,y],i)=>{
const frames=len+(i===0||i===9?4:8), idx=String(i);
let f;
if(typeof src=='number'){
args.push('-threads','1','-framerate','24','-i',src+'-%03d.jpg');
f=src===1?'scale=1280:720':'crop=954:536:326:86,scale=1280:720:flags=lanczos';
}else{
args.push('-threads','1','-i','../../Greenfield-'+src+'.png');
let z=from+'+('+to+'-'+from+')*on/'+(frames-1);
f="scale=4096:2304:flags=bicubic,format=yuv444p,zoompan=z='"+z+"':x='(iw-iw/zoom)*"+x+"':y='(ih-ih/zoom)*"+y+"':d="+frames+":s=1280x720:fps=24";
}
filters.push('['+idx+':v]'+f+',trim=end_frame='+frames+',setsar=1,format=yuv444p,settb=1/24,setpts=N[v'+i+']');
if(i)filters.push('['+(i===1?'v0':'c'+(i-1))+'][v'+i+']xfade=transition=fade:duration=0.333333:offset='+((cursor-4)/24).toFixed(6)+'[c'+i+']');
const start=cursor+(i===0?9:5),end=cursor+len-(i===9?6:5);
const line=(layer,tag,msg)=>{ass+='Dialogue: '+layer+','+time(start)+','+time(end)+',Main,,0,0,0,,{\\fad(340,305)'+tag+'}'+msg+'\n'};
if(i===0||i===9){
line(0,'\\pos(0,0)\\p1\\1c&H191E04&\\1a&H65&','m 0 0 l 1280 0 1280 720 0 720');
line(1,'\\an5\\pos(640,289)\\fnSegoe UI\\b1\\fs19\\fsp4\\1c&HA8D5F8&',small);
line(1,'\\an5\\pos(640,362)\\fs68'+(i===9?'\\i1':''),big);
line(1,'\\pos(594,431)\\p1\\1c&HA8D5F8&','m 0 0 l 92 0 92 2 0 2');
}else{
const w=[0,310,402,279,283,273,283,344,519][i];
const a=i===8?887:54,b=i===8?48:570, scale=i===8?.665:1;
const width=Math.round(w*scale),height=Math.round(102*scale);
const pos='\\pos('+a+','+b+')';
line(0,pos+'\\p1\\1c&H243907&\\1a&H16&','m 0 0 l '+width+' 0 '+width+' '+height+' 0 '+height);
line(1,pos+'\\p1\\1c&H8CC6ED&','m 0 0 l 4 0 4 '+height+' 0 '+height);
line(2,'\\pos('+(a+23*scale)+','+(b+15*scale)+')\\fnSegoe UI\\b1\\fs'+(i===8?13:16)+'\\fsp2\\1c&HA8D5F8&',small);
line(2,'\\pos('+(a+22*scale)+','+(b+40*scale)+')\\fs'+(i===8?24:35),big);
}
cursor+=len;
});
filters.push('[c9]eq=contrast=1.035:saturation=1.06,ass=titles.ass,fade=in:0:12,fade=out:938:22,format=yuv420p[out]');
fs.writeFileSync('titles.ass',ass);
fs.writeFileSync('cut.txt',filters.join(';\n'));
args.push('-i','score.wav','-filter_complex',filters.join(';'),'-map','[out]','-map','10:a','-c:v','libx264','-threads','3','-preset','veryfast','-crf','16','-c:a','aac','-b:a','192k','-t','40','-movflags','+faststart','-metadata','title=Greenfield International School | A Campus Tour','../../Greenfield-Campus-Tour.mp4');
const r=spawnSync('ffmpeg',args,{stdio:'inherit'});process.exit(r.status??1)
