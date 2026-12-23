import React from 'react';

import Logo from './Logo';
import UserMenu from './UserMenu';


// US 191 – סרגל הניווט הראשי של המערכת
function NavBar({
  screens,
  currentScreen,
  onSelect,
  token,
  user,
  onLogout,
  onOpenProfile
}) {
  return (
    <header style={navStyles.bar}>
      <div style={navStyles.brand}>
        <span style={navStyles.brandMark}>
          <Logo />
        </span>

        <h1 style={navStyles.brandName}>MeetUp</h1>
      </div>

      <nav style={navStyles.links} aria-label="ניווט ראשי">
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
                ...(isCurrent ? navStyles.currentLink : {})
              }}
              onClick={() => onSelect(screen.key)}
            >
              {screen.label}

              {/* קריטריון קבלה: מסך שעדיין לא נבנה מסומן כ"בקרוב" */}
              {screen.comingSoon && (
                <span style={navStyles.soonBadge}>בקרוב</span>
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
    borderColor: '#d8b4fe',
    color: '#7c3aed',
    fontWeight: 'bold'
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
