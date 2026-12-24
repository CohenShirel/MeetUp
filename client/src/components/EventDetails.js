import React, { useEffect, useState } from 'react';

import styles from '../styles';
import { fetchEvent } from '../api';


// US 113 – עמוד פרטי אירוע
function EventDetails({ token, eventId, onBack }) {
  const [event, setEvent] = useState(null);
  const [error, setError] = useState('');


  useEffect(() => {
    fetchEvent(eventId, token)
      .then(setEvent)
      .catch((requestError) => setError(requestError.message));
  }, [eventId, token]);


  return (
    <section style={styles.wideCard}>
      {error && <p style={styles.errorText}>{error}</p>}

      {!error && !event && <p style={styles.muted}>טוענת...</p>}

      {event && (
        <>
          <p style={styles.eyebrow}>
            {event.is_organizer ? 'את המארגנת של האירוע' : 'אירוע'}
          </p>

          <h2 style={styles.sectionTitle}>
            {event.name}{' '}
            {event.status === 'cancelled' && (
              <span style={styles.cancelledBadge}>מבוטל</span>
            )}
          </h2>

          <div style={styles.pageSpacer} />

          <p style={styles.eventDescription}>{event.description}</p>
        </>
      )}

      <div style={styles.buttonRow}>
        <button style={styles.ghostButton} type="button" onClick={onBack}>
          חזרה לאירועים שלי
        </button>
      </div>
    </section>
  );
}

export default EventDetails;
