import { useEffect, useState } from 'react';


const PHONE_QUERY = '(max-width: 600px)';


// האם המסך ברוחב של טלפון. מתעדכן גם כשמשנים את רוחב החלון
function useIsPhone() {
  const [isPhone, setIsPhone] = useState(
    () => window.matchMedia(PHONE_QUERY).matches
  );

  useEffect(() => {
    const query = window.matchMedia(PHONE_QUERY);
    const update = () => setIsPhone(query.matches);

    query.addEventListener('change', update);

    return () => query.removeEventListener('change', update);
  }, []);

  return isPhone;
}

export default useIsPhone;
