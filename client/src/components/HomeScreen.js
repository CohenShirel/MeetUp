import React from 'react';

import styles from '../styles';
import { pick, youCan } from '../texts';


// US 191 – המסך הראשי, נקודת הפתיחה של סרגל הניווט
function HomeScreen({ user, onSelect }) {
  const salutation = user.salutation;

  const shortcuts = [
    {
      key: 'events',
      title: 'האירועים שלי',
      // US 91 קריטריון 3 – הקיצור מנוסח בלשון הפנייה שנבחרה
      description: pick(
        salutation,
        'אירועים שאת מארגנת או משתתפת בהם',
        'אירועים שאתה מארגן או משתתף בהם'
      )
    },
    {
      key: 'groups',
      title: 'הקבוצות שלי',
      description: 'הקבוצות שפתחת והחברות בהן'
    },
    {
      key: 'friends',
      title: 'חברים',
      description: 'חיפוש משתמשות ובקשות חברות'
    }
  ];

  return (
    <section style={styles.wideCard}>
      <p style={styles.eyebrow}>מסך ראשי</p>

      <h2 style={styles.sectionTitle}>
        {user.full_name.split(' ')[0]}, טוב לראות אותך
      </h2>

      <p style={styles.sectionSubtitle}>
        {youCan(user.salutation)} להתחיל מאחד הקיצורים האלה
      </p>

      <div style={homeStyles.grid}>
        {shortcuts.map((shortcut) => (
          <button
            key={shortcut.key}
            type="button"
            style={homeStyles.tile}
            onClick={() => onSelect(shortcut.key)}
          >
            <span style={homeStyles.title}>{shortcut.title}</span>
            <span style={styles.muted}>{shortcut.description}</span>
          </button>
        ))}
      </div>
    </section>
  );
}


const homeStyles = {
  grid: {
    display: 'flex',
    gap: '12px',
    flexWrap: 'wrap'
  },

  tile: {
    flex: '1 1 200px',
    padding: '18px',
    border: '1px solid #e3e5f0',
    borderRadius: '14px',
    background: '#fbfbfe',
    textAlign: 'right',
    fontFamily: 'inherit',
    cursor: 'pointer'
  },

  title: {
    display: 'block',
    marginBottom: '6px',
    fontSize: '16px',
    fontWeight: 'bold',
    color: '#1f2347'
  }
};

export default HomeScreen;
