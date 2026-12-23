import React, { useState } from 'react';

import styles from '../styles';
import { updateGroup } from '../api';


const ICON_OPTIONS = [
  ['👥', 'אנשים'],
  ['🎨', 'יצירה'],
  ['⚽', 'ספורט'],
  ['📚', 'לימוד'],
  ['🎉', 'חגיגה'],
  ['🍕', 'אוכל'],
  ['✈️', 'טיול'],
  ['🎵', 'מוזיקה']
];

const COLOR_PATTERN = /^#[0-9A-Fa-f]{6}$/;


// US 98 / Task 233 – טופס עריכת פרטי קבוצה עם תצוגה מקדימה
function EditGroupForm({ group, token, onSaved, onCancel }) {
  const [name, setName] = useState(group.name || '');
  const [description, setDescription] = useState(group.description || '');
  const [icon, setIcon] = useState(group.icon || '👥');
  const [color, setColor] = useState(
    COLOR_PATTERN.test(group.color || '') ? group.color : '#4f46e5'
  );
  const [error, setError] = useState('');
  const [isSaving, setIsSaving] = useState(false);

  // סמל שנשמר בעבר ואינו ברשימה נשאר זמין לבחירה
  const iconOptions = ICON_OPTIONS.some(([value]) => value === group.icon)
    || !group.icon
    ? ICON_OPTIONS
    : [[group.icon, 'הסמל הנוכחי'], ...ICON_OPTIONS];

  // רק השדות שהשתנו נשלחים לשרת
  const changes = {};

  if (name.trim() !== (group.name || '')) {
    changes.name = name.trim();
  }

  if (description.trim() !== (group.description || '')) {
    changes.description = description.trim();
  }

  if (icon !== group.icon) {
    changes.icon = icon;
  }

  if (color.toLowerCase() !== (group.color || '').toLowerCase()) {
    changes.color = color;
  }

  const hasChanges = Object.keys(changes).length > 0;

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError('');

    if (!name.trim()) {
      setError('צריך להזין שם לקבוצה');
      return;
    }

    if (!hasChanges) {
      setError('לא בוצעו שינויים');
      return;
    }

    setIsSaving(true);

    try {
      const updated = await updateGroup(group.id, changes, token);
      onSaved(updated);
    } catch (saveError) {
      setError(saveError.message || 'עדכון פרטי הקבוצה נכשל');
      setIsSaving(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} style={formStyles.wrapper}>
      <h3 style={{ margin: '0 0 12px' }}>עריכת פרטי הקבוצה</h3>

      <label style={styles.label} htmlFor="editGroupName">
        שם הקבוצה
      </label>
      <input
        id="editGroupName"
        style={styles.input}
        value={name}
        onChange={(event) => setName(event.target.value)}
        required
        maxLength={80}
      />

      <label style={styles.label} htmlFor="editGroupDescription">
        תיאור הקבוצה
      </label>
      <textarea
        id="editGroupDescription"
        style={{ ...styles.input, minHeight: '76px', resize: 'vertical' }}
        placeholder="כמה מילים על הקבוצה..."
        value={description}
        onChange={(event) => setDescription(event.target.value)}
        maxLength={500}
      />

      <div style={styles.choiceRow}>
        <div style={{ flex: 1 }}>
          <label style={styles.label} htmlFor="editGroupIcon">
            סמל
          </label>
          <select
            id="editGroupIcon"
            style={styles.input}
            value={icon}
            onChange={(event) => setIcon(event.target.value)}
          >
            {iconOptions.map(([value, label]) => (
              <option key={value} value={value}>
                {value} {label}
              </option>
            ))}
          </select>
        </div>

        <div style={{ flex: 1 }}>
          <label style={styles.label} htmlFor="editGroupColor">
            צבע העיצוב
          </label>
          <input
            id="editGroupColor"
            type="color"
            style={{ ...styles.input, height: '48px', padding: '4px' }}
            value={color}
            onChange={(event) => setColor(event.target.value)}
          />
        </div>
      </div>

      {/* קריטריון 5 – תצוגה מקדימה לפני השמירה */}
      <p style={{ ...styles.label, marginTop: '6px' }}>תצוגה מקדימה</p>

      <div
        aria-label="תצוגה מקדימה של הקבוצה"
        style={{ ...formStyles.preview, borderRight: `6px solid ${color}` }}
      >
        <div style={{ ...formStyles.previewIcon, background: color }}>
          {icon}
        </div>

        <div style={{ minWidth: 0 }}>
          <strong>{name.trim() || 'שם הקבוצה'}</strong>
          <p style={{ ...styles.muted, margin: '4px 0 0' }}>
            {description.trim() || 'אין תיאור לקבוצה'}
          </p>
        </div>
      </div>

      {error && (
        <p aria-live="polite" style={styles.errorText}>{error}</p>
      )}

      <div style={{ display: 'flex', gap: '10px', marginTop: '14px' }}>
        <button
          type="submit"
          style={{
            ...styles.primaryButton,
            marginTop: 0,
            flex: 1,
            opacity: hasChanges && !isSaving ? 1 : 0.6
          }}
          disabled={isSaving}
        >
          {isSaving ? 'שומרת...' : 'שמירת השינויים'}
        </button>

        <button
          type="button"
          style={{ ...styles.ghostButton, marginTop: 0 }}
          onClick={onCancel}
          disabled={isSaving}
        >
          ביטול
        </button>
      </div>
    </form>
  );
}


const formStyles = {
  wrapper: {
    marginTop: '16px',
    paddingTop: '14px',
    borderTop: '1px solid #ecedf5'
  },

  preview: {
    display: 'flex',
    alignItems: 'center',
    gap: '12px',
    padding: '14px',
    background: '#ffffff',
    borderRadius: '12px',
    border: '1px solid #e3e5f0'
  },

  previewIcon: {
    width: '44px',
    height: '44px',
    borderRadius: '12px',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    fontSize: '22px',
    flexShrink: 0
  }
};

export default EditGroupForm;
