import { useRef, useState } from 'react';
import { Button, Card, Spinner } from 'react-bootstrap';
import { toast } from 'react-toastify';

import { studentsApi } from '@api/students.api';
import EntityFormModal from './EntityFormModal.jsx';

const BASIC_FIELDS = [
  { name: 'first_name', label: 'First name', type: 'text', required: true, col: 6 },
  { name: 'last_name',  label: 'Last name',  type: 'text', required: true, col: 6 },
  { name: 'headline',   label: 'Headline',   type: 'text', col: 12,
    placeholder: 'e.g. Full-stack engineer · React + Django' },
  { name: 'bio',        label: 'About',      type: 'textarea', rows: 4, col: 12,
    placeholder: 'A short professional summary…' },
  { name: 'location',   label: 'Location',   type: 'text', col: 6, placeholder: 'City, Country' },
  { name: 'years_experience', label: 'Years of experience', type: 'number', step: 0.5, col: 6 },
  { name: 'phone',      label: 'Phone',      type: 'text', col: 6 },
  { name: 'linkedin_url', label: 'LinkedIn URL', type: 'url', col: 6 },
  { name: 'github_url',   label: 'GitHub URL',   type: 'url', col: 6 },
  { name: 'portfolio_url', label: 'Portfolio / website', type: 'url', col: 6 },
];

function CompletenessRing({ value }) {
  const r = 26, c = 2 * Math.PI * r;
  const color = value >= 80 ? '#16a34a' : value >= 50 ? '#2563eb' : '#d97706';
  return (
    <div className="position-relative" style={{ width: 64, height: 64 }} title="Profile strength">
      <svg width="64" height="64">
        <circle cx="32" cy="32" r={r} fill="none" stroke="#e9ecef" strokeWidth="6" />
        <circle
          cx="32" cy="32" r={r} fill="none" stroke={color} strokeWidth="6"
          strokeLinecap="round" strokeDasharray={c}
          strokeDashoffset={c - (c * value) / 100}
          transform="rotate(-90 32 32)"
          style={{ transition: 'stroke-dashoffset .5s ease' }}
        />
      </svg>
      <span className="position-absolute top-50 start-50 translate-middle fw-bold small">
        {value}%
      </span>
    </div>
  );
}

function initials(p) {
  return `${(p.first_name || '')[0] || ''}${(p.last_name || '')[0] || ''}`.toUpperCase()
    || (p.email || '?')[0].toUpperCase();
}

const LINKS = [
  { key: 'linkedin_url', icon: 'bi-linkedin', label: 'LinkedIn' },
  { key: 'github_url',   icon: 'bi-github',   label: 'GitHub' },
  { key: 'portfolio_url', icon: 'bi-globe',   label: 'Portfolio' },
];

