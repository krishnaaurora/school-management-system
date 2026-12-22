import React, { useState } from 'react';
import { ArrowDown, ArrowLeft, ArrowRight, ArrowUpRight, Box } from 'lucide-react';
import { CAMPUS_SPACES, SCHOOL_INFO } from '../../../data/schoolData';
import './Hero.css';

function SchoolSeal() {
  return (
    <div className="school-seal" aria-hidden="true">
      <svg className="school-seal-orbit" viewBox="0 0 100 100" fill="none" stroke="currentColor">
        <circle cx="50" cy="50" r="46" strokeWidth=".7" opacity=".62" />
        <circle className="school-seal-trace" cx="50" cy="50" r="49" pathLength="1" strokeWidth=".9" />
        {[0, 90, 180, 270].map(angle => (
          <path key={angle} transform={`rotate(${angle} 50 50)`} d="M50 0 52 4 50 8 48 4Z" fill="currentColor" stroke="none" />
        ))}
      </svg>
      <span className="school-seal-face">
        <img src="/gis-crest.jpg" alt="" className="size-full object-contain" />
      </span>
    </div>
  );
}

const library = CAMPUS_SPACES.find(space => space.id === 'library');
const photos = [
  { src: '/greenfield-campus-bg.jpg', name: 'Campus grounds', alt: 'The school, courtyard and sports field in the morning sun', focus: '72% center' },
  { src: '/greenfield-login-bg.jpg', name: 'Student life', alt: 'Students arriving at Greenfield International School', focus: '55% center' },
  { src: library.image, name: 'Library', alt: 'Rows of books on wooden library shelves', focus: 'center' },
];

export default function Hero({ onOpenTour, onOpenAdmissions }) {
  const [active, setActive] = useState(0);
  const [failed, setFailed] = useState([]);
  const available = photos.filter(photo => !failed.includes(photo.src));
  const current = available[active] || available[0];
  const step = direction => setActive((available.indexOf(current) + direction + available.length) % available.length);

  return (
    <section id="hero" aria-label={SCHOOL_INFO.name}
      className="relative isolate flex min-h-screen supports-[height:100dvh]:min-h-dvh flex-col overflow-hidden bg-forest-950 pt-16 text-white">
      <div className="absolute inset-0 -z-10">
        {available.map((photo, i) => (
          <img key={photo.src} src={photo.src} alt={photo.alt}
            fetchPriority={i === 0 ? 'high' : 'low'}
            aria-hidden={photo !== current}
            onError={() => setFailed(list => [...list, photo.src])}
            className={`absolute inset-0 h-full w-full object-cover transition-opacity duration-700 motion-reduce:transition-none ${photo === current ? 'opacity-100' : 'opacity-0'}`}
            style={{ objectPosition: photo.focus }} />
        ))}
        <div className="absolute inset-0 bg-[linear-gradient(0deg,rgba(3,25,21,.94),rgba(4,30,25,.73)_48%,rgba(6,28,23,.04)_86%)] md:bg-[linear-gradient(90deg,rgba(3,28,23,.88),rgba(5,32,26,.62)_32%,rgba(3,26,22,.06)_75%)]" />
        <div className="absolute inset-0 hidden bg-gradient-to-t from-[#041c18]/75 via-transparent to-transparent md:block" />
        <div className="absolute inset-x-0 top-0 h-40 bg-gradient-to-b from-[#031c18]/85 via-[#031c18]/40 to-transparent" />
      </div>

      <div className="mx-auto flex w-full max-w-6xl flex-1 flex-col justify-end px-5 pb-[clamp(1.5rem,6svh,3.5rem)] pt-8 sm:px-8 md:justify-center md:pb-6">
        <div className="mb-5 flex items-center gap-4 sm:gap-5">
          <SchoolSeal />
          <p className="school-welcome text-[10px] font-bold uppercase tracking-[0.13em] text-white sm:text-xs sm:tracking-[0.16em]">
            <span className="mb-1.5 flex items-center gap-2 text-[9px] tracking-[0.24em] text-[#f5d99d] sm:text-[10px]">
              <span aria-hidden="true" className="h-px w-7 bg-current" />Welcome to
            </span>
            {SCHOOL_INFO.name}
          </p>
        </div>
        <h1 className="text-[clamp(2.35rem,10.7vw,3.5rem)] font-semibold leading-[1.07] tracking-[-0.035em] md:text-[clamp(3.25rem,min(5.1vw,10svh),4.25rem)]">
          Dream. Learn.<br />
          <em className="font-medium text-[#f5d99d]">Grow. Lead.</em>
        </h1>
        <p className="mt-4 max-w-[27rem] text-[15px] font-medium leading-relaxed text-white/95 sm:text-base">
          Across our 15-acre campus, students build robots, take the stage and find their place on the team.
        </p>
        <div className="mt-6 flex flex-wrap gap-2 sm:gap-3">
          <button type="button" aria-haspopup="dialog" onClick={onOpenTour}
            className="group inline-flex min-h-12 items-center gap-2 rounded-full bg-[#f5d99d] px-3.5 text-xs sm:gap-2.5 sm:px-5 sm:text-[13px] font-bold text-forest-950 shadow-sm transition-colors hover:bg-[#ffeac1]">
            <Box size={18} aria-hidden="true" /> Explore Campus in 3D
            <ArrowRight size={16} aria-hidden="true" className="hidden transition-transform motion-safe:group-hover:translate-x-0.5 sm:block" />
          </button>
          <button type="button" onClick={onOpenAdmissions}
            className="inline-flex min-h-12 items-center gap-2 rounded-full border border-white/65 bg-forest-950/30 px-3.5 text-xs sm:px-5 sm:text-[13px] font-bold text-white backdrop-blur-sm transition-colors hover:bg-ivory hover:text-forest-950">
            Admissions <ArrowUpRight className="hidden min-[365px]:block" size={16} aria-hidden="true" />
          </button>
        </div>
      </div>

      <div className="relative mx-auto flex w-full max-w-6xl items-center px-5 pb-5 sm:px-8 md:pb-6">
        {available.length > 1 && (
          <div role="group" aria-label="Campus photographs" className="flex items-center gap-2">
            {[-1, 1].map(direction => (
              <button type="button" key={direction} aria-label={direction < 0 ? 'Previous photo' : 'Next photo'}
                onClick={() => step(direction)}
                className="grid size-11 place-items-center rounded-full border border-white/45 transition-colors hover:border-white hover:bg-white/15">
                {direction < 0 ? <ArrowLeft size={17} /> : <ArrowRight size={17} />}
              </button>
            ))}
            <span aria-live="polite" aria-atomic="true" className="ml-1 flex items-center gap-2 text-[11px] sm:ml-2 sm:gap-3 sm:text-xs font-semibold">
              <span className="tabular-nums text-[#f5d99d]">0{available.indexOf(current) + 1}</span>
              <span className="h-px w-4 bg-white/55 sm:w-10" />
              {current.name}
            </span>
          </div>
        )}
        <a href="#about" className="absolute left-1/2 hidden min-h-11 -translate-x-1/2 items-center gap-2 text-[10px] font-bold uppercase tracking-[0.17em] text-white/90 hover:text-white lg:inline-flex">
          Discover more <ArrowDown size={15} aria-hidden="true" />
        </a>
      </div>
    </section>
  );
}
