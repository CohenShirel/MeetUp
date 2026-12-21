import React, { useState } from 'react';

import styles from '../styles';
import Logo from './Logo';
import { login, register } from '../api';


// לשונות הפנייה שניתן לבחור בהרשמה (סיפור משתמש 89)
const SALUTATIONS = [
  { value: 'female', label: 'אישה (לשון נקבה)' },
  { value: 'male', label: 'גבר (לשון זכר)' }
];


// מסך הכניסה וההרשמה
function AuthScreen({ onAuthenticated, notice }) {
  const [mode, setMode] = useState('login');

  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [salutation, setSalutation] = useState('female');

  const [message, setMessage] = useState('');
  const [isLoading, setIsLoading] = useState(false);

  const isRegistration = mode === 'register';


  const changeMode = (nextMode) => {
    setMode(nextMode);
    setMessage('');
  };


  const handleSubmit = async (event) => {
    event.preventDefault();

    setMessage('');

    // קריטריון קבלה: לא ניתן לשלוח את הטופס ללא מילוי השדות הנדרשים
    if (!fullName.trim() || !email.trim()) {
      setMessage('יש למלא שם מלא וכתובת דוא"ל');
      return;
    }

    setIsLoading(true);

    try {
      const details = isRegistration
        ? { full_name: fullName.trim(), email: email.trim(), salutation }
        : { full_name: fullName.trim(), email: email.trim() };

      const data = isRegistration
        ? await register(details)
        : await login(details);

      onAuthenticated(data);

    } catch (error) {
      setMessage(error.message);

    } finally {
      setIsLoading(false);
    }
  };


  return (
    <div style={styles.authWrapper}>
      <section style={styles.card}>
        <div style={styles.logoLarge}>
          <Logo size={36} />
        </div>

        <h1 style={styles.title}>MeetUp</h1>

        <p style={styles.tagline}>
          תיאום אירועים ומפגשים קבוצתיים בקלות ובסטייל
        </p>

        {/* US 191 – הסבר קצר כשהמערכת החזירה אותנו לכאן */}
        {notice && (
          <p aria-live="polite" style={styles.errorText}>
            {notice}
          </p>
        )}

        <div style={styles.segmented}>
          <button
            type="button"
            onClick={() => changeMode('register')}
            style={{
              ...styles.segment,
              ...(isRegistration ? styles.activeSegment : {})
            }}
          >
            הרשמה חדשה
          </button>

          <button
            type="button"
            onClick={() => changeMode('login')}
            style={{
              ...styles.segment,
              ...(isRegistration ? {} : styles.activeSegment)
            }}
          >
            כניסה לחשבון
          </button>
        </div>

        <form onSubmit={handleSubmit}>
          <label style={styles.label} htmlFor="full-name">
            שם מלא
          </label>

          <input
            id="full-name"
            type="text"
            value={fullName}
            placeholder="למשל: מאיה לוי"
            autoComplete="name"
            style={styles.input}
            onChange={(event) => setFullName(event.target.value)}
          />

          {isRegistration && (
            <>
              <label style={styles.label} htmlFor="salutation">
                לשון פנייה במערכת (מין)
              </label>

              <div id="salutation" style={styles.choiceRow}>
                {SALUTATIONS.map((option) => (
                  <button
                    key={option.value}
                    type="button"
                    aria-pressed={salutation === option.value}
                    onClick={() => setSalutation(option.value)}
                    style={{
                      ...styles.choice,
                      ...(salutation === option.value
                        ? styles.activeChoice
                        : {})
                    }}
                  >
                    {option.label}
                  </button>
                ))}
              </div>
            </>
          )}

          <label style={styles.label} htmlFor="email">
            כתובת דוא"ל
          </label>

          <input
            id="email"
            type="email"
            value={email}
            placeholder="name@example.com"
            autoComplete="email"
            style={styles.input}
            onChange={(event) => setEmail(event.target.value)}
          />

          <button
            type="submit"
            disabled={isLoading}
            style={{
              ...styles.primaryButton,
              opacity: isLoading ? 0.7 : 1
            }}
          >
            {isLoading
              ? 'מתבצע...'
              : isRegistration
                ? 'הרשמה והמשך'
                : 'כניסה למערכת'}
          </button>
        </form>

        {message && (
          <p aria-live="polite" style={styles.errorText}>
            {message}
          </p>
        )}

        <p style={styles.switchText}>
          {isRegistration ? 'כבר יש לך חשבון?' : 'עדיין אין לך חשבון?'}

          <button
            type="button"
            style={styles.linkButton}
            onClick={() => changeMode(isRegistration ? 'login' : 'register')}
          >
            {isRegistration ? 'כניסה לחשבון' : 'הרשמה חדשה'}
          </button>
        </p>
      </section>
    </div>
  );
}

export default AuthScreen;
