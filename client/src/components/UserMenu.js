import React, { useEffect, useState } from 'react';

import styles from '../styles';
import Avatar from './Avatar';
import { fetchMyProfile } from '../api';


// סיפור משתמש 90 – צפייה בפרופיל המשתמש מתוך תפריט המשתמש
function UserMenu({ token, user, onLogout }) {
  const [isOpen, setIsOpen] = useState(false);
  const [profile, setProfile] = useState(null);
  const [error, setError] = useState('');


  useEffect(() => {
    if (!isOpen || profile) {
      return undefined;
    }

    let isMounted = true;

    // הפרטים נשלפים לפי הטוקן בלבד, ולכן שייכים תמיד למשתמשת המחוברת
    fetchMyProfile(token)
      .then((data) => {
        if (isMounted) {
          setProfile(data);
          setError('');
        }
      })
      .catch((requestError) => {
        if (isMounted) {
          setError(requestError.message);
        }
      });

    return () => {
      isMounted = false;
    };
  }, [isOpen, profile, token]);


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
            {user.salutation === 'male' ? 'גבר' : 'אישה'}
          </span>
        </span>
      </button>

      {isOpen && (
        <div style={styles.menu}>
          {error && <p style={styles.errorText}>{error}</p>}

          {!error && !profile && (
            <p style={styles.muted}>טוען את הפרופיל...</p>
          )}

          {profile && (
            <>
              <p style={styles.detailRow}>
                <strong>{profile.full_name}</strong>{' '}
                <span style={styles.badge}>
                  {profile.salutation_badge}
                </span>
              </p>

              <p style={{ ...styles.detailRow, ...styles.muted }}>
                {profile.email}
              </p>

              <p style={styles.detailRow}>
                לשון פנייה:{' '}
                <span style={styles.badge}>
                  {profile.salutation_label}
                </span>
              </p>

              {profile.created_at && (
                <p style={{ ...styles.detailRow, ...styles.muted }}>
                  הצטרפת בתאריך{' '}
                  {new Date(profile.created_at).toLocaleDateString('he-IL')}
                </p>
              )}
            </>
          )}

          <div style={styles.menuDivider} />

          <button
            type="button"
            style={styles.ghostButton}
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
