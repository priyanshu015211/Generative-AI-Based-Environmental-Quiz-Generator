import { BookOpen, GraduationCap, School } from 'lucide-react';
import AcademicProfile from './AcademicProfile.jsx';
import SchoolCurriculum from './SchoolCurriculum.jsx';
import CollegeCurriculum from './CollegeCurriculum.jsx';

const TABS = [
  { id: 'curriculum', label: 'Academic profile', icon: BookOpen },
  { id: 'school-curriculum', label: 'School EVS', icon: School },
  { id: 'college-curriculum', label: 'College EVS', icon: GraduationCap },
];

function CurriculumView({
  section = 'curriculum',
  curriculum,
  educationOptions,
  profile,
  onProfileSaved,
  onClearProfile,
  onNavigate,
  initialEducationSystem = 'UNIVERSITY',
  evsOptions,
  evsOptionsLoading = false,
  evsOptionsError = '',
  onStartTopic,
}) {
  function openProfile(educationSystem) {
    onNavigate('curriculum', { educationSystem });
  }

  return (
    <>
      <nav className="curriculum-tabs" aria-label="Academic sections">
        {TABS.map(({ id, label, icon: Icon }) => (
          <button
            type="button"
            key={id}
            className={`curriculum-tab ${section === id ? 'active' : ''}`}
            onClick={() => onNavigate(id)}
            aria-current={section === id ? 'page' : undefined}
          >
            <Icon size={16} />
            <span>{label}</span>
          </button>
        ))}
      </nav>

      {section === 'curriculum' && (
        <AcademicProfile
          curriculum={curriculum}
          educationOptions={educationOptions}
          profile={profile}
          initialEducationSystem={initialEducationSystem}
          onProfileSaved={onProfileSaved}
        />
      )}

      {section === 'school-curriculum' && (
        <SchoolCurriculum
          profile={profile}
          onOpenProfile={openProfile}
          onClearProfile={onClearProfile}
          evsOptions={evsOptions}
          loading={evsOptionsLoading}
          error={evsOptionsError}
          onStartTopic={onStartTopic}
        />
      )}

      {section === 'college-curriculum' && (
        <CollegeCurriculum profile={profile} onOpenProfile={openProfile} onClearProfile={onClearProfile} evsOptions={evsOptions} loading={evsOptionsLoading} error={evsOptionsError} onStartTopic={onStartTopic} />
      )}
    </>
  );
}

export default CurriculumView;
