export interface SessionUser {
  id: string;
  username: string;
  display_name: string;
  role: "observer" | "admin" | "service";
}

export interface StoredSession {
  token: string;
  user: SessionUser;
}

const SESSION_KEY = "tomato-trace-session";

export function getSession(): StoredSession | null {
  const raw = localStorage.getItem(SESSION_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as StoredSession;
  } catch {
    localStorage.removeItem(SESSION_KEY);
    return null;
  }
}

export function saveSession(session: StoredSession): void {
  localStorage.setItem(SESSION_KEY, JSON.stringify(session));
}

export function clearSession(): void {
  localStorage.removeItem(SESSION_KEY);
}

export function getToken(): string | null {
  return getSession()?.token ?? null;
}
