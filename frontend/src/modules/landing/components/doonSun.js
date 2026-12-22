// NOAA fractional-year solar approximation. Local coordinates are east, up, south.
const rad = Math.PI / 180;
const latitude = 30.3375 * rad, longitude = 78.059;
const { sin, cos } = Math;
export const indiaMinutes = ms => ((ms / 60000 + 330) % 1440 + 1440) % 1440;
export function solarPosition(ms, mode = 'Live') {
  const local = new Date(ms + 330*60000);
  const year = local.getUTCFullYear();
  const start = Date.UTC(year,0,1);
  const days = (Date.UTC(year+1,0,1)-start)/86400000;
  const day = Math.floor((local.getTime()-start)/86400000);
  const g = 2*Math.PI*(day+(indiaMinutes(ms)-720)/1440)/days;
  const eq = 229.18*(.000075+.001868*cos(g)-.032077*sin(g)-.014615*cos(2*g)-.040849*sin(2*g));
  const dec = .006918-.399912*cos(g)+.070257*sin(g)-.006758*cos(2*g)+.000907*sin(2*g)
    -.002697*cos(3*g)+.00148*sin(3*g);
  const noon = 720+330-4*longitude-eq;
  const sunset = noon + 4*Math.acos(-Math.tan(latitude)*Math.tan(dec))/rad;
  const minute = ({Day:noon, Sunset:sunset-9, Night:1320})[mode] ?? indiaMinutes(ms);
  const angle = (minute-noon)*rad/4;
  const y = sin(latitude)*sin(dec)+cos(latitude)*cos(dec)*cos(angle);
  const x = -cos(dec)*sin(angle);
  const z = sin(latitude)*cos(dec)*cos(angle)-cos(latitude)*sin(dec);
  return {x,y,z,minute,sunset};
}
