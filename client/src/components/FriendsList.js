import React from 'react';

import styles from '../styles';
import Avatar from './Avatar';


// תאריך תחילת החברות בפורמט קצר בעברית
function formatSince(value) {
  const date = value ? new Date(value) : null;

  if (!date || Number.isNaN(date.getTime())) {
    return '';
  }

  return date.toLocaleDateString('he-IL', {
    day: 'numeric',
    month: 'long',
    year: 'numeric'
  });
}


// US 96 / Task 231 – רשימת החברים במסך קשרי החברות
function FriendsList({ friends, isLoading, error }) {
  const isEmpty = !isLoading && !error && friends.length === 0;

  return (
    <section style={styles.wideCard}>
      <h2 style={styles.sectionTitle}>
        החברים שלי
        {friends.length > 0 && (
          <span style={{ ...styles.badge, marginRight: '8px' }}>
            {friends.length}
          </span>
        )}
      </h2>

      <p style={styles.sectionSubtitle}>
        מי שאישרה את הבקשה שלך, ומי שאת הבקשה שלה אישרת
      </p>

      {isLoading && <p style={styles.muted}>טוען את רשימת החברים...</p>}

      {error && <p style={styles.errorText}>{error}</p>}

      {/* הודעה כאשר הרשימה ריקה */}
      {isEmpty && (
        <div style={listStyles.empty}>
          <p style={listStyles.emptyTitle}>עדיין אין חברים ברשימה</p>

          <p style={styles.muted}>
            אפשר לחפש משתמשת לפי כתובת הדוא"ל ולשלוח לה בקשת חברות.
            אחרי שהיא תאשר, היא תופיע כאן.
          </p>
        </div>
      )}

      {friends.map((friend) => {
        const since = formatSince(friend.friends_since);

        return (
          <div key={friend.friendship_id} style={styles.resultCard}>
            <Avatar fullName={friend.full_name} />

            <div style={{ flex: 1 }}>
              <p style={styles.detailRow}>
                <strong>{friend.full_name}</strong>
                {friend.username && (
                  <span style={styles.muted}> · @{friend.username}</span>
                )}
              </p>

              <p style={{ ...styles.detailRow, ...styles.muted }}>
                {friend.email}
              </p>
            </div>

            {since && (
              <span style={{ ...styles.muted, whiteSpace: 'nowrap' }}>
                חברות מאז {since}
              </span>
            )}
          </div>
        );
      })}
    </section>
  );
}


const listStyles = {
  empty: {
    marginTop: '8px',
    padding: '24px 16px',
    borderRadius: '14px',
    border: '1px dashed #e3e5f0',
    background: '#fbfbfe',
    textAlign: 'center'
  },

  emptyTitle: {
    margin: '0 0 6px',
    fontWeight: 'bold',
    color: '#4a4f73'
  }
};

export default FriendsList;
