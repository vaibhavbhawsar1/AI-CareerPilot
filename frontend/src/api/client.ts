const API_BASE = import.meta.env.VITE_API_URL || '/api/v1';

export function getStoredToken(): string | null {
  return sessionStorage.getItem('careerpilot_token');
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const token = getStoredToken();
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string> | undefined),
  };

  if (!(options.body instanceof FormData) && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (res.status === 204) {
    return undefined as T;
  }

  const data = await res.json().catch(() => ({}));
  if (res.status === 401 && !path.startsWith('/auth/')) {
    sessionStorage.removeItem('careerpilot_token');
    sessionStorage.removeItem('careerpilot_user');
    sessionStorage.removeItem('careerpilot_boot_id');
    localStorage.removeItem('careerpilot_token');
    localStorage.removeItem('careerpilot_user');
    window.dispatchEvent(new Event('careerpilot:unauthorized'));
  }
  if (!res.ok) {
    throw new Error(data.detail || `Request failed (${res.status})`);
  }
  return data as T;
}

export async function downloadResumeFile(resumeId: number, format: 'pdf' | 'docx' | 'tex', filename: string) {
  const token = getStoredToken();
  const res = await fetch(`${API_BASE}/resumes/${resumeId}/export?format=${format}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!res.ok) {
    throw new Error('Failed to export resume');
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `${filename}.${format}`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}
