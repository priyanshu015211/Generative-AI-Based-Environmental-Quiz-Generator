import { ArrowRight, BookOpen, GraduationCap, School } from 'lucide-react';
import { SchoolProfilePreview } from './SchoolEducation.jsx';

export default function SchoolCurriculum({ profile, onOpenProfile, onClearProfile }) {
  if (profile?.education_system !== 'SCHOOL') {
    return (
      <>
        <section className="page-heading-row">
          <div>
            <div className="eyebrow">SCHOOL LEARNING PATH</div>
            <h1>School curriculum</h1>
            <p className="page-lede">Browse school subjects and chapter references independently from the college curriculum.</p>
          </div>
          <div className="catalogue-seal"><School size={17} /><span>SCHOOL<br />LEARNING</span></div>
        </section>
        <section className="panel curriculum-empty-panel">
          <div className="empty-icon"><BookOpen size={23} /></div>
          <h3>No school profile is active</h3>
          <p>Create or switch to a school profile to load the matching board, class, session and medium catalogue.</p>
          <button className="button button-primary" type="button" onClick={() => onOpenProfile('SCHOOL')}>Set up school profile <ArrowRight size={15} /></button>
        </section>
      </>
    );
  }

  return (
    <>
      <section className="page-heading-row">
        <div>
          <div className="eyebrow">SCHOOL LEARNING PATH / CURRICULUM</div>
          <h1>{profile.board_short_name} curriculum</h1>
          <p className="page-lede">Browse the imported subject, textbook and chapter references for {profile.level_label}. Coverage is shown only where source records have been imported.</p>
        </div>
        <div className="catalogue-seal"><GraduationCap size={17} /><span>SCHOOL<br />CURRICULUM</span></div>
      </section>
      <SchoolProfilePreview
        profile={profile}
        onEdit={() => onOpenProfile('SCHOOL')}
        onClearProfile={onClearProfile}
      />
    </>
  );
}
