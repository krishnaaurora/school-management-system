import React, { useState } from 'react';
import { ArrowLeft, ArrowRight, ArrowUpRight, Box } from 'lucide-react';
import { CAMPUS_SPACES, SCHOOL_INFO } from '../../../data/schoolData';
import SchoolSeal from '../../../components/ui/SchoolSeal';

const library = CAMPUS_SPACES.find(space => space.id === 'library');
const photos = [
  { src: '/greenfield-campus-bg.jpg', name: 'Campus grounds', alt: 'The school, courtyard and sports field in the morning sun', focus: '68% top' },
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
      className="relative isolate flex min-h-screen supports-[height:100dvh]:min-h-dvh flex-col overflow-hidden bg-ivory pt-16 text-forest-950">
      <div className="absolute inset-0 -z-10">
        {available.map((photo, i) => (
          <img key={photo.src} src={photo.src} alt={photo.alt}
            fetchPriority={i === 0 ? 'high' : 'low'}
            aria-hidden={photo !== current}
            onError={() => setFailed(list => [...list, photo.src])}
            className={`absolute inset-0 h-full w-full object-cover transition-opacity duration-700 motion-reduce:transition-none ${photo === current ? 'opacity-100' : 'opacity-0'}`}
            style={{ objectPosition: photo.focus }} />
        ))}
        <div className="absolute inset-0 bg-[linear-gradient(to_bottom,rgba(255,252,244,.92),transparent_28%),radial-gradient(ellipse_max(50%,340px)_50%_at_50%_49%,rgba(255,251,239,.78),rgba(255,251,239,.64)_46%,transparent_100%)]" />
      </div>

      <div className="flex flex-1 flex-col items-center justify-center px-3 py-5 text-center">
        <SchoolSeal />
        <p className="mt-[3svh] rounded-full bg-forest-900 px-3 py-1.5 text-[clamp(8px,2.25vw,11px)] uppercase tracking-[.13em] sm:tracking-[.18em] sm:px-5 font-bold text-ivory">
          Welcome to Greenfield International School
        </p>
        <h1 className="mt-3 font-semibold leading-[1.1] tracking-[-.035em] text-[clamp(2rem,4.2vw,4.25rem)] max-sm:max-w-[7em]">
          Dream. Learn. <em className="font-medium">Grow.</em> Lead.
        </h1>
        <div className="mt-[4svh] flex flex-wrap justify-center gap-2 sm:gap-3">
          <button type="button" aria-haspopup="dialog" onClick={onOpenTour}
            className="group inline-flex min-h-11 items-center gap-2 rounded-md bg-forest-900 px-3 text-xs sm:px-5 sm:text-sm font-bold text-white transition-colors hover:bg-forest-800">
            <Box size={17} aria-hidden="true" className="hidden min-[355px]:block" /> Explore Campus in 3D
            <ArrowRight size={15} aria-hidden="true" className="hidden transition-transform motion-safe:group-hover:translate-x-0.5 sm:block" />
          </button>
          <button type="button" onClick={onOpenAdmissions}
            className="inline-flex min-h-11 items-center gap-1 rounded-md bg-ivory px-3 sm:px-5 text-xs sm:text-[13px] font-bold hover:underline underline-offset-4">
            Admissions <ArrowUpRight size={15} aria-hidden="true" className="hidden min-[340px]:block" />
          </button>
        </div>
      </div>
      <div className="flex h-20 items-center pl-4 sm:pl-8">
        {available.length > 1 && (
          <div role="group" aria-label="Campus photographs" className="flex items-center rounded-md bg-ivory/95 px-3">
            {[-1, 1].map(direction => (
              <button type="button" key={direction} aria-label={direction < 0 ? 'Previous photo' : 'Next photo'}
                onClick={() => step(direction)}
                className="grid size-11 place-items-center rounded-full transition-colors hover:bg-forest-900/10 first:-ml-3 last:-mr-3 sm:last:mr-0">
                {direction < 0 ? <ArrowLeft size={17} /> : <ArrowRight size={17} />}
              </button>
            ))}
            <span aria-live="polite" aria-atomic="true" className="sr-only sm:not-sr-only sm:flex items-center gap-2 text-[11px] sm:ml-auto sm:gap-3 sm:text-xs font-semibold">
              <span className="tabular-nums text-forest-800">0{available.indexOf(current) + 1}</span>
              <span className="h-px w-4 bg-forest-900/30 sm:w-10" />
              {current.name}
            </span>
          </div>
        )}
      </div>
    </section>
  );
}
