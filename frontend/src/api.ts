export interface User {
  id: number;
  email: string;
  first_name: string;
  last_name: string;
  created_at: string;
  updated_at: string;
}

export interface TokenPair {
  access: string;
  refresh: string;
}

export interface Session {
  user: User;
  token: TokenPair;
}

export interface Registration {
  email: string;
  password: string;
  first_name: string;
  last_name: string;
}

export interface DataList {
  data: Record<string, unknown>[];
  page: number;
  page_size: number;
  total_page: number;
  total_data: number;
  data_schema: { name: string; fields: { name: string; type: string }[] };
}

export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
  ) {
    super(message);
  }
}

const TOKEN_KEY = "clean-architecture.token";

// Read from storage every time: another tab may have rotated or removed the token.
function loadToken(): TokenPair | null {
  const stored = localStorage.getItem(TOKEN_KEY);
  return stored ? (JSON.parse(stored) as TokenPair) : null;
}

const saveToken = (token: TokenPair) => localStorage.setItem(TOKEN_KEY, JSON.stringify(token));
const clearToken = () => localStorage.removeItem(TOKEN_KEY);

export const hasToken = () => loadToken() !== null;

async function send<T>(path: string, init: RequestInit = {}): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api/v1${path}`, init);
  } catch {
    throw new ApiError(0, "Cannot reach the server. Check your connection and try again.");
  }
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    throw new ApiError(response.status, body?.message ?? `Request failed (${response.status})`);
  }
  return body as T;
}

function post<T>(path: string, body: unknown): Promise<T> {
  return send<T>(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

let refreshing: Promise<TokenPair> | null = null;

// Refresh tokens are single use, so parallel requests must share one refresh.
function refreshToken(rejected: TokenPair): Promise<TokenPair> {
  const current = loadToken();
  if (current && current.access !== rejected.access) return Promise.resolve(current);
  refreshing ??= post<Session>("/users/refresh-token", { refresh_token: rejected.refresh })
    .then(({ token }) => {
      saveToken(token);
      return token;
    })
    .finally(() => {
      refreshing = null;
    });
  return refreshing;
}

async function authorized<T>(path: string): Promise<T> {
  const token = loadToken();
  if (!token) throw new ApiError(401, "Please sign in again.");
  const get = ({ access }: TokenPair) =>
    send<T>(path, { headers: { Authorization: `Bearer ${access}` } });

  try {
    return await get(token);
  } catch (error) {
    if (!(error instanceof ApiError) || error.status !== 401) throw error;
  }
  let renewed: TokenPair;
  try {
    renewed = await refreshToken(token);
  } catch (error) {
    // The API answers 400 to a refresh token it no longer accepts.
    if (error instanceof ApiError && error.status === 400) {
      clearToken();
      throw new ApiError(401, "Your session has ended. Please sign in again.");
    }
    throw error;
  }
  return get(renewed);
}

export const register = (registration: Registration) =>
  post<User>("/users/register", registration);

export async function login(email: string, password: string): Promise<User> {
  const { user, token } = await post<Session>("/users/login", { email, password });
  saveToken(token);
  return user;
}

export async function logout(): Promise<void> {
  const token = loadToken();
  clearToken();
  if (token) await post("/users/logout", { refresh_token: token.refresh });
}

export const getProfile = () => authorized<User>("/users/profile");

export const getData = (slug: string, page: number, pageSize: number) =>
  authorized<DataList>(`/data/${slug}?_page=${page}&_pageSize=${pageSize}`);
