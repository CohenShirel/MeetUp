import React, { useEffect, useState } from 'react';

import styles from '../styles';
import EventCard from './EventCard';
import { pick } from '../texts';
import { fetchMyEvents } from '../api';


// US 134 קריטריון 1 – ארבע אפשרויות הסינון, לפי הסדר שבקריטריון.
// US 91 קריטריון 3 – שם המסנן השני מנוסח בלשון הפנייה שנבחרה.
function filtersFor(salutation) {
  return [
    { value: 'all', label: 'כל האירועים' },
    {
      value: 'organizer',
      label: pick(
        salutation,
        'אירועים שאני מארגנת',
        'אירועים שאני מארגן'
      )
    },
    { value: 'standalone', label: 'אירועים עצמאיים' },
    { value: 'groups', label: 'אירועי קבוצות' }
  ];
}


// US 134 קריטריונים 3–6 – האם האירוע שייך למסנן שנבחר.
// הרשימה שנטענה כוללת רק אירועים שמותר למשתמשת לראות, ולכן כל
// המסננים מציגים רק אותם, בהתאם לקריטריון 7.
function matchesFilter(event, filter) {
  const groupCount = (event.group_names || []).length;

  if (filter === 'organizer') {
    return Boolean(event.is_organizer);
  }

  if (filter === 'standalone') {
    return groupCount === 0;
  }

  if (filter === 'groups') {
    return groupCount > 0;
  }

  return true;
}


// US 133 קריטריונים 2 ו-5 – ההשוואה היא לשם האירוע בלבד,
// ולא לתיאור או למיקום
function matchesSearch(event, search) {
  return String(event.name || '').toLowerCase().includes(search);
}


// US 132 – מסך "האירועים שלי"
// US 113 – כשמועבר onCreate, מוצג גם כפתור ליצירת אירוע
// US 133 – חיפוש אירוע לפי שם, מתוך הרשימה שכבר נטענה
// US 134 – סינון האירועים, שפועל יחד עם החיפוש
function MyEvents({ token, salutation, onOpenEvent, onCreate }) {
  const [events, setEvents] = useState(null);
  const [error, setError] = useState('');
  const [query, setQuery] = useState('');
  const [filter, setFilter] = useState('all');


  useEffect(() => {
    let isMounted = true;

    fetchMyEvents(token)
      .then((data) => {
        if (isMounted) {
          setEvents(data);
          setError('');
        }
      })
      .catch((requestError) => {
        if (isMounted) {
          setError(requestError.message);
        }
      });

    return () => {
      isMounted = false;
    };
  }, [token]);


  const search = query.trim().toLowerCase();
  const loaded = events !== null;
  const filters = filtersFor(salutation);

  // קריטריון 2 של 134: מסנן אחד פעיל בכל פעם, והחיפוש פועל יחד איתו
  const inFilter = (events || []).filter(
    (event) => matchesFilter(event, filter)
  );

  const matches = inFilter.filter((event) => matchesSearch(event, search));

  const hasEvents = loaded && events.length > 0;
  const noSearchResult = hasEvents && search !== '' && matches.length === 0;
  const emptyFilter =
    hasEvents && search === '' && filter !== 'all' && matches.length === 0;


  return (
    <section style={styles.wideCard}>
      <p style={styles.eyebrow}>הלוח שלי</p>

      <div style={styles.sectionHeader}>
        <h2 style={{ ...styles.sectionTitle, margin: 0 }}>האירועים שלי</h2>

        {/* US 113 קריטריון קבלה 1: בחירה באפשרות ליצירת אירוע */}
        {onCreate && (
          <button
            type="button"
            style={styles.smallPrimaryButton}
            onClick={onCreate}
          >
            + אירוע חדש
          </button>
        )}
      </div>

      <p style={styles.sectionSubtitle}>
        {pick(
          salutation,
          'אירועים שאת מארגנת, ואירועים שאישרת אליהם הזמנה',
          'אירועים שאתה מארגן, ואירועים שאישרת אליהם הזמנה'
        )}
      </p>

      {error && <p style={styles.errorText}>{error}</p>}

      {!error && !loaded && (
        <p style={styles.muted}>האירועים נטענים...</p>
      )}

      {/* US 133 קריטריון 1 ו-US 134 קריטריון 1: שדה החיפוש והמסננים
          מוצגים במסך האירועים */}
      {loaded && !error && (
        <>
          <label style={styles.label} htmlFor="event-search">
            חיפוש אירוע לפי שם
          </label>

          <input
            id="event-search"
            type="search"
            value={query}
            placeholder="שם האירוע"
            style={styles.input}
            onChange={(changeEvent) => setQuery(changeEvent.target.value)}
          />

          <div
            role="group"
            aria-label="סינון אירועים"
            style={filterStyles.row}
          >
            {filters.map((option) => {
              const isActive = option.value === filter;

              return (
                <button
                  key={option.value}
                  type="button"
                  aria-pressed={isActive}
                  style={{
                    ...filterStyles.button,
                    ...(isActive ? filterStyles.activeButton : {})
                  }}
                  onClick={() => setFilter(option.value)}
                >
                  {option.label}
                </button>
              );
            })}
          </div>
        </>
      )}

      {/* קריטריון קבלה 7 של 132: מצב ריק ברור */}
      {loaded && events.length === 0 && (
        <p style={styles.message}>
          {pick(
            salutation,
            'עדיין אין לך אירועים. אירוע שתארגני או שתאשרי אליו הזמנה יופיע כאן.',
            'עדיין אין לך אירועים. אירוע שתארגן או שתאשר אליו הזמנה יופיע כאן.'
          )}
        </p>
      )}

      {/* US 133 – הודעה כשהחיפוש לא מצא אירוע */}
      {noSearchResult && (
        <p aria-live="polite" style={styles.message}>
          לא נמצא אירוע בשם הזה. ניקוי שדה החיפוש יחזיר את כל האירועים.
        </p>
      )}

      {/* US 134 – הודעה כשאין אירועים במסנן שנבחר */}
      {emptyFilter && (
        <p aria-live="polite" style={styles.message}>
          אין אירועים במסנן הזה.
        </p>
      )}

      {/* קריטריון קבלה 8 של 132: כל אירוע מוצג ככרטיס (US 136) */}
      {matches.map((event) => (
        <EventCard
          key={event.id}
          event={event}
          salutation={salutation}
          onOpen={onOpenEvent}
        />
      ))}
    </section>
  );
}


const filterStyles = {
  row: {
    display: 'flex',
    flexWrap: 'wrap',
    gap: '8px',
    marginTop: '14px'
  },

  button: {
    minHeight: '36px',
    padding: '6px 14px',
    border: '1px solid #e3e5f0',
    borderRadius: '999px',
    background: '#ffffff',
    color: '#4a4f73',
    fontSize: '14px',
    fontFamily: 'inherit',
    cursor: 'pointer'
  },

  activeButton: {
    borderColor: '#4f46e5',
    background: '#eef0ff',
    color: '#312e81',
    fontWeight: 'bold'
  }
};


export default MyEvents;
