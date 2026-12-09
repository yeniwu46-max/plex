export function passwordValid(value: string) {
  return Array.from(value).length >= 8 && Array.from(value).length <= 128
}

export function safeAuthRedirect(value: unknown, fallback: string) {
  if (typeof value !== 'string' || !value.startsWith('/') || value.startsWith('//') || /[\\\x00-\x20]/.test(value)) return fallback
  if (/^\/(login|register|reset-password|oauth)([/?#]|$)/.test(value)) return fallback
  return value
}
