import React, { useState } from 'react';


const SERVER_URL =
  process.env.REACT_APP_SERVER_URL || 'http://localhost:8000';


function App() {
const [mode, setMode] = useState('login');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');

  const [message, setMessage] = useState('');
  const [isError, setIsError] = useState(false);
  const [isLoading, setIsLoading] = useState(false);

  const [loggedInUser, setLoggedInUser] = useState(null);


  const handleSubmit = async (event) => {
    event.preventDefault();

    setMessage('');
    setIsError(false);

    if (!email || !password) {
      setMessage('יש למלא מייל וסיסמה');
      setIsError(true);
      return;
    }

    const endpoint =
      mode === 'login' ? '/api/login' : '/api/register';

    setIsLoading(true);

    try {
      const response = await fetch(`${SERVER_URL}${endpoint}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          email,
          password
        })
      });

      const data = await response.json();

      if (!response.ok) {
        setMessage(data.detail || 'אירעה שגיאה');
        setIsError(true);
        return;
      }

      if (mode === 'register') {
        setMode('login');
        setPassword('');
        setMessage('ההרשמה הושלמה. עכשיו אפשר להיכנס');
        setIsError(false);
        return;
      }

      setLoggedInUser(data.user);
      setMessage('');
      setPassword('');

    } catch (error) {
      console.error('Server request failed:', error);

      setMessage('לא ניתן להתחבר לשרת');
      setIsError(true);

    } finally {
      setIsLoading(false);
    }
  };


  const changeMode = () => {
    setMode(mode === 'login' ? 'register' : 'login');
    setMessage('');
    setIsError(false);
    setPassword('');
  };


  const logout = () => {
    setLoggedInUser(null);
    setEmail('');
    setPassword('');
    setMessage('');
    setIsError(false);
  };


  if (loggedInUser) {
    return (
      <main style={styles.page}>
        <section style={styles.card}>
          <h1 style={styles.title}>ברוכה הבאה ל־MeetUp</h1>

          <p style={styles.successText}>
            התחברת בהצלחה
          </p>

          <div style={styles.userDetails}>
            <p>
              <strong>מזהה משתמשת:</strong>{' '}
              {loggedInUser.id}
            </p>

            <p>
              <strong>מייל:</strong>{' '}
              {loggedInUser.email}
            </p>
          </div>

          <button
            type="button"
            style={styles.button}
            onClick={logout}
          >
            התנתקות
          </button>
        </section>
      </main>
    );
  }


  return (
    <main style={styles.page}>
      <section style={styles.card}>
        <h1 style={styles.title}>MeetUp</h1>

        <h2 style={styles.subtitle}>
          {mode === 'login' ? 'כניסה למערכת' : 'יצירת חשבון'}
        </h2>

        <form onSubmit={handleSubmit}>
          <label style={styles.label} htmlFor="email">
            כתובת מייל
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

          <label style={styles.label} htmlFor="password">
            סיסמה
          </label>

          <input
            id="password"
            type="password"
            value={password}
            placeholder="לפחות 8 תווים"
            autoComplete={
              mode === 'login'
                ? 'current-password'
                : 'new-password'
            }
            style={styles.input}
            onChange={(event) => setPassword(event.target.value)}
          />

          <button
            type="submit"
            disabled={isLoading}
            style={{
              ...styles.button,
              opacity: isLoading ? 0.7 : 1
            }}
          >
            {isLoading
              ? 'מתבצע...'
              : mode === 'login'
                ? 'כניסה'
                : 'הרשמה'}
          </button>
        </form>

        {message && (
          <p
            aria-live="polite"
            style={{
              ...styles.message,
              color: isError ? '#b42318' : '#067647'
            }}
          >
            {message}
          </p>
        )}

        <p style={styles.switchText}>
          {mode === 'login'
            ? 'עדיין אין לך חשבון?'
            : 'כבר יש לך חשבון?'}

          <button
            type="button"
            style={styles.linkButton}
            onClick={changeMode}
          >
            {mode === 'login' ? 'הרשמה' : 'כניסה'}
          </button>
        </p>
      </section>
    </main>
  );
}


const styles = {
  page: {
    minHeight: '100vh',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    direction: 'rtl',
    background: '#f4f6fb',
    fontFamily: 'Arial, sans-serif',
    padding: '20px',
    boxSizing: 'border-box'
  },

  card: {
    width: '100%',
    maxWidth: '390px',
    background: '#ffffff',
    padding: '36px',
    borderRadius: '16px',
    boxShadow: '0 12px 35px rgba(20, 32, 61, 0.12)'
  },

  title: {
    margin: '0 0 8px',
    textAlign: 'center',
    color: '#273469',
    fontSize: '34px'
  },

  subtitle: {
    margin: '0 0 28px',
    textAlign: 'center',
    color: '#555b6e',
    fontSize: '20px',
    fontWeight: 'normal'
  },

  label: {
    display: 'block',
    marginBottom: '7px',
    color: '#344054',
    fontWeight: 'bold'
  },

  input: {
    width: '100%',
    padding: '12px',
    marginBottom: '18px',
    border: '1px solid #cfd4dc',
    borderRadius: '8px',
    fontSize: '16px',
    boxSizing: 'border-box',
    textAlign: 'right'
  },

  button: {
    width: '100%',
    padding: '12px',
    border: 'none',
    borderRadius: '8px',
    background: '#4f46e5',
    color: '#ffffff',
    fontSize: '16px',
    fontWeight: 'bold',
    cursor: 'pointer'
  },

  message: {
    margin: '18px 0 0',
    textAlign: 'center',
    fontWeight: 'bold'
  },

  switchText: {
    margin: '22px 0 0',
    textAlign: 'center',
    color: '#667085'
  },

  linkButton: {
    border: 'none',
    background: 'transparent',
    color: '#4f46e5',
    cursor: 'pointer',
    fontSize: '15px',
    fontWeight: 'bold',
    marginRight: '6px',
    textDecoration: 'underline'
  },

  successText: {
    textAlign: 'center',
    color: '#067647',
    fontWeight: 'bold'
  },

  userDetails: {
    margin: '24px 0',
    padding: '16px',
    borderRadius: '8px',
    background: '#f4f6fb',
    color: '#344054'
  }
};


export default App;
