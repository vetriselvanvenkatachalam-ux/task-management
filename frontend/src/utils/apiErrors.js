export function apiErrorMessage(error, fallback = 'Something went wrong') {
  const detail = error?.response?.data?.detail;
  if (Array.isArray(detail)) {
    return detail.map(item => item?.msg || 'Invalid input').join('; ');
  }
  if (typeof detail === 'string' && detail.trim()) return detail;
  return error?.message || fallback;
}