export default function ProfileHeader({ profile, onChanged }) {
  const [editing, setEditing] = useState(false);
  const [saving, setSaving]   = useState(false);
  const [uploading, setUploading] = useState(false);
  const fileRef = useRef(null);

  const photo = profile.photo_url || profile.avatar_url;

  const save = async (payload) => {
    setSaving(true);
    try {
      await studentsApi.updateMe(payload);
      toast.success('Profile updated');
      setEditing(false);
      onChanged?.();
    } catch (err) {
      toast.error(err.response?.data?.error?.message || 'Save failed.');
    } finally {
      setSaving(false);
    }
  };

  const onPickFile = async (e) => {
    const file = e.target.files?.[0];
    e.target.value = '';            // allow re-selecting the same file later
    if (!file) return;
    if (!file.type.startsWith('image/')) { toast.error('Please choose an image file.'); return; }
    if (file.size > 5 * 1024 * 1024) { toast.error('Image too large (max 5 MB).'); return; }
    setUploading(true);
    try {
      await studentsApi.uploadAvatar(file);
      toast.success('Photo updated');
      onChanged?.();
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Could not upload photo.');
    } finally {
      setUploading(false);
    }
  };

  const removePhoto = async () => {
    if (!window.confirm('Remove your profile photo?')) return;
    try {
      await studentsApi.removeAvatar();
      toast.success('Photo removed');
      onChanged?.();
    } catch {
      toast.error('Could not remove photo.');
    }
  };

  const completeness = profile.completeness ?? 0;

  return (
    <Card className="shadow-sm overflow-hidden">
      <div style={{ height: 72, background: 'linear-gradient(135deg,#4f46e5,#7c3aed)' }} />
      <Card.Body className="pt-0 text-center">
        {/* Avatar with upload control */}
        <div className="position-relative d-inline-block" style={{ marginTop: -52 }}>
          {photo ? (
            <img
              src={photo} alt={profile.full_name}
              className="rounded-circle border border-3 border-white shadow-sm bg-white"
              style={{ width: 112, height: 112, objectFit: 'cover' }}
            />
          ) : (
            <div
              className="rounded-circle border border-3 border-white shadow-sm d-flex align-items-center justify-content-center text-white fw-bold mx-auto"
              style={{ width: 112, height: 112, fontSize: 40, background: '#6366f1' }}
            >
              {initials(profile)}
            </div>
          )}

          <button
            type="button"
            onClick={() => fileRef.current?.click()}
            disabled={uploading}
            title="Change photo"
            className="btn btn-primary rounded-circle position-absolute d-flex align-items-center justify-content-center p-0 shadow"
            style={{ width: 36, height: 36, right: 2, bottom: 2 }}
          >
            {uploading
              ? <Spinner size="sm" />
              : <i className="bi bi-camera-fill" />}
          </button>
          <input
            ref={fileRef} type="file" accept="image/*" hidden onChange={onPickFile}
          />
        </div>

        <h4 className="mt-2 mb-0">{profile.full_name || 'Your name'}</h4>
        <div className="text-muted">{profile.headline || 'Add a headline to stand out'}</div>

        {photo && (
          <button className="btn btn-link btn-sm text-muted p-0 mt-1" onClick={removePhoto}>
            Remove photo
          </button>
        )}

        {/* Completeness */}
        <div className="d-flex flex-column align-items-center my-3">
          <CompletenessRing value={completeness} />
          <div className="small text-muted mt-1">Profile {completeness}% complete</div>
        </div>

        <Button variant="outline-primary" className="w-100" onClick={() => setEditing(true)}>
          <i className="bi bi-pencil-square me-1" />Edit profile
        </Button>

        {/* Meta */}
        <div className="text-muted small mt-3 text-start">
          {profile.location && <div className="mb-1"><i className="bi bi-geo-alt me-2" />{profile.location}</div>}
          {Number(profile.years_experience) > 0 &&
            <div className="mb-1"><i className="bi bi-briefcase me-2" />{profile.years_experience} yrs experience</div>}
          <div className="mb-1 text-truncate"><i className="bi bi-envelope me-2" />{profile.email}</div>
          {profile.phone && <div className="mb-1"><i className="bi bi-telephone me-2" />{profile.phone}</div>}
        </div>

        {/* Contact links */}
        {LINKS.some((l) => profile[l.key]) && (
          <div className="d-flex flex-wrap gap-2 mt-2">
            {LINKS.filter((l) => profile[l.key]).map((l) => (
              <a
                key={l.key} href={profile[l.key]} target="_blank" rel="noreferrer"
                className="btn btn-sm btn-light border d-inline-flex align-items-center gap-1 flex-grow-1"
              >
                <i className={`bi ${l.icon}`} />{l.label}
              </a>
            ))}
          </div>
        )}

        {/* About */}
        {profile.bio && (
          <p className="mt-3 mb-0 text-body text-start small" style={{ whiteSpace: 'pre-wrap' }}>
            {profile.bio}
          </p>
        )}
      </Card.Body>

      <EntityFormModal
        show={editing}
        title="Edit profile"
        fields={BASIC_FIELDS}
        initial={profile}
        onSubmit={save}
        onHide={() => setEditing(false)}
        saving={saving}
      />
    </Card>
  );
}
