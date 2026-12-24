import React, { useEffect, useState } from 'react';

import styles from '../styles';
import { fetchFriends } from '../api';


// US 121 קריטריון 1 – הזמנה מתוך רשימת החברים שלי, בלי להקליד מייל.
// החברים מגיעים מ-GET /api/friends (US 96), וההזמנה עצמה עוברת באותו
// endpoint של הזמנה לפי מייל, ולכן כל הבדיקות של השרת חלות גם כאן.
function FriendPicker({ token, invitedIds, onInvite, disabled }) {
  const [friends, setFriends] = useState(null);
  const [error, setError] = useState('');


  useEffect(() => {
    fetchFriends(token)
      .then(setFriends)
      .catch((requestError) => setError(requestError.message));
  }, [token]);


  // חברה שכבר הוזמנה מופיעה ברשימת המוזמנות, ולכן לא מוצעת שוב
  const available = (friends || []).filter(
    (friend) => !invitedIds.includes(friend.id)
  );


  return (
    <div style={{ marginBottom: '14px' }}>
      <span style={styles.label}>הזמנה מתוך החברים שלי</span>

      {error && (
        <p style={styles.errorText}>{error}. עדיין אפשר להזמין לפי מייל.</p>
      )}

      {!error && friends === null && <p style={styles.muted}>טוענת...</p>}

      {friends && friends.length === 0 && (
        <p style={{ ...styles.muted, margin: 0 }}>
          עדיין אין לך חברים ברשימה. אפשר להזמין לפי מייל.
        </p>
      )}

      {friends && friends.length > 0 && available.length === 0 && (
        <p style={{ ...styles.muted, margin: 0 }}>כל החברים שלך כבר הוזמנו.</p>
      )}

      {available.map((friend) => (
        <div key={friend.id} style={styles.inviteeRow}>
          <span>
            {friend.full_name}{' '}
            <span style={styles.muted}>{friend.email}</span>
          </span>
          <button
            style={styles.ghostButton}
            type="button"
            disabled={disabled}
            aria-label={`הזמנת ${friend.full_name}`}
            onClick={() => onInvite(friend.email)}
          >
            הזמנה
          </button>
        </div>
      ))}
    </div>
  );
}

export default FriendPicker;
