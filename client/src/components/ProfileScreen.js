import React, { useEffect, useState } from 'react';

import styles from '../styles';
import Avatar from './Avatar';
import { fetchMyProfile } from '../api';


// US 90 – צפייה בפרופיל המשתמשת המחוברת
function ProfileScreen({ token }) {
  const [profile, setProfile] = useState(null);
  const [error, setError] = useState('');


  useEffect(() => {
    let isMounted = true;

    // הפרטים נשלפים לפי הטוקן בלבד, ולא לפי מזהה שנשלח מהדפדפן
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
  }, [token]);


  if (error) {
    return (
      <section style={styles.wideCard}>
        <p style={styles.errorText}>{error}</p>
      </section>
    );
  }

  if (!profile) {
    return (
      <section style={styles.wideCard}>
        <p style={styles.muted}>טוענת את הפרופיל...</p>
      </section>
    );
  }

  return (
    <section style={styles.wideCard}>
      <p style={styles.eyebrow}>החשבון שלי</p>

      <h2 style={styles.sectionTitle}>הפרופיל שלי</h2>

      <p style={styles.sectionSubtitle}>
        הפרטים כאן שייכים לחשבון שאיתו התחברת, ורק לו
      </p>

      <div style={styles.resultCard}>
        <Avatar fullName={profile.full_name} />

        <div>
          <p style={styles.detailRow}>
            <strong>{profile.full_name}</strong>{' '}
            <span style={styles.badge}>{profile.salutation_badge}</span>
          </p>

          <p style={{ ...styles.detailRow, ...styles.muted }}>
            {profile.email}
          </p>
        </div>
      </div>

      <p style={styles.detailRow}>
        <strong>לשון פנייה:</strong> {profile.salutation_label}
      </p>

      {profile.created_at && (
        <p style={{ ...styles.detailRow, ...styles.muted }}>
          הצטרפת בתאריך{' '}
          {new Date(profile.created_at).toLocaleDateString('he-IL')}
        </p>
      )}
    </section>
  );
}

export default ProfileScreen;
