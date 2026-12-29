import React, { useEffect, useState } from 'react';

import EventActions from './EventActions';
import EventInvitees from './EventInvitees';
import styles from '../styles';
import { pick } from '../texts';
import { fetchEvent } from '../api';


// 404: האירוע לא קיים, או שאין אליו גישה (event_access.event_not_found)
const isNotFound = (error) => Boolean(error) && error.status === 404;


// US 113 – עמוד פרטי אירוע
// US 126 – רק המארגנת ומי שאישרה הזמנה רואות אותו. לכל השאר השרת מחזיר 404
function EventDetails({ token, salutation, eventId, onBack, onEdit }) {
  const [event, setEvent] = useState(null);
  const [error, setError] = useState(null);


  useEffect(() => {
    fetchEvent(eventId, token)
      .then(setEvent)
      .catch(setError);
  }, [eventId, token]);


  // 404 גם אחרי שהאירוע נטען (למשל עריכה של אירוע שנמחק): מסתירים את הפרטים
  const showError = (requestError) => {
    if (isNotFound(requestError)) {
      setEvent(null);
    }
    setError(requestError);
  };


  // אחרי פעולה שהצליחה: האירוע המעודכן, בלי שגיאה מפעולה קודמת
  const showEvent = (updatedEvent) => {
    setEvent(updatedEvent);
    setError(null);
  };


  return (
    <section style={styles.wideCard}>
      {/* US 126 קריטריונים 3 ו-6: בלי גישה רואים רק שהאירוע לא נמצא, בלי שום פרט */}
      {isNotFound(error) && (
        <>
          <h2 style={styles.sectionTitle}>האירוע לא נמצא</h2>
          <p style={styles.muted}>
            ייתכן שהאירוע נמחק או בוטל, או שאין לך גישה אליו.
            אם הוזמנת, צריך קודם לאשר את ההזמנה.
          </p>
        </>
      )}

      {error && !isNotFound(error) && (
        <p style={styles.errorText}>{error.message}</p>
      )}

      {!error && !event && (
        <p style={styles.muted}>פרטי האירוע נטענים...</p>
      )}

      {event && (
        <>
          <p style={styles.eyebrow}>
            {event.is_organizer
              ? pick(
                  salutation,
                  'את המארגנת של האירוע',
                  'אתה המארגן של האירוע'
                )
              : pick(salutation, 'את משתתפת באירוע', 'אתה משתתף באירוע')}
          </p>

          <h2 style={styles.sectionTitle}>
            {event.name}{' '}
            {event.status === 'cancelled' && (
              <span style={styles.cancelledBadge}>מבוטל</span>
            )}
          </h2>

          {/* US 114 קריטריון קבלה 4: הקבוצות שהאירוע משויך אליהן */}
          <div>
            {event.groups.length === 0 ? (
              <span style={styles.muted}>אירוע עצמאי</span>
            ) : (
              event.groups.map((group) => (
                <span key={group.id} style={styles.groupChip}>{group.name}</span>
              ))
            )}
          </div>

          <div style={styles.pageSpacer} />

          <p style={styles.eventDescription}>{event.description}</p>

          {/* US 121 – המארגנת מזמינה ורואה את המוזמנות. אין הזמנות לאירוע מבוטל */}
          {event.is_organizer && (
            <EventInvitees
              token={token}
              eventId={event.id}
              canInvite={event.status === 'active'}
            />
          )}
        </>
      )}

      <div style={styles.buttonRow}>
        {/* US 115 – רק המארגנת, ורק כשהאירוע לא בוטל (קריטריונים 1, 2, 8).
            US 126 קריטריון 9: משתתפת לא רואה כפתורי ניהול (וגם השרת חוסם ב-403) */}
        {event && event.is_organizer && event.status === 'active' && (
          <button
            style={styles.smallPrimaryButton}
            type="button"
            onClick={() => onEdit(event.id).catch(showError)}
          >
            עריכה
          </button>
        )}

        {/* US 116, 117 – ביטול ומחיקה: רק למארגנת. אחרי מחיקה חוזרים לרשימה */}
        {event && event.is_organizer && (
          <EventActions
            token={token}
            event={event}
            onCancelled={showEvent}
            onDeleted={onBack}
          />
        )}

        <button style={styles.ghostButton} type="button" onClick={onBack}>
          חזרה לאירועים שלי
        </button>
      </div>
    </section>
  );
}

export default EventDetails;
