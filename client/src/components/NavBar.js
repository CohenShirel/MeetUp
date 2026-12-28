import React from 'react';

import Logo from './Logo';
import UserMenu from './UserMenu';
import useIsPhone from '../useIsPhone';


// US 191 – סרגל הניווט הראשי של המערכת
function NavBar({
  screens,
  currentScreen,
  onSelect,
  unreadCount = 0,
  token,
  user,
  onLogout,
  onOpenProfile
}) {
  const isPhone = useIsPhone();

  return (
    <header
      style={{ ...navStyles.bar, ...(isPhone ? navStyles.phoneBar : {}) }}
    >
      <div style={navStyles.brand}>
        <span style={navStyles.brandMark}>
          <Logo />
        </span>

        <h1 style={navStyles.brandName}>MeetUp</h1>
      </div>

      {/* בטלפון הקישורים יורדים לשורה משלהם, מתחת ללוגו ולתפריט */}
      <nav
        style={{ ...navStyles.links, ...(isPhone ? navStyles.phoneLinks : {}) }}
        aria-label="ניווט ראשי"
      >
        {screens.map((screen) => {
          const isCurrent = screen.key === currentScreen;

          return (
            <button
              key={screen.key}
              type="button"
              // קריטריון קבלה: המסך הנוכחי מסומן בבירור
              aria-current={isCurrent ? 'page' : undefined}
              style={{
                ...navStyles.link,
                ...(isPhone ? navStyles.phoneLink : {}),
                ...(isCurrent ? navStyles.currentLink : {})
              }}
              onClick={() => onSelect(screen.key)}
            >
              {screen.label}

              {/* קריטריון קבלה: מסך שעדיין לא נבנה מסומן כ"בקרוב" */}
              {screen.comingSoon && (
                <span style={navStyles.soonBadge}>בקרוב</span>
              )}

              {/* US 168 קריטריון 1: מספר ההתראות שלא נקראו */}
              {screen.key === 'notifications' && unreadCount > 0 && (
                <span
                  aria-label={`${unreadCount} שלא נקראו`}
                  style={navStyles.unreadBadge}
                >
                  {unreadCount > 99 ? '99+' : unreadCount}
                </span>
              )}
            </button>
          );
        })}
      </nav>

      <UserMenu
        token={token}
        user={user}
        onLogout={onLogout}
        onOpenProfile={onOpenProfile}
      />
    </header>
  );
}


const navStyles = {
  bar: {
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: '16px',
    padding: '12px 28px',
    background: '#ffffff',
    borderBottom: '1px solid #ecedf5',
    flexWrap: 'wrap'
  },

  phoneBar: {
    padding: '12px 16px'
  },

  phoneLinks: {
    order: 3
  },

  phoneLink: {
    padding: '9px'
  },

  brand: {
    display: 'flex',
    alignItems: 'center',
    gap: '10px'
  },

  brandMark: {
    width: '34px',
    height: '34px',
    borderRadius: '10px',
    background: 'linear-gradient(270deg, #9333ea 0%, #4f46e5 100%)',
    color: '#ffffff',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center'
  },

  brandName: {
    margin: 0,
    fontSize: '20px',
    fontWeight: 'bold',
    color: '#1f2347'
  },

  links: {
    display: 'flex',
    alignItems: 'center',
    gap: '6px',
    flexWrap: 'wrap'
  },

  link: {
    display: 'flex',
    alignItems: 'center',
    gap: '6px',
    padding: '9px 14px',
    border: '1px solid transparent',
    borderRadius: '10px',
    background: 'transparent',
    color: '#4a4f73',
    fontSize: '15px',
    fontFamily: 'inherit',
    cursor: 'pointer'
  },

  currentLink: {
    background: '#f3eaff',
    border: '1px solid #d8b4fe',
    color: '#7c3aed',
    fontWeight: 'bold'
  },

  unreadBadge: {
    minWidth: '20px',
    height: '20px',
    boxSizing: 'border-box',
    padding: '0 6px',
    borderRadius: '999px',
    background: '#c81e5b',
    color: '#ffffff',
    fontSize: '12px',
    fontWeight: 'bold',
    lineHeight: '20px',
    textAlign: 'center'
  },

  soonBadge: {
    padding: '1px 7px',
    borderRadius: '999px',
    background: '#eef0f7',
    color: '#767b9c',
    fontSize: '11px'
  }
};

export default NavBar;
