import React, { useState } from 'react';
import { ArrowLeft, ArrowRight, ArrowUpRight, Box } from 'lucide-react';
import { CAMPUS_SPACES, SCHOOL_INFO } from '../../../data/schoolData';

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
      className="relative isolate flex min-h-screen supports-[height:100dvh]:min-h-dvh flex-col overflow-hidden bg-ivory pt-20 text-forest-950">
      <div className="absolute inset-0 -z-10">
        {available.map((photo, i) => (
          <img key={photo.src} src={photo.src} alt={photo.alt}
            fetchPriority={i === 0 ? 'high' : 'low'}
            aria-hidden={photo !== current}
            onError={() => setFailed(list => [...list, photo.src])}
            className={`absolute inset-0 h-full w-full object-cover transition-opacity duration-700 motion-reduce:transition-none ${photo === current ? 'opacity-100' : 'opacity-0'}`}
            style={{ objectPosition: photo.focus }} />
        ))}
        <div className="absolute inset-x-0 top-0 h-36 bg-gradient-to-b from-ivory/90 via-ivory/60 to-transparent" />
      </div>

      <div className="mx-auto flex w-full max-w-6xl flex-1 flex-col justify-end px-4 pb-5 pt-14 sm:px-8 sm:pb-9">
        <div className="w-full max-w-[27rem] bg-ivory/95 px-5 pt-5 sm:px-8 sm:pt-7">
          <h1 className="font-semibold leading-[1.08] tracking-[-0.025em] text-[clamp(2rem,8.6vw,3.25rem)] md:text-[clamp(2.5rem,4vw,3.5rem)]">
            Dream. Learn.<br />
            <em className="font-medium text-forest-800">Grow. Lead.</em>
          </h1>
          <p className="mt-3 max-w-[23rem] text-sm leading-relaxed text-charcoal-700 sm:text-[15px]">
            Across our 15-acre campus, students build robots, take the stage and find their place on the team.
          </p>
          <div className="mt-5 mb-5 flex flex-wrap gap-x-4 gap-y-1">
            <button type="button" aria-haspopup="dialog" onClick={onOpenTour}
              className="group inline-flex min-h-11 items-center gap-2 rounded-md bg-forest-900 px-2 min-[365px]:px-3.5 text-xs sm:px-4 sm:text-[13px] font-bold text-white transition-colors hover:bg-forest-800">
              <Box size={17} aria-hidden="true" className="hidden min-[355px]:block" /> Explore Campus in 3D
              <ArrowRight size={15} aria-hidden="true" className="hidden transition-transform motion-safe:group-hover:translate-x-0.5 sm:block" />
            </button>
            <button type="button" onClick={onOpenAdmissions}
              className="inline-flex min-h-11 items-center gap-1 text-xs sm:text-[13px] font-bold hover:underline underline-offset-4">
              Admissions <ArrowUpRight size={15} aria-hidden="true" className="hidden min-[340px]:block" />
            </button>
          </div>
          {available.length > 1 && (
            <div role="group" aria-label="Campus photographs" className="flex items-center border-t border-forest-900/15 py-1 sm:py-1.5">
              {[-1, 1].map(direction => (
                <button type="button" key={direction} aria-label={direction < 0 ? 'Previous photo' : 'Next photo'}
                  onClick={() => step(direction)}
                  className="grid size-11 place-items-center rounded-full transition-colors hover:bg-forest-900/10 first:-ml-3">
                  {direction < 0 ? <ArrowLeft size={17} /> : <ArrowRight size={17} />}
                </button>
              ))}
              <span aria-live="polite" aria-atomic="true" className="ml-1 flex items-center gap-2 text-[11px] sm:ml-auto sm:gap-3 sm:text-xs font-semibold">
                <span className="tabular-nums text-forest-800">0{available.indexOf(current) + 1}</span>
                <span className="h-px w-4 bg-forest-900/30 sm:w-10" />
                {current.name}
              </span>
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
