import React, { useEffect, useState } from 'react';

import styles from '../styles';
import { pick } from '../texts';
import { acceptInvitation, fetchMyInvitations } from '../api';


// US 125 – ההזמנות שלי שממתינות לאישור.
// לפני האישור רואים רק את שם האירוע ואת שם המארגנת (קריטריון 6).
// אחרי האישור עוברים מיד לעמוד האירוע (קריטריון 4).
function MyInvitations({ token, salutation, onAccepted }) {
  const [invitations, setInvitations] = useState(null);
  const [error, setError] = useState('');
  const [acceptingId, setAcceptingId] = useState(null);


  useEffect(() => {
    fetchMyInvitations(token)
      .then(setInvitations)
      .catch((requestError) => setError(requestError.message));
  }, [token]);


  // קריטריונים 1 ו-2: כל מוזמנת מאשרת את ההזמנה שלה בעצמה
  const accept = async (eventId) => {
    setError('');
    setAcceptingId(eventId);

    try {
      await acceptInvitation(eventId, token);
      onAccepted(eventId);

    } catch (requestError) {
      setError(requestError.message);
      setAcceptingId(null);

      // האירוע בוטל או שההזמנה הוסרה בינתיים: ההזמנה כבר לא רלוונטית
      if (requestError.status === 404) {
        setInvitations((current) =>
          (current || []).filter((invitation) => invitation.event_id !== eventId)
        );
      }
    }
  };


  // בלי הזמנות ממתינות לא מציגים כלום, כדי לא להעמיס על המסך
  if (!error && (invitations === null || invitations.length === 0)) {
    return null;
  }


  return (
    <section style={{ ...styles.wideCard, marginBottom: '24px' }}>
      <h2 style={styles.sectionTitle}>ההזמנות שלי</h2>
      <p style={{ ...styles.muted, marginTop: 0 }}>
        {pick(
          salutation,
          'אחרי האישור האירוע ייפתח בפנייך ויופיע ברשימת האירועים שלך',
          'אחרי האישור האירוע ייפתח בפניך ויופיע ברשימת האירועים שלך'
        )}
      </p>

      {error && <p style={styles.errorText}>{error}</p>}

      {invitations && invitations.map((invitation) => (
        <div key={invitation.event_id} style={styles.inviteeRow}>
          <span>
            <strong>{invitation.event_name}</strong>{' '}
            <span style={styles.muted}>מאת {invitation.organizer_name}</span>
          </span>

          <button
            style={styles.smallPrimaryButton}
            type="button"
            disabled={acceptingId !== null}
            onClick={() => accept(invitation.event_id)}
          >
            {acceptingId === invitation.event_id ? 'מאשרת...' : 'אישור ההזמנה'}
          </button>
        </div>
      ))}
    </section>
  );
}

export default MyInvitations;
