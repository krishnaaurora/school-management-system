import React from 'react';
import Navbar from '../../../components/layout/Navbar';
import Footer from '../../../components/layout/Footer';
import Hero from '../components/Hero';
import CampusTour from '../components/CampusTour';
import Intro from '../components/Intro';
import Leadership from '../components/Leadership';
import SpecialFeatures from '../components/SpecialFeatures';
import CampusExperience from '../components/CampusExperience';
import Contact from '../components/Contact';

export default function LandingPage({
  onOpenAdmissions,
  onOpenAssistant,
  onOpenLogin,
}) {
  const [tourOpen, setTourOpen] = React.useState(false);
  const openTour = () => setTourOpen(true);
  return (
    <div className="min-h-screen bg-ivory text-charcoal-800 font-sans relative">
      {/* Navigation */}
      <Navbar
        onOpenTour={openTour}
        onOpenAdmissions={onOpenAdmissions}
        onOpenLogin={onOpenLogin}
      />

      {/* Main Content Sections */}
      <main>
        <Hero
          onOpenTour={openTour}
          onOpenAdmissions={onOpenAdmissions}
        />

        <Intro onOpenAdmissions={onOpenAdmissions} />

        <Leadership />

        <SpecialFeatures onOpenAdmissions={onOpenAdmissions} />

        <CampusExperience />

        <Contact onOpenAdmissions={onOpenAdmissions} />
      </main>
      {tourOpen && <CampusTour onClose={() => setTourOpen(false)} />}

      {/* Footer */}
      <Footer
        onOpenAdmissions={onOpenAdmissions}
        onOpenAssistant={onOpenAssistant}
      />
    </div>
  );
}
