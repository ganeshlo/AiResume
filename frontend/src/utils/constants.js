export const ROLES = Object.freeze({
  STUDENT:   'STUDENT',
  RECRUITER: 'RECRUITER',
  ADMIN:     'ADMIN',
});

export const APPLICATION_STATUS = Object.freeze({
  APPLIED:     'APPLIED',
  SCREENING:   'SCREENING',
  SHORTLISTED: 'SHORTLISTED',
  INTERVIEW:   'INTERVIEW',
  OFFER:       'OFFER',
  HIRED:       'HIRED',
  REJECTED:    'REJECTED',
  WITHDRAWN:   'WITHDRAWN',
});

export const STATUS_BADGE = {
  APPLIED:     'secondary',
  SCREENING:   'info',
  SHORTLISTED: 'primary',
  INTERVIEW:   'warning',
  OFFER:       'success',
  HIRED:       'success',
  REJECTED:    'danger',
  WITHDRAWN:   'dark',
};

// Mirror of backend `ALLOWED_TRANSITIONS` (apps/applications/constants.py).
// Keys = current status; values = statuses the recruiter is allowed to move TO.
export const ALLOWED_TRANSITIONS = Object.freeze({
  APPLIED:     ['SCREENING', 'REJECTED'],
  SCREENING:   ['SHORTLISTED', 'REJECTED'],
  SHORTLISTED: ['INTERVIEW', 'REJECTED'],
  INTERVIEW:   ['OFFER', 'REJECTED'],
  OFFER:       ['HIRED', 'REJECTED'],
  HIRED:       [],
  REJECTED:    [],
  WITHDRAWN:   [],
});

// Statuses from which the *student* may withdraw.
export const WITHDRAWABLE = new Set(['APPLIED', 'SCREENING', 'SHORTLISTED', 'INTERVIEW', 'OFFER']);

export const APP_NAME = import.meta.env.VITE_APP_NAME || 'SmartHire AI';
