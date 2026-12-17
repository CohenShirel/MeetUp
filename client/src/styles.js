// עיצוב משותף לכל מסכי המערכת, בהתאם לאב הטיפוס

const GRADIENT = 'linear-gradient(270deg, #9333ea 0%, #4f46e5 100%)';

const styles = {
  app: {
    minHeight: '100vh',
    direction: 'rtl',
    background: '#f7f8fc',
    fontFamily: 'Arial, sans-serif',
    color: '#1f2347'
  },

  header: {
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'space-between',
    padding: '14px 28px',
    background: '#ffffff',
    borderBottom: '1px solid #ecedf5'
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
    background: GRADIENT,
    color: '#ffffff',
    fontSize: '17px',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center'
  },

  brandName: {
    margin: 0,
    fontSize: '20px',
    fontWeight: 'bold'
  },

  content: {
    maxWidth: '880px',
    margin: '0 auto',
    padding: '32px 20px 60px'
  },

  authWrapper: {
    display: 'flex',
    justifyContent: 'center',
    padding: '48px 20px'
  },

  card: {
    width: '100%',
    maxWidth: '440px',
    background: '#ffffff',
    padding: '34px',
    borderRadius: '20px',
    border: '1px solid #ecedf5',
    boxShadow: '0 14px 40px rgba(31, 35, 71, 0.08)',
    boxSizing: 'border-box'
  },

  wideCard: {
    background: '#ffffff',
    padding: '28px',
    borderRadius: '20px',
    border: '1px solid #ecedf5',
    boxShadow: '0 14px 40px rgba(31, 35, 71, 0.06)'
  },

  logoLarge: {
    width: '72px',
    height: '72px',
    margin: '0 auto 18px',
    borderRadius: '22px',
    background: GRADIENT,
    color: '#ffffff',
    fontSize: '34px',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center'
  },

  title: {
    margin: '0 0 6px',
    textAlign: 'center',
    fontSize: '36px',
    fontWeight: 'bold'
  },

  tagline: {
    margin: '0 0 26px',
    textAlign: 'center',
    color: '#767b9c',
    fontSize: '15px'
  },

  segmented: {
    display: 'flex',
    padding: '5px',
    marginBottom: '24px',
    borderRadius: '14px',
    background: '#f1f2f9'
  },

  segment: {
    flex: 1,
    padding: '10px',
    border: 'none',
    borderRadius: '10px',
    background: 'transparent',
    color: '#767b9c',
    fontSize: '15px',
    cursor: 'pointer'
  },

  activeSegment: {
    background: '#ffffff',
    color: '#7c3aed',
    fontWeight: 'bold',
    boxShadow: '0 2px 6px rgba(31, 35, 71, 0.08)'
  },

  label: {
    display: 'block',
    marginBottom: '7px',
    fontSize: '14px',
    color: '#4a4f73'
  },

  input: {
    width: '100%',
    padding: '13px 15px',
    marginBottom: '18px',
    border: '1px solid #e3e5f0',
    borderRadius: '12px',
    background: '#fbfbfe',
    fontSize: '15px',
    boxSizing: 'border-box',
    textAlign: 'right'
  },

  choiceRow: {
    display: 'flex',
    gap: '10px',
    marginBottom: '18px'
  },

  choice: {
    flex: 1,
    padding: '12px',
    border: '1px solid #e3e5f0',
    borderRadius: '12px',
    background: '#ffffff',
    color: '#4a4f73',
    fontSize: '14px',
    cursor: 'pointer'
  },

  activeChoice: {
    borderColor: '#c084fc',
    background: '#fdf4ff',
    color: '#7c3aed',
    fontWeight: 'bold'
  },

  primaryButton: {
    width: '100%',
    padding: '14px',
    border: 'none',
    borderRadius: '12px',
    background: GRADIENT,
    color: '#ffffff',
    fontSize: '16px',
    fontWeight: 'bold',
    cursor: 'pointer'
  },

  ghostButton: {
    padding: '9px 16px',
    border: '1px solid #e3e5f0',
    borderRadius: '10px',
    background: '#ffffff',
    color: '#4a4f73',
    fontSize: '14px',
    cursor: 'pointer'
  },

  userChip: {
    display: 'flex',
    alignItems: 'center',
    gap: '10px',
    padding: '6px 10px',
    border: '1px solid #e3e5f0',
    borderRadius: '12px',
    background: '#ffffff',
    cursor: 'pointer'
  },

  avatar: {
    width: '34px',
    height: '34px',
    borderRadius: '50%',
    background: GRADIENT,
    color: '#ffffff',
    fontSize: '14px',
    fontWeight: 'bold',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center'
  },

  chipName: {
    fontSize: '14px',
    fontWeight: 'bold',
    textAlign: 'right'
  },

  badge: {
    display: 'inline-block',
    padding: '2px 9px',
    borderRadius: '999px',
    background: '#fdf4ff',
    color: '#a21caf',
    fontSize: '12px'
  },

  menuWrapper: {
    position: 'relative'
  },

  menu: {
    position: 'absolute',
    top: '56px',
    left: 0,
    width: '264px',
    padding: '18px',
    borderRadius: '16px',
    background: '#ffffff',
    border: '1px solid #ecedf5',
    boxShadow: '0 18px 46px rgba(31, 35, 71, 0.16)',
    zIndex: 20
  },

  menuDivider: {
    height: '1px',
    margin: '14px 0',
    background: '#ecedf5'
  },

  sectionTitle: {
    margin: '0 0 6px',
    fontSize: '22px',
    fontWeight: 'bold'
  },

  sectionSubtitle: {
    margin: '0 0 22px',
    color: '#767b9c',
    fontSize: '14px'
  },

  eyebrow: {
    margin: '0 0 6px',
    color: '#a21caf',
    fontSize: '13px'
  },

  resultCard: {
    display: 'flex',
    alignItems: 'center',
    gap: '12px',
    marginTop: '18px',
    padding: '16px',
    borderRadius: '14px',
    border: '1px solid #e3e5f0',
    background: '#fbfbfe'
  },

  detailRow: {
    margin: '0 0 10px',
    fontSize: '14px'
  },

  muted: {
    color: '#767b9c',
    fontSize: '13px'
  },

  message: {
    margin: '16px 0 0',
    textAlign: 'center',
    fontWeight: 'bold'
  },

  successText: {
    margin: '16px 0 0',
    color: '#067647',
    fontWeight: 'bold'
  },

  errorText: {
    margin: '16px 0 0',
    color: '#b42318',
    fontWeight: 'bold'
  },

  switchText: {
    margin: '20px 0 0',
    textAlign: 'center',
    color: '#767b9c',
    fontSize: '14px'
  },

  linkButton: {
    border: 'none',
    background: 'transparent',
    color: '#7c3aed',
    cursor: 'pointer',
    fontSize: '14px',
    fontWeight: 'bold',
    marginRight: '6px',
    textDecoration: 'underline'
  },

  // אירועים (US 113–117)
  sectionHeader: {
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: '12px',
    marginBottom: '18px'
  },

  smallPrimaryButton: {
    padding: '10px 18px',
    border: 'none',
    borderRadius: '10px',
    background: GRADIENT,
    color: '#ffffff',
    fontSize: '14px',
    fontWeight: 'bold',
    cursor: 'pointer'
  },

  dangerButton: {
    padding: '9px 16px',
    border: '1px solid #fecdca',
    borderRadius: '10px',
    background: '#fef3f2',
    color: '#b42318',
    fontSize: '14px',
    cursor: 'pointer'
  },

  eventCard: {
    display: 'block',
    width: '100%',
    marginBottom: '12px',
    padding: '16px 18px',
    border: '1px solid #e3e5f0',
    borderRadius: '14px',
    background: '#fbfbfe',
    textAlign: 'right',
    color: '#1f2347',
    cursor: 'pointer'
  },

  eventCardTitle: {
    margin: '0 0 6px',
    fontSize: '17px',
    fontWeight: 'bold'
  },

  textarea: {
    width: '100%',
    minHeight: '110px',
    padding: '13px 15px',
    marginBottom: '18px',
    border: '1px solid #e3e5f0',
    borderRadius: '12px',
    background: '#fbfbfe',
    fontSize: '15px',
    fontFamily: 'inherit',
    boxSizing: 'border-box',
    textAlign: 'right',
    resize: 'vertical'
  },

  buttonRow: {
    display: 'flex',
    flexWrap: 'wrap',
    gap: '10px',
    marginTop: '22px'
  },

  cancelledBadge: {
    display: 'inline-block',
    padding: '2px 9px',
    borderRadius: '999px',
    background: '#fef3f2',
    color: '#b42318',
    fontSize: '12px',
    fontWeight: 'bold'
  },

  eventDescription: {
    margin: '0 0 18px',
    whiteSpace: 'pre-wrap',
    lineHeight: 1.6
  },

  pageSpacer: {
    height: '24px'
  },

  checkboxRow: {
    display: 'flex',
    alignItems: 'center',
    gap: '8px',
    marginBottom: '8px',
    fontSize: '15px',
    cursor: 'pointer'
  },

  groupBox: {
    marginBottom: '18px',
    padding: '12px 14px',
    border: '1px solid #e3e5f0',
    borderRadius: '12px',
    background: '#fbfbfe'
  },

  groupChip: {
    display: 'inline-block',
    margin: '0 0 6px 6px',
    padding: '4px 12px',
    borderRadius: '999px',
    background: '#eef2ff',
    color: '#4338ca',
    fontSize: '13px'
  },

  inviteRow: {
    display: 'flex',
    gap: '8px',
    alignItems: 'center',
    marginBottom: '12px'
  },

  inviteeRow: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    gap: '8px',
    padding: '8px 0',
    borderTop: '1px solid #eef0f6',
    fontSize: '15px'
  },

  pendingBadge: {
    display: 'inline-block',
    padding: '2px 9px',
    borderRadius: '999px',
    background: '#fffaeb',
    color: '#b54708',
    fontSize: '12px',
    whiteSpace: 'nowrap'
  },

  acceptedBadge: {
    display: 'inline-block',
    padding: '2px 9px',
    borderRadius: '999px',
    background: '#ecfdf3',
    color: '#027a48',
    fontSize: '12px',
    whiteSpace: 'nowrap'
  }
};

export default styles;
