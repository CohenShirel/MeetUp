import React, { useEffect, useState } from 'react';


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
  const [groups, setGroups] = useState([]);
  const [groupName, setGroupName] = useState('');
  const [groupDescription, setGroupDescription] = useState('');
  const [groupIcon, setGroupIcon] = useState('👥');
  const [groupColor, setGroupColor] = useState('#4f46e5');
  const [groupMessage, setGroupMessage] = useState('');
  const [selectedGroup, setSelectedGroup] = useState(null);
  const [inviteEmail, setInviteEmail] = useState('');
  const [inviteMessage, setInviteMessage] = useState('');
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

  const handleCreateGroup = async (event) => {
    event.preventDefault();
    setGroupMessage('');

    const cleanName = groupName.trim();

    if (!cleanName) {
      setGroupMessage('צריך להזין שם לקבוצה');
      return;
    }

    try {
      const response = await fetch(`${SERVER_URL}/api/groups`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          name: cleanName,
          description: groupDescription.trim(),
          icon: groupIcon,
          color: groupColor,
          owner_id: loggedInUser.id
        })
      });

      const data = await response.json();

      if (!response.ok) {
        const errorText =
          typeof data.detail === 'string'
            ? data.detail
            : data.detail?.[0]?.msg || 'יצירת הקבוצה נכשלה';
        setGroupMessage(errorText);
        return;
      }
      setGroups((currentGroups) => [data, ...currentGroups]);
      setGroupName('');
      setGroupDescription('');
      setGroupIcon('👥');
      setGroupColor('#4f46e5');
      setGroupMessage('הקבוצה נוצרה בהצלחה');
    } catch (error) {
      console.error('Create group request failed:', error);
      setGroupMessage('לא ניתן להתחבר לשרת');
    }
  };

  const loadGroups = async (userId) => {
    try {
      const response = await fetch(`${SERVER_URL}/api/users/${userId}/groups`);
      const data = await response.json();

      if (!response.ok) {
        setGroupMessage(data.detail || 'טעינת הקבוצות נכשלה');
        return;
      }

      setGroups(data);
    } catch (error) {
      console.error('Load groups request failed:', error);
      setGroupMessage('לא ניתן לטעון קבוצות מהשרת');
    }
  };

  useEffect(() => {
    if (loggedInUser) {
      loadGroups(loggedInUser.id);
    }
  }, [loggedInUser]);

  const handleSelectGroup = async (groupId) => {
    setGroupMessage('');

    try {
      const response = await fetch(`${SERVER_URL}/api/groups/${groupId}`);
      const data = await response.json();

      if (!response.ok) {
        setGroupMessage(data.detail || 'טעינת פרטי הקבוצה נכשלה');
        return;
      }

      setSelectedGroup(data);
    } catch (error) {
      console.error('Load group details failed:', error);
      setGroupMessage('לא ניתן לטעון את פרטי הקבוצה מהשרת');
    }
  };
  const handleInviteMember = async (event) => {
    event.preventDefault();
    setInviteMessage('');

    const cleanEmail = inviteEmail.trim().toLowerCase();

    if (!cleanEmail) {
      setInviteMessage('יש להזין כתובת מייל');
      return;
    }

    try {
      const response = await fetch(
        `${SERVER_URL}/api/groups/${selectedGroup.id}/invite`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({
            requester_id: loggedInUser.id,
            email: cleanEmail
          })
        }
      );

      const data = await response.json();

      if (!response.ok) {
        const errorText =
          typeof data.detail === 'string'
            ? data.detail
            : data.detail?.[0]?.msg || 'הזמנת המשתמשת נכשלה';
        setInviteMessage(errorText);
        return;
      }

      setInviteEmail('');
      setInviteMessage(data.message || 'המשתמשת הוזמנה לקבוצה בהצלחה');
    } catch (error) {
      console.error('Invite member request failed:', error);
      setInviteMessage('לא ניתן להתחבר לשרת');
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
    setGroups([]);
    setSelectedGroup(null);
    setInviteEmail('');
    setInviteMessage('');
    setGroupMessage('');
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

          {selectedGroup ? (
         <div
           style={{
             borderRight: `6px solid ${selectedGroup.color}`,
             padding: '16px',
             background: '#f8f9fc',
             borderRadius: '8px',
             marginBottom: '16px'
           }}
         >
           <h2 style={{ ...styles.subtitle, marginBottom: '12px' }}>
             {selectedGroup.icon} {selectedGroup.name}
           </h2>

           <p style={{ color: '#475467', marginTop: 0 }}>
             {selectedGroup.description || 'אין תיאור לקבוצה'}
           </p>

           <p style={{ margin: '10px 0' }}>
             <strong>מנהלת / יוצרת:</strong>{' '}
             {String(selectedGroup.owner_id) === String(loggedInUser.id)
               ? loggedInUser.email
               : selectedGroup.owner_id}
           </p>

           <p style={{ margin: '10px 0' }}>
             <strong>חברות בקבוצה:</strong>{' '}
             {selectedGroup.members_count ?? 1}
           </p>

           <p style={{ margin: '10px 0' }}>
             <strong>אירועים בקבוצה:</strong>{' '}
             {selectedGroup.events_count ?? 0}
           </p>
            {String(selectedGroup.owner_id) === String(loggedInUser.id) && (
                <form
                  onSubmit={handleInviteMember}
                  style={{
                    marginTop: '16px',
                    paddingTop: '14px',
                    borderTop: '1px solid #d0d5dd'
                  }}
                >
                  <label style={styles.label} htmlFor="inviteEmail">
                    הזמנת חברה לפי מייל
                  </label>
                  <input
                    id="inviteEmail"
                    type="email"
                    style={styles.input}
                    placeholder="friend@example.com"
                    value={inviteEmail}
                    onChange={(event) => setInviteEmail(event.target.value)}
                    required
                  />
                  <button type="submit" style={styles.button}>
                    הזמנה לקבוצה
                  </button>
                  {inviteMessage && (
                    <p aria-live="polite" style={{ marginTop: '10px', textAlign: 'center' }}>
                      {inviteMessage}
                    </p>
                  )}
                </form>
              )}
              
           <button
             type="button"
             style={styles.secondaryButton}
             onClick={() => {
              setSelectedGroup(null);
              setInviteEmail('');
              setInviteMessage('');
            }}
           >
             חזרה לרשימת הקבוצות
           </button>
         </div>
       ) : (
         <>
        
          <h2 style={styles.subtitle}>הקבוצות שלי</h2>

          <form onSubmit={handleCreateGroup}>
            <label style={styles.label} htmlFor="groupName">
              שם הקבוצה
            </label>
            <input
              id="groupName"
              style={styles.input}
              placeholder="לדוגמה: חברות מהלימודים"
              value={groupName}
              onChange={(event) => setGroupName(event.target.value)}
              required
              maxLength={80}
            />

            <label style={styles.label} htmlFor="groupDescription">
              תיאור הקבוצה
            </label>
            <textarea
              id="groupDescription"
              style={styles.textarea}
              placeholder="כמה מילים על הקבוצה..."
              value={groupDescription}
              onChange={(event) => setGroupDescription(event.target.value)}
              maxLength={500}
            />

            <div style={styles.row}>
              <div style={styles.halfField}>
                <label style={styles.label} htmlFor="groupIcon">
                  סמל
                </label>
                <select
                  id="groupIcon"
                  style={styles.input}
                  value={groupIcon}
                  onChange={(event) => setGroupIcon(event.target.value)}
                >
                  <option value="👥">👥 אנשים</option>
                  <option value="🎨">🎨 יצירה</option>
                  <option value="⚽">⚽ ספורט</option>
                  <option value="📚">📚 לימוד</option>
                </select>
              </div>

              <div style={styles.halfField}>
                <label style={styles.label} htmlFor="groupColor">
                  צבע הקבוצה
                </label>
                <input
                  id="groupColor"
                  type="color"
                  style={styles.colorInput}
                  value={groupColor}
                  onChange={(event) => setGroupColor(event.target.value)}
                />
              </div>
            </div>

            <button type="submit" style={styles.button}>
              יצירת קבוצה
            </button>
          </form>

          {groupMessage && <p aria-live="polite">{groupMessage}</p>}

          {groups.length === 0 ? (
            <p style={{ textAlign: 'center', color: '#667085', marginTop: '18px' }}>
              עדיין אין לך קבוצות. צרו קבוצה ראשונה למעלה!
            </p>
          ) : (
            <ul style={{ listStyle: 'none', padding: 0, marginTop: '18px' }}>
              {groups.map((group) => {
                const isOwner = String(group.owner_id) === String(loggedInUser.id);

                return (
                  <li
                    key={group.id}
                    style={{
                      borderRight: `6px solid ${group.color}`,
                      padding: '12px',
                      marginBottom: '10px',
                      background: '#f8f9fc',
                      borderRadius: '8px'
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <span>
                        <span>{group.icon}</span>{' '}
                        <strong>{group.name}</strong>
                      </span>
                      {isOwner && (
                        <small style={{ color: '#4f46e5', fontWeight: 'bold' }}>
                          מנהלת
                        </small>
                      )}
                    </div>
                    {group.description && (
                      <p style={{ margin: '6px 0 0', color: '#475467', fontSize: '14px' }}>
                        {group.description}
                      </p>
                    )}
                    <small style={{ display: 'block', marginTop: '6px', color: '#667085' }}>
                      חברות: {group.members_count ?? 1} · אירועים: {group.events_count ?? 0}
                    </small>
                    <button
                   type="button"
                   style={{
                     ...styles.linkButton,
                     marginRight: 0,
                     marginTop: '8px',
                     padding: 0
                   }}
                   onClick={() => handleSelectGroup(group.id)}
                 >
                   צפייה בפרטים
                 </button>
                  </li>
                );
              })}
            </ul>
          )}
            </>
          )}
          
          <button
            type="button"
            style={styles.secondaryButton}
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
  },

  textarea: {
    width: '100%',
    minHeight: '80px',
    padding: '12px',
    marginBottom: '18px',
    border: '1px solid #cfd4dc',
    borderRadius: '8px',
    fontSize: '16px',
    fontFamily: 'Arial, sans-serif',
    boxSizing: 'border-box',
    textAlign: 'right',
    resize: 'vertical'
  },

  row: {
    display: 'flex',
    gap: '12px',
    alignItems: 'flex-start'
  },

  halfField: {
    flex: 1
  },

  colorInput: {
    width: '100%',
    height: '45px',
    padding: '4px',
    marginBottom: '18px',
    border: '1px solid #cfd4dc',
    borderRadius: '8px',
    background: '#ffffff',
    cursor: 'pointer',
    boxSizing: 'border-box'
  },

  secondaryButton: {
    width: '100%',
    padding: '10px',
    marginTop: '14px',
    border: '1px solid #cfd4dc',
    borderRadius: '8px',
    background: '#ffffff',
    color: '#344054',
    fontSize: '15px',
    fontWeight: 'bold',
    cursor: 'pointer'
  }
};


export default App;
