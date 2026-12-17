import React, { useState } from 'react';

import styles from './styles';
import AuthScreen from './components/AuthScreen';
import EventsPage from './components/EventsPage';
import Logo from './components/Logo';
import UserMenu from './components/UserMenu';
import UserSearch from './components/UserSearch';
import GroupsSection from './components/GroupsSection';


function App() {
  // הטוקן נשמר בזיכרון האפליקציה בלבד ואינו נכתב לאחסון הדפדפן
  const [session, setSession] = useState(null);


  const logout = () => {
    setSession(null);
  };


  return (
    <div style={styles.app}>
      <header style={styles.header}>
        <div style={styles.brand}>
          <span style={styles.brandMark}>
            <Logo />
          </span>

          <h1 style={styles.brandName}>MeetUp</h1>
        </div>

        {session && (
          <UserMenu
            token={session.access_token}
            user={session.user}
            onLogout={logout}
          />
        )}
      </header>

      {session ? (
        <main style={styles.content}>
          <p style={styles.tagline}>{session.message}</p>

          <EventsPage token={session.access_token} />

          <div style={styles.pageSpacer} />

          <UserSearch token={session.access_token} />
          <GroupsSection token={session.access_token} user={session.user} />
        </main>
      ) : (
        <AuthScreen onAuthenticated={setSession} />
      )}
    </div>
  );
}

export default App;
