import React from 'react';

import styles from '../styles';


// עיגול עם ראשי התיבות של שם המשתמשת. style מאפשר צבע אחר מברירת המחדל
function Avatar({ fullName, size, style }) {
  const initials = String(fullName || '')
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0])
    .join('');

  const dimensions = size
    ? { width: `${size}px`, height: `${size}px` }
    : {};

  return (
    <span
      style={{ ...styles.avatar, ...dimensions, ...style }}
      aria-hidden="true"
    >
      {initials}
    </span>
  );
}

export default Avatar;
