import React from 'react';


// US 263 / Task 279 – אזור אחד במסך החברים: כותרת, מספר פריטים ותוכן.
// המספר מוצג רק כשיש פריטים. highlight מדגיש אותו, לבקשות שמחכות לתשובה.
function FriendsPanel({ title, count = 0, highlight = false, children }) {
  return (
    <section style={panelStyles.card}>
      <div style={panelStyles.header}>
        <h2 style={panelStyles.title}>{title}</h2>

        {count > 0 && (
          <span
            style={{
              ...panelStyles.count,
              ...(highlight ? panelStyles.highlight : {})
            }}
          >
            {count}
          </span>
        )}
      </div>

      {children}
    </section>
  );
}


const panelStyles = {
  card: {
    minWidth: 0,
    padding: '18px',
    borderRadius: '16px',
    border: '1px solid #e6e8f3',
    background: '#ffffff'
  },

  header: {
    display: 'flex',
    alignItems: 'center',
    gap: '8px',
    marginBottom: '12px'
  },

  title: {
    margin: 0,
    fontSize: '17px',
    fontWeight: 'bold'
  },

  count: {
    minWidth: '22px',
    height: '22px',
    boxSizing: 'border-box',
    padding: '0 7px',
    borderRadius: '999px',
    background: '#f1f2f9',
    color: '#4a4f73',
    fontSize: '13px',
    fontWeight: 'bold',
    lineHeight: '22px',
    textAlign: 'center'
  },

  highlight: {
    background: '#c81e5b',
    color: '#ffffff'
  }
};

export default FriendsPanel;
