import React, { useEffect, useRef, useState } from 'react';
import { ArrowLeft, Minus, Plus, RotateCcw, Footprints, Map, ChevronUp, ChevronDown, ChevronLeft, ChevronRight } from 'lucide-react';
import { walkStops } from './campusWalk';

const outside = ['Overview', 'Courtyard', 'Pond', 'Entrance', 'Arrival', 'Admissions court', 'Bus plaza', 'Hills', 'Track', 'Dehradun', 'Street', 'Market', 'Junction', 'Parking', 'Skyline'];
const directions = [
  ['w', 'Forward', ChevronUp], ['a', 'Left', ChevronLeft],
  ['s', 'Backward', ChevronDown], ['d', 'Right', ChevronRight],
];

export default function CampusTour({ onClose }) {
  const dialog = useRef(null);
  const canvas = useRef(null);
  const viewer = useRef(null);
  const [status, setStatus] = useState('loading');
  const [roomStatus, setRoomStatus] = useState(null);
  const [view, setView] = useState('Courtyard');
  const [clock,setClock] = useState('');
  const [conditions,setConditions] = useState(()=>({
    mode:'Live',weather:'Auto',paused:window.matchMedia('(prefers-reduced-motion: reduce)').matches,
  }));
  function change(patch) {
    const next={...conditions,...patch};
    setConditions(next);
    viewer.current.setConditions(next);
  }
  const walking = walkStops.includes(view);
  const stops = walking ? walkStops : outside;

  useEffect(() => {
    const panel = dialog.current;
    const previous = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    panel.showModal();
    let closed = false;
    import('./campusViewer').then(({ createViewer }) => {
      if (closed) return;
      viewer.current = createViewer(canvas.current, setStatus, setRoomStatus, setClock);
    }).catch(() => { if (!closed) setStatus('failed'); });

    return () => {
      closed = true;
      viewer.current?.dispose();
      panel.close();
      document.body.style.overflow = previous;
    };
  }, []);

  const select = (name) => {
    viewer.current.show(name);
    setView(name);
  };
  const button = 'rounded-full bg-[#07382e] text-white p-3 shadow-lg hover:bg-[#155543]';

  return (
    <dialog ref={dialog} aria-label="Greenfield 3D campus tour" onCancel={onClose}
      className="fixed inset-0 m-0 h-dvh max-h-none w-full max-w-none overflow-hidden bg-gradient-to-b from-sky-300 via-orange-50 to-emerald-100 p-0 backdrop:bg-black">
      <canvas className="block h-full w-full touch-none" ref={canvas} aria-label={walking ? 'Drag or use the arrow keys to look around. Walk with WASD.' : '3D campus. Drag to rotate and pinch or scroll to zoom.'} />
      {status !== 'ready' && (
        <div className="absolute inset-0 flex items-end justify-center bg-cover bg-center pb-12" style={{ backgroundImage: 'url(/greenfield-preview.webp)' }}>
          <p role="status" className="mx-4 rounded-2xl bg-black/75 px-5 py-3 text-center text-white">
            {status === 'loading' ? 'Loading 3D campus…' : '3D view unavailable. Showing the campus render.'}
          </p>
        </div>
      )}
      <button onClick={onClose} className={button + ' absolute top-4 left-4 flex items-center gap-2 px-5 text-sm'}>
        <ArrowLeft size={17} /> Back to website
      </button>
      {status === 'ready' && <>
        {roomStatus && (
          <div role="status" className="absolute inset-x-0 top-28 mx-auto w-fit rounded-xl bg-black/75 px-4 py-2 text-sm text-white">
            {roomStatus === 'loading' ? 'Loading interior…' :
              <button onClick={() => select(view)}>Room details unavailable. Retry</button>}
          </div>
        )}
        <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer"
          className="absolute left-3 top-[4.4rem] rounded bg-black/60 px-2 py-1 text-[11px] text-white hover:underline">
          © OpenStreetMap contributors
        </a>
        <a href="/landscape/credits.txt" target="_blank" rel="noreferrer"
          className="absolute left-3 top-[5.9rem] rounded bg-black/60 px-2 py-1 text-[11px] text-white hover:underline">
          Copernicus DEM · Credits
        </a>
        <details className="absolute left-3 top-32 rounded-2xl bg-[#07382e]/95 text-white text-xs shadow-lg">
          <summary className="cursor-pointer px-4 py-3 font-semibold tabular-nums">
            {conditions.mode} · {clock} IST
          </summary>
          <div className="grid gap-3 px-4 pb-4 w-56">
            <label className="flex items-center justify-between">Dehradun
              <select aria-label="Dehradun time" className="rounded-lg bg-white text-[#07382e] p-2" value={conditions.mode}
                onChange={e=>change({mode:e.target.value})}>
                {['Live','Day','Sunset','Night'].map(v=><option key={v}>{v}</option>)}
              </select>
            </label>
            <label className="flex items-center justify-between">Weather
              <select aria-label="Weather" className="rounded-lg bg-white text-[#07382e] p-2" value={conditions.weather}
                onChange={e=>change({weather:e.target.value})}>
                {['Auto','Clear','Cloudy','Rain'].map(v=><option key={v}>{v}</option>)}
              </select>
            </label>
            <button className="rounded-full bg-[#f4e8cf] text-[#07382e] py-2 font-semibold"
              onClick={()=>change({paused:!conditions.paused})}>{conditions.paused?'Resume motion':'Pause motion'}</button>
            <span className="text-white/80">Local sunlight · Simulated weather</span>
          </div>
        </details>
        <button onClick={() => select(walking ? 'Overview' : view === 'Admissions court' ? 'Admissions' : 'Student entry')}
          className="absolute right-4 top-4 flex items-center gap-2 rounded-full bg-[#f4e8cf] px-4 py-3 text-sm text-[#07382e] font-semibold shadow-lg">
          {walking ? <><Map size={17}/> Outside</> : <><Footprints size={17}/> Walk</>}
        </button>
        {!walking && <div className="absolute right-4 top-20 flex flex-col gap-2">
          <button aria-label="Zoom in" className={button} onClick={() => viewer.current.zoom(0.8)}><Plus size={19}/></button>
          <button aria-label="Zoom out" className={button} onClick={() => viewer.current.zoom(1.25)}><Minus size={19}/></button>
          <button aria-label="Reset view" className={button} onClick={() => select('Courtyard')}><RotateCcw size={19}/></button>
        </div>}
        {walking && <div className="absolute left-4 bottom-24 md:bottom-28 grid grid-cols-3 gap-1 select-none">
          {directions.map(([key, label, Icon]) => (
            <button key={key} aria-label={'Move ' + label} className={button + ' touch-none first:col-start-2 first:col-end-4 first:justify-self-start active:bg-[#287760]'}
              onPointerDown={e => {
                e.currentTarget.setPointerCapture(e.pointerId);
                viewer.current.move(key, true);
              }}
              onLostPointerCapture={() => viewer.current?.move(key, false)}
              onContextMenu={e => e.preventDefault()}>
              <Icon size={20}/>
            </button>
          ))}
        </div>}
        <div className="absolute inset-x-0 bottom-4 flex flex-col items-center gap-2">
          <p className="rounded-full bg-black/65 px-4 py-1 text-xs text-white">
            {walking ? 'Drag to look · Use WASD or hold arrows to walk' : 'Drag to rotate · Pinch or scroll to zoom'}
          </p>
          <select aria-label="Choose a location" className="lg:hidden rounded-full bg-[#07382e] text-white px-6 py-3" value={view} onChange={e => select(e.target.value)}>
            {stops.map(name => <option key={name}>{name}</option>)}
          </select>
          <div className="hidden lg:flex rounded-full bg-[#07382e] p-1 shadow-xl">
            {stops.map(name => (
              <button key={name} aria-pressed={view === name} onClick={() => select(name)}
                className="rounded-full whitespace-nowrap px-1.5 xl:px-3 py-3 text-sm text-white aria-pressed:bg-[#f4e8cf] aria-pressed:text-[#07382e]">{name}</button>
            ))}
          </div>
        </div>
      </>}
    </dialog>
  );
}
