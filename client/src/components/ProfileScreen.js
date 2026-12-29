import React, { useEffect, useState } from 'react';

import styles from '../styles';
import Avatar from './Avatar';
import { SALUTATIONS, youCan } from '../texts';
import { fetchMyProfile, updateMySalutation } from '../api';


// US 90 – צפייה בפרופיל המשתמשת המחוברת
// US 91 – בחירת לשון פנייה והתאמה אישית
function ProfileScreen({ token, onSalutationChanged }) {
  const [profile, setProfile] = useState(null);
  const [choice, setChoice] = useState('female');
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [isSaving, setIsSaving] = useState(false);


  useEffect(() => {
    let isMounted = true;

    // הפרטים נשלפים לפי הטוקן בלבד, ולא לפי מזהה שנשלח מהדפדפן
    fetchMyProfile(token)
      .then((data) => {
        if (isMounted) {
          setProfile(data);
          setChoice(data.salutation);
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


  const save = async () => {
    setMessage('');
    setIsSaving(true);

    try {
      const updated = await updateMySalutation(choice, token);

      setProfile(updated);
      setMessage('לשון הפנייה נשמרה');

      // הטקסטים בכל המסכים מתעדכנים מיד לפי הבחירה
      if (onSalutationChanged) {
        onSalutationChanged(updated.salutation);
      }

    } catch (requestError) {
      // US 91 – השמירה נכשלה, ולכן הבחירה הקודמת נשארת כפי שהיא
      setChoice(profile.salutation);
      setMessage(requestError.message);

    } finally {
      setIsSaving(false);
    }
  };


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
        <p style={styles.muted}>הפרופיל נטען...</p>
      </section>
    );
  }

  const hasChanged = choice !== profile.salutation;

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
            שם משתמש: {profile.username}
          </p>

          <p style={{ ...styles.detailRow, ...styles.muted }}>
            {profile.email}
          </p>

          {profile.created_at && (
            <p style={{ ...styles.detailRow, ...styles.muted }}>
              הצטרפת בתאריך{' '}
              {new Date(profile.created_at).toLocaleDateString('he-IL')}
            </p>
          )}
        </div>
      </div>

      <div style={styles.menuDivider} />

      <h3 style={{ ...styles.sectionTitle, fontSize: '18px' }}>
        לשון פנייה
      </h3>

      <p style={styles.sectionSubtitle}>
        {youCan(profile.salutation)} לבחור איך המערכת תפנה אלייך בכל המסכים
      </p>

      <div style={styles.choiceRow}>
        {SALUTATIONS.map((option) => (
          <button
            key={option.value}
            type="button"
            aria-pressed={choice === option.value}
            style={{
              ...styles.choice,
              ...(choice === option.value ? styles.activeChoice : {})
            }}
            onClick={() => setChoice(option.value)}
          >
            {option.label}
          </button>
        ))}
      </div>

      <button
        type="button"
        disabled={isSaving || !hasChanged}
        style={{
          ...styles.primaryButton,
          opacity: isSaving || !hasChanged ? 0.6 : 1
        }}
        onClick={save}
      >
        {isSaving ? 'שומרת...' : 'שמירה'}
      </button>

      {message && (
        <p aria-live="polite" style={styles.successText}>
          {message}
        </p>
      )}
    </section>
  );
}

export default ProfileScreen;
