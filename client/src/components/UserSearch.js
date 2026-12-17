import React, { useState } from 'react';

import styles from '../styles';
import Avatar from './Avatar';
import { searchUserByEmail } from '../api';


// סיפור משתמש 92 – חיפוש משתמשים לפי כתובת דוא"ל
function UserSearch({ token }) {
  const [email, setEmail] = useState('');
  const [result, setResult] = useState(null);
  const [message, setMessage] = useState('');
  const [isError, setIsError] = useState(false);
  const [isLoading, setIsLoading] = useState(false);


  const handleSearch = async (event) => {
    event.preventDefault();

    setResult(null);
    setMessage('');
    setIsError(false);

    if (!email.trim()) {
      setMessage('יש להזין כתובת דוא"ל לחיפוש');
      setIsError(true);
      return;
    }

    setIsLoading(true);

    try {
      const data = await searchUserByEmail(email.trim(), token);

      setMessage(data.message);
      setIsError(!data.found);

      if (data.found) {
        setResult(data.result);
      }

    } catch (error) {
      setMessage(error.message);
      setIsError(true);

    } finally {
      setIsLoading(false);
    }
  };


  return (
    <section style={styles.wideCard}>
      <p style={styles.eyebrow}>רשת חברות וקשרים</p>

      <h2 style={styles.sectionTitle}>חיפוש משתמשים לפי דוא"ל</h2>

      <p style={styles.sectionSubtitle}>
        הזיני את כתובת הדוא"ל של המשתמשת שאיתה תרצי ליצור קשר
      </p>

      <form onSubmit={handleSearch}>
        <label style={styles.label} htmlFor="search-email">
          כתובת דוא"ל
        </label>

        <input
          id="search-email"
          type="email"
          value={email}
          placeholder="name@example.com"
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
          {isLoading ? 'מחפש...' : 'חיפוש משתמשת'}
        </button>
      </form>

      {message && (
        <p
          aria-live="polite"
          style={isError ? styles.errorText : styles.successText}
        >
          {message}
        </p>
      )}

      {result && (
        <div style={styles.resultCard}>
          <Avatar fullName={result.full_name} />

          <div>
            <p style={styles.detailRow}>
              <strong>{result.full_name}</strong>
            </p>

            <p style={{ ...styles.detailRow, ...styles.muted }}>
              {result.email}
            </p>
          </div>
        </div>
      )}
    </section>
  );
}

export default UserSearch;
