// US 263 – עיצוב קומפקטי למסך החברים בלבד.
// נפרד מ-styles.js, כי הערכים שם משותפים לכל שאר המסכים.
const button = {
  minHeight: '44px',
  borderRadius: '10px',
  fontFamily: 'inherit',
  fontSize: '14px',
  cursor: 'pointer',
  whiteSpace: 'nowrap'
};

const friendsStyles = {
  row: {
    display: 'flex',
    alignItems: 'center',
    flexWrap: 'wrap',
    gap: '8px 12px',
    padding: '10px 0',
    borderTop: '1px solid #eef0f7'
  },

  // 110px: בטלפון הסטטוס נשאר באותה שורה עם השם
  details: {
    flex: '1 1 110px',
    minWidth: 0
  },

  name: {
    margin: '0 0 2px',
    fontSize: '15px',
    fontWeight: 'bold',
    overflowWrap: 'anywhere'
  },

  email: {
    margin: 0,
    fontSize: '13px',
    color: '#666b8e',
    overflowWrap: 'anywhere'
  },

  // הודעת טעינה או רשימה ריקה, במקום שבו היו מופיעות השורות
  placeholder: {
    margin: 0,
    padding: '12px 0 4px',
    borderTop: '1px solid #eef0f7',
    fontSize: '14px',
    color: '#666b8e'
  },

  // הודעה אחרי פעולה: הצלחה או שגיאה
  success: {
    margin: '12px 0 0',
    fontSize: '14px',
    color: '#067647'
  },

  error: {
    margin: '12px 0 0',
    fontSize: '14px',
    color: '#b42318'
  },

  label: {
    display: 'block',
    marginBottom: '6px',
    fontSize: '14px',
    color: '#4a4f73'
  },

  input: {
    width: '100%',
    minHeight: '44px',
    boxSizing: 'border-box',
    padding: '9px 12px',
    border: '1px solid #cfd3e6',
    borderRadius: '10px',
    background: '#ffffff',
    color: '#1f2347',
    fontFamily: 'inherit',
    fontSize: '15px'
  },

  primaryButton: {
    ...button,
    padding: '8px 16px',
    border: 'none',
    background: '#6d28d9',
    color: '#ffffff',
    fontWeight: 'bold'
  },

  secondaryButton: {
    ...button,
    padding: '8px 14px',
    border: '1px solid #dfe2ef',
    background: '#ffffff',
    color: '#4a4f73'
  }
};

export default friendsStyles;
