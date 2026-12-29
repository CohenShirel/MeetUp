import React, { useEffect, useState } from 'react';

import styles from '../styles';
import EventCard from './EventCard';
import { fetchMyEvents } from '../api';


// US 132 – מסך "האירועים שלי"
// US 113 – כשמועבר onCreate, מוצג גם כפתור ליצירת אירוע
// US 133 – חיפוש אירוע לפי שם, מתוך הרשימה שכבר נטענה
function MyEvents({ token, onOpenEvent, onCreate }) {
  const [events, setEvents] = useState(null);
  const [error, setError] = useState('');
  const [query, setQuery] = useState('');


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


  // US 133 – הסינון הוא על השם בלבד, ולא על התיאור או המיקום
  const search = query.trim().toLowerCase();

  const matches = (events || []).filter(
    (event) => String(event.name || '').toLowerCase().includes(search)
  );

  const hasEvents = events !== null && events.length > 0;
  const noMatches = hasEvents && search !== '' && matches.length === 0;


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
        אירועים שאת מארגנת, ואירועים שאישרת אליהם הזמנה
      </p>

      {/* US 133 – שדה החיפוש מוצג רק כשיש אירועים לחפש בהם */}
      {hasEvents && (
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
        </>
      )}

      {error && <p style={styles.errorText}>{error}</p>}

      {!error && events === null && (
        <p style={styles.muted}>טוענת את האירועים...</p>
      )}

      {/* קריטריון קבלה 7: מצב ריק ברור */}
      {events && events.length === 0 && (
        <p style={styles.message}>
          עדיין אין לך אירועים. אירוע שתארגני או שתאשרי אליו הזמנה יופיע כאן.
        </p>
      )}

      {/* US 133 – הודעה כשהחיפוש לא מצא אירוע */}
      {noMatches && (
        <p aria-live="polite" style={styles.message}>
          לא נמצא אירוע בשם הזה. ניקוי שדה החיפוש יחזיר את כל האירועים.
        </p>
      )}

      {/* קריטריון קבלה 8: כל אירוע מוצג ככרטיס (US 136) */}
      {matches.map((event) => (
        <EventCard key={event.id} event={event} onOpen={onOpenEvent} />
      ))}
    </section>
  );
}


export default MyEvents;
