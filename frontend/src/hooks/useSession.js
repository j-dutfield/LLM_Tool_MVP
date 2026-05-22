import { useState } from 'react';

export function useSession() {
  const [sessionId] = useState(() => crypto.randomUUID());
  return sessionId;
}
