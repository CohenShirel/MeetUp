import React from 'react';

import styles from '../styles';
import Avatar from './Avatar';


// US 94 / Task 229 – רשימת החברים, כדי לראות מי נוספה אחרי אישור
function FriendsList({ friends, isLoading, error }) {
  return (
    <section style={styles.wideCard}>
      <h2 style={styles.sectionTitle}>החברים שלי</h2>

      {isLoading && <p style={styles.muted}>טוען את רשימת החברים...</p>}

      {error && <p style={styles.errorText}>{error}</p>}

      {!isLoading && !error && friends.length === 0 && (
        <p style={styles.muted}>עדיין אין חברים ברשימה.</p>
      )}

      {friends.map((friend) => (
        <div key={friend.friendship_id} style={styles.resultCard}>
          <Avatar fullName={friend.full_name} />

          <div>
            <p style={styles.detailRow}>
              <strong>{friend.full_name}</strong>
            </p>

            <p style={{ ...styles.detailRow, ...styles.muted }}>
              {friend.email}
            </p>
          </div>
        </div>
      ))}
    </section>
  );
}

export default FriendsList;
