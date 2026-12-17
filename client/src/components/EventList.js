import React, { useEffect, useState } from 'react';

import styles from '../styles';
import { fetchMyEvents } from '../api';


// US 113 – רשימת האירועים שאני מארגנת
function EventList({ token, onCreate, onOpen }) {
  const [events, setEvents] = useState(null);
  const [error, setError] = useState('');


  useEffect(() => {
    fetchMyEvents(token)
      .then(setEvents)
      .catch((requestError) => setError(requestError.message));
  }, [token]);


  return (
    <section style={styles.wideCard}>
      <div style={styles.sectionHeader}>
        <div>
          <h2 style={styles.sectionTitle}>האירועים שלי</h2>
          <p style={{ ...styles.muted, margin: 0 }}>אירועים שאני מארגנת</p>
        </div>

        {/* קריטריון קבלה 1: בחירה באפשרות ליצירת אירוע */}
        <button style={styles.smallPrimaryButton} type="button" onClick={onCreate}>
          + אירוע חדש
        </button>
      </div>

      {error && <p style={styles.errorText}>{error}</p>}

      {!error && events === null && <p style={styles.muted}>טוענת...</p>}

      {events && events.length === 0 && (
        <p style={styles.message}>עדיין אין אירועים. אפשר ליצור את הראשון!</p>
      )}

      {events && events.map((event) => (
        <button
          key={event.id}
          style={styles.eventCard}
          type="button"
          onClick={() => onOpen(event.id)}
        >
          <p style={styles.eventCardTitle}>
            {event.name}{' '}
            {event.status === 'cancelled' && (
              <span style={styles.cancelledBadge}>מבוטל</span>
            )}
          </p>
          <span style={styles.muted}>{event.description}</span>
        </button>
      ))}
    </section>
  );
}

export default EventList;
