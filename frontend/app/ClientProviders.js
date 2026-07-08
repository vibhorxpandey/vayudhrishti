'use client';

import { useEffect } from 'react';

export default function ClientProviders({ children }) {
  useEffect(() => {
    const originalFetch = window.fetch;
    window.fetch = async function () {
      let [resource, config] = arguments;
      if (typeof resource === 'string' && resource.startsWith('http')) {
        config = config || {};
        config.headers = {
          ...config.headers,
          'Bypass-Tunnel-Reminder': 'true'
        };
      }
      return originalFetch(resource, config);
    };
  }, []);

  return <>{children}</>;
}
