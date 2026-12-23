import React from 'react';

import styles from '../styles';


// US 191 – מסך שעדיין לא נבנה, כדי שסרגל הניווט יהיה שלם
function ComingSoon({ title, description }) {
  return (
    <section style={styles.wideCard}>
      <h2 style={styles.sectionTitle}>
        {title}{' '}
        <span style={styles.badge}>בקרוב</span>
      </h2>

      <p style={styles.sectionSubtitle}>{description}</p>

      <p style={styles.muted}>
        המסך הזה בפיתוח ויתווסף באחד הספרינטים הקרובים.
      </p>
    </section>
  );
}

export default ComingSoon;
