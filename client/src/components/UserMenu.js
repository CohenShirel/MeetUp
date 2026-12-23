import React, { useState } from 'react';

import styles from '../styles';
import Avatar from './Avatar';
import { salutationBadge } from '../texts';


// US 90 / US 191 – תפריט המשתמשת שבראש העמוד
function UserMenu({ token, user, onLogout, onOpenProfile }) {
  const [isOpen, setIsOpen] = useState(false);


  const openProfile = () => {
    setIsOpen(false);

    if (onOpenProfile) {
      onOpenProfile();
    }
  };


  return (
    <div style={styles.menuWrapper}>
      <button
        type="button"
        aria-expanded={isOpen}
        style={styles.userChip}
        onClick={() => setIsOpen(!isOpen)}
      >
        <Avatar fullName={user.full_name} />

        <span style={styles.chipName}>
          {user.full_name.split(' ')[0]}
          <br />
          <span style={styles.muted}>
            {salutationBadge(user.salutation)}
          </span>
        </span>
      </button>

      {isOpen && (
        <div style={styles.menu}>
          <p style={styles.detailRow}>
            <strong>{user.full_name}</strong>
          </p>

          <p style={{ ...styles.detailRow, ...styles.muted }}>
            {user.email}
          </p>

          <div style={styles.menuDivider} />

          {/* US 90 קריטריון 1 – כניסה לפרופיל מתוך תפריט המשתמש */}
          <button
            type="button"
            style={{ ...styles.ghostButton, width: '100%' }}
            onClick={openProfile}
          >
            הפרופיל שלי
          </button>

          <div style={{ height: '8px' }} />

          <button
            type="button"
            style={{ ...styles.ghostButton, width: '100%' }}
            onClick={onLogout}
          >
            התנתקות מהמערכת
          </button>
        </div>
      )}
    </div>
  );
}

export default UserMenu;
