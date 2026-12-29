import React from 'react';

import styles from '../styles';
import { formatDateTime } from '../dates';


// US 182 – מועד האירוע, לכל מי שרואה את העמוד. המועד תמיד ב-fixed_datetime,
// והוא סופי באירוע עם תאריך קבוע, או אחרי שהמארגנת סגרה את הסקר.
function EventDate({ event }) {
  const pollClosed = Boolean(event.poll_closed_at);
  const pollOpen = event.date_mode === 'poll' && !pollClosed;

  // אירוע שעבר מתאריך קבוע לסקר עדיין שומר את התאריך הישן, ולכן בסקר
  // פתוח לא מציגים אותו
  const date = pollOpen ? null : event.fixed_datetime;


  return (
    <p style={styles.detailRow}>
      מועד:{' '}
      <strong>{date ? formatDateTime(date) : 'עוד לא נקבע'}</strong>{' '}

      {/* קריטריון 2: מסומן שנקבע מועד סופי ושהסקר נסגר */}
      {pollClosed && (
        <span style={styles.acceptedBadge}>מועד סופי, הסקר נסגר</span>
      )}
    </p>
  );
}

export default EventDate;
