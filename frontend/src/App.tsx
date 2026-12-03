import { useState } from 'react';
import { MotionConfig } from 'framer-motion';
import { AuthProvider, useAuth } from './context/AuthContext';
import { NAV_ITEMS, Sidebar } from './components/Sidebar';
import { TopBar } from './components/TopBar';
import { LoadingCard } from './components/Feedback';
import { AuthPage } from './pages/AuthPage';
import { OverviewPage } from './pages/OverviewPage';
import { CreatorDNAPage } from './pages/CreatorDNAPage';
import { TrendIntelligencePage } from './pages/TrendIntelligencePage';
import { ContentXRayPage } from './pages/ContentXRayPage';
import { ContentRepurposingPage } from './pages/ContentRepurposingPage';
import { AudienceIntelligencePage } from './pages/AudienceIntelligencePage';
import { ContentGapFinderPage } from './pages/ContentGapFinderPage';
import { HookDoctorPage } from './pages/HookDoctorPage';
import { MultilingualStudioPage } from './pages/MultilingualStudioPage';
import { CollaborationMatcherPage } from './pages/CollaborationMatcherPage';
import { DigitalTwinPage } from './pages/DigitalTwinPage';
import { SettingsPage } from './pages/SettingsPage';
import type { NavSection } from './types';

function WorkspaceShell() {
  const { auth, loading } = useAuth();
  const [section, setSection] = useState<NavSection>('overview');
  const [mobileOpen, setMobileOpen] = useState(false);

  if (loading) {
    return (
      <div className="min-h-screen bg-[#0B0C10] flex items-center justify-center p-4">
        <div className="w-full max-w-sm">
          <LoadingCard label="Initialising CreatorMind AI..." />
        </div>
      </div>
    );
  }

  if (!auth?.authenticated) {
    return <AuthPage />;
  }

  const currentNav = NAV_ITEMS.find((n) => n.id === section);

  const renderSection = () => {
    switch (section) {
      case 'overview':
        return <OverviewPage onNavigate={setSection} />;
      case 'creator-dna':
        return <CreatorDNAPage />;
      case 'trends':
        return <TrendIntelligencePage />;
      case 'content-xray':
        return <ContentXRayPage />;
      case 'repurposing':
        return <ContentRepurposingPage />;
      case 'audience':
        return <AudienceIntelligencePage />;
      case 'content-gaps':
        return <ContentGapFinderPage />;
      case 'hook-doctor':
        return <HookDoctorPage />;
      case 'multilingual':
        return <MultilingualStudioPage />;
      case 'collaborations':
        return <CollaborationMatcherPage />;
      case 'digital-twin':
        return <DigitalTwinPage />;
      case 'settings':
        return <SettingsPage />;
    }
  };

  return (
    <div className="min-h-screen bg-[#0B0C10] text-zinc-100 flex">
      <Sidebar
        active={section}
        onSelect={setSection}
        mobileOpen={mobileOpen}
        onCloseMobile={() => setMobileOpen(false)}
      />
      <div className="flex-1 min-w-0 flex flex-col">
        <TopBar
          title={currentNav?.label || 'CreatorMind AI'}
          onOpenMobile={() => setMobileOpen(true)}
        />
        <main className="flex-1 p-4 sm:p-6 max-w-7xl w-full mx-auto">
          {renderSection()}
        </main>
      </div>
    </div>
  );
}

export default function App() {
  return (
    <MotionConfig reducedMotion="user">
      <AuthProvider>
        <WorkspaceShell />
      </AuthProvider>
    </MotionConfig>
  );
}
