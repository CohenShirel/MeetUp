import React, { useEffect, useState } from 'react';

import styles from '../styles';
import EventCard from './EventCard';
import { fetchMyEvents } from '../api';


// US 132 – מסך "האירועים שלי"
function MyEvents({ token, onOpenEvent }) {
  const [events, setEvents] = useState(null);
  const [error, setError] = useState('');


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


  return (
    <section style={styles.wideCard}>
      <p style={styles.eyebrow}>הלוח שלי</p>

      <h2 style={styles.sectionTitle}>האירועים שלי</h2>

      <p style={styles.sectionSubtitle}>
        אירועים שאת מארגנת, ואירועים שאישרת אליהם הזמנה
      </p>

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

      {/* קריטריון קבלה 8: כל אירוע מוצג ככרטיס (US 136) */}
      {events && events.map((event) => (
        <EventCard key={event.id} event={event} onOpen={onOpenEvent} />
      ))}
    </section>
  );
}


export default MyEvents;
