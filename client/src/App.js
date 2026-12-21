import React, { useEffect, useState } from 'react';

import styles from './styles';
import { onUnauthorized } from './api';
import AuthScreen from './components/AuthScreen';
import ComingSoon from './components/ComingSoon';
import GroupsSection from './components/GroupsSection';
import NavBar from './components/NavBar';
import ProfileScreen from './components/ProfileScreen';
import UserSearch from './components/UserSearch';


// US 191 – המסכים שמופיעים בסרגל הניווט הראשי
const SCREENS = [
  { key: 'events', label: 'אירועים' },
  { key: 'groups', label: 'קבוצות' },
  { key: 'friends', label: 'חברים' },
  { key: 'profile', label: 'הפרופיל שלי' }
];


function App() {
  // הטוקן נשמר בזיכרון האפליקציה בלבד ואינו נכתב לאחסון הדפדפן
  const [session, setSession] = useState(null);
  const [screen, setScreen] = useState('events');
  const [notice, setNotice] = useState('');


  // US 191 – כל בקשה שמוחזרת 401 מחזירה אותנו למסך הכניסה
  useEffect(() => {
    onUnauthorized((message) => {
      setSession(null);
      setScreen('events');
      setNotice(message || 'תוקף ההתחברות פג, יש להתחבר מחדש');
    });

    return () => onUnauthorized(null);
  }, []);


  const handleAuthenticated = (data) => {
    setNotice('');
    setScreen('events');
    setSession(data);
  };


  const logout = () => {
    setSession(null);
    setScreen('events');
    setNotice('');
  };


  // US 191 קריטריון קבלה: בלי התחברות תקפה אין גישה לאף מסך פנימי
  if (!session) {
    return (
      <div style={styles.app}>
        <AuthScreen onAuthenticated={handleAuthenticated} notice={notice} />
      </div>
    );
  }


  const renderScreen = () => {
    if (screen === 'groups') {
      return <GroupsSection token={session.access_token} user={session.user} />;
    }

    if (screen === 'friends') {
      return (
        <>
          <UserSearch token={session.access_token} />

          <div style={{ height: '20px' }} />

          <ComingSoon
            title="בקשות חברות"
            description="ניהול הבקשות שנשלחו ושהתקבלו"
          />
        </>
      );
    }

    if (screen === 'profile') {
      return <ProfileScreen token={session.access_token} />;
    }

    return (
      <ComingSoon
        title="האירועים שלי"
        description="כל האירועים שאת מארגנת או משתתפת בהם"
      />
    );
  };


  return (
    <div style={styles.app}>
      <NavBar
        screens={SCREENS}
        currentScreen={screen}
        onSelect={setScreen}
        token={session.access_token}
        user={session.user}
        onLogout={logout}
        onOpenProfile={() => setScreen('profile')}
      />

      <main style={styles.content}>
        <p style={styles.tagline}>{session.message}</p>

        {renderScreen()}
      </main>
    </div>
  );
}

export default App;
