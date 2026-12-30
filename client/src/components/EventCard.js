import React from 'react';

import styles from '../styles';
import { pick } from '../texts';


// US 136 – כרטיס אירוע אחד ברשימת האירועים שלי
function EventCard({ event, salutation, onOpen }) {
  // קריטריון 5: מועד סופי מוצג כתאריך ושעה
  const scheduled = event.scheduled_at
    ? new Date(event.scheduled_at)
    : null;

  // קריטריון 3: אירוע משויך לקבוצות, או עצמאי
  const groups = event.group_names || [];

  return (
    <button
      type="button"
      style={cardStyles.card}
      onClick={() => onOpen && onOpen(event.id)}
    >
      <span style={cardStyles.header}>
        <span style={cardStyles.name}>{event.name}</span>

        <span style={styles.badge}>
          {event.is_organizer
            ? pick(salutation, 'מארגנת', 'מארגן')
            : pick(salutation, 'משתתפת', 'משתתף')}
        </span>

        {event.status === 'cancelled' && (
          <span style={cardStyles.cancelled}>מבוטל</span>
        )}
      </span>

      {/* קריטריון 2: תיאור האירוע */}
      {event.description && (
        <span style={cardStyles.description}>{event.description}</span>
      )}

      <span style={cardStyles.facts}>
        <span style={cardStyles.fact}>
          {groups.length > 0 ? `קבוצות: ${groups.join(', ')}` : 'אירוע עצמאי'}
        </span>

        {/* קריטריון 4: שם המארגנת */}
        {event.organizer_name && (
          <span style={cardStyles.fact}>
            מארגנת: {event.organizer_name}
          </span>
        )}

        {/* קריטריון 9: מספר המוזמנות */}
        <span style={cardStyles.fact}>
          {event.invitee_count} מוזמנות
        </span>

        {/* קריטריון 5: מועד סופי, אם נקבע */}
        {scheduled && (
          <span style={cardStyles.fact}>
            {scheduled.toLocaleDateString('he-IL')}
            {' · '}
            {scheduled.toLocaleTimeString('he-IL', {
              hour: '2-digit',
              minute: '2-digit'
            })}
          </span>
        )}

        {/* קריטריון 6: סקר מועדים פעיל, כשאין עדיין תאריך */}
        {!scheduled && event.poll_status && (
          <span style={cardStyles.fact}>
            סקר מועדים: {event.poll_status}
          </span>
        )}

        {/* קריטריון 7: מיקום, אם נקבע */}
        {event.location && (
          <span style={cardStyles.fact}>{event.location}</span>
        )}

        {/* קריטריון 10: עלות, גם כשפעילות התשלומים כבויה */}
        {event.cost && (
          <span style={cardStyles.fact}>עלות: {event.cost}</span>
        )}
      </span>
    </button>
  );
}


const cardStyles = {
  card: {
    display: 'block',
    width: '100%',
    marginTop: '12px',
    padding: '16px',
    border: '1px solid #e3e5f0',
    borderRadius: '14px',
    background: '#fbfbfe',
    textAlign: 'right',
    fontFamily: 'inherit',
    cursor: 'pointer'
  },

  header: {
    display: 'flex',
    alignItems: 'center',
    gap: '8px',
    flexWrap: 'wrap',
    marginBottom: '6px'
  },

  name: {
    fontSize: '16px',
    fontWeight: 'bold',
    color: '#1f2347'
  },

  cancelled: {
    padding: '2px 9px',
    borderRadius: '999px',
    background: '#fee4e2',
    color: '#b42318',
    fontSize: '12px'
  },

  description: {
    display: 'block',
    marginBottom: '10px',
    color: '#4a4f73',
    fontSize: '14px'
  },

  facts: {
    display: 'flex',
    flexWrap: 'wrap',
    gap: '8px'
  },

  fact: {
    padding: '3px 10px',
    borderRadius: '999px',
    background: '#eef0f7',
    color: '#4a4f73',
    fontSize: '12px'
  }
};

export default EventCard;
