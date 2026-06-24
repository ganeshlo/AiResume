import { useState } from 'react';
import { Button, Card, Stack } from 'react-bootstrap';
import { toast } from 'react-toastify';

import EntityFormModal from './EntityFormModal.jsx';

/**
 * Reusable profile sub-section with list + add/edit/delete, backed by a
 * REST sub-resource (`api.create/update/remove`).
 *
 * Props:
 *   title, icon            – header
 *   items                  – array to render
 *   fields                 – EntityFormModal schema
 *   renderItem(item)       – JSX for one row
 *   api                    – { create, update, remove }
 *   onChanged()            – called after any mutation (reload profile)
 *   emptyText, addLabel
 */
export default function CrudSection({
  title, icon, items = [], fields, renderItem, api,
  onChanged, emptyText = 'Nothing here yet.', addLabel = 'Add',
}) {
  const [modal, setModal]   = useState(null);   // { mode:'add'|'edit', item }
  const [saving, setSaving] = useState(false);

  const open = (mode, item = null) => setModal({ mode, item });
  const close = () => setModal(null);

  const submit = async (payload) => {
    setSaving(true);
    try {
      if (modal.mode === 'edit') await api.update(modal.item.id, payload);
      else await api.create(payload);
      toast.success(`${title} saved`);
      close();
      onChanged?.();
    } catch (err) {
      const data = err.response?.data;
      const msg = data?.error?.message
        || (data && typeof data === 'object' ? Object.values(data)[0] : null)
        || 'Could not save.';
      toast.error(Array.isArray(msg) ? msg[0] : msg);
    } finally {
      setSaving(false);
    }
  };

  const remove = async (item) => {
    if (!window.confirm(`Remove this ${title.toLowerCase()} entry?`)) return;
    try {
      await api.remove(item.id);
      toast.success('Removed');
      onChanged?.();
    } catch {
      toast.error('Could not remove.');
    }
  };

  return (
    <Card className="shadow-sm mb-4">
      <Card.Header className="bg-white d-flex justify-content-between align-items-center">
        <span className="fw-semibold"><i className={`bi ${icon} me-2`} />{title}</span>
        <Button size="sm" variant="outline-primary" onClick={() => open('add')}>
          <i className="bi bi-plus-lg me-1" />{addLabel}
        </Button>
      </Card.Header>
      <Card.Body>
        {items.length === 0 ? (
          <div className="text-muted small text-center py-3">{emptyText}</div>
        ) : (
          <Stack gap={3}>
            {items.map((item) => (
              <div key={item.id} className="d-flex justify-content-between align-items-start gap-2">
                <div className="flex-grow-1" style={{ minWidth: 0 }}>{renderItem(item)}</div>
                <div className="d-flex gap-1 flex-shrink-0">
                  <Button size="sm" variant="link" className="text-secondary p-1"
                          title="Edit" onClick={() => open('edit', item)}>
                    <i className="bi bi-pencil" />
                  </Button>
                  <Button size="sm" variant="link" className="text-danger p-1"
                          title="Remove" onClick={() => remove(item)}>
                    <i className="bi bi-trash" />
                  </Button>
                </div>
              </div>
            ))}
          </Stack>
        )}
      </Card.Body>

      <EntityFormModal
        show={!!modal}
        title={`${modal?.mode === 'edit' ? 'Edit' : addLabel} ${title.toLowerCase()}`}
        fields={fields}
        initial={modal?.item}
        onSubmit={submit}
        onHide={close}
        saving={saving}
      />
    </Card>
  );
}
