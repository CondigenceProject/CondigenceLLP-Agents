import React, { useState, useEffect } from 'react';
import {
  Users,
  UserPlus,
  ShieldCheck,
  ShieldAlert,
  Key,
  Trash2,
  RefreshCw,
  CheckCircle2,
  AlertCircle,
  Mail,
  Clock
} from 'lucide-react';

export default function UsersAdminView({ apiBase, authToken }) {
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(false);
  const [inviteEmail, setInviteEmail] = useState('');
  const [inviteRole, setInviteRole] = useState('ADMIN');
  const [actionMsg, setActionMsg] = useState('');
  const [errorMsg, setErrorMsg] = useState('');

  const authHeaders = {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${authToken}`
  };

  const fetchUsers = async () => {
    try {
      const res = await fetch(`${apiBase}/api/v1/admin/users`, { headers: authHeaders });
      if (res.ok) {
        setUsers(await res.json());
      }
    } catch (err) {
      console.error('Error fetching users:', err);
    }
  };

  useEffect(() => {
    fetchUsers();
  }, []);

  const handleInvite = async (e) => {
    e.preventDefault();
    if (!inviteEmail.trim()) return;
    setLoading(true);
    setActionMsg('');
    setErrorMsg('');

    try {
      const res = await fetch(`${apiBase}/api/v1/admin/users/invite`, {
        method: 'POST',
        headers: authHeaders,
        body: JSON.stringify({ email: inviteEmail.trim(), role: inviteRole })
      });
      const data = await res.json();
      if (res.ok) {
        setActionMsg(`✅ ${data.message}`);
        setInviteEmail('');
        fetchUsers();
        setTimeout(() => setActionMsg(''), 5000);
      } else {
        setErrorMsg(data.detail || 'Invitation failed.');
      }
    } catch (err) {
      setErrorMsg('Failed to connect to invite service.');
    } finally {
      setLoading(false);
    }
  };

  const handleToggleStatus = async (user) => {
    const newStatus = user.status === 'ACTIVE' ? 'SUSPENDED' : 'ACTIVE';
    setActionMsg('');
    setErrorMsg('');
    try {
      const res = await fetch(`${apiBase}/api/v1/admin/users/${user.id}`, {
        method: 'PATCH',
        headers: authHeaders,
        body: JSON.stringify({ status: newStatus })
      });
      const data = await res.json();
      if (res.ok) {
        setActionMsg(`User ${user.email} status updated to ${newStatus}.`);
        fetchUsers();
        setTimeout(() => setActionMsg(''), 4000);
      } else {
        setErrorMsg(data.detail || 'Could not update user status.');
      }
    } catch (err) {
      setErrorMsg('Error updating user.');
    }
  };

  const handleRevokeSessions = async (user) => {
    setActionMsg('');
    setErrorMsg('');
    try {
      const res = await fetch(`${apiBase}/api/v1/admin/users/${user.id}/revoke-sessions`, {
        method: 'POST',
        headers: authHeaders
      });
      const data = await res.json();
      if (res.ok) {
        setActionMsg(`✅ ${data.message}`);
        setTimeout(() => setActionMsg(''), 4000);
      } else {
        setErrorMsg(data.detail || 'Could not revoke sessions.');
      }
    } catch (err) {
      setErrorMsg('Error revoking sessions.');
    }
  };

  const handleDeleteUser = async (user) => {
    if (!window.confirm(`Are you sure you want to delete user ${user.email}? This cannot be undone.`)) return;
    setActionMsg('');
    setErrorMsg('');
    try {
      const res = await fetch(`${apiBase}/api/v1/admin/users/${user.id}`, {
        method: 'DELETE',
        headers: authHeaders
      });
      const data = await res.json();
      if (res.ok) {
        setActionMsg(`✅ ${data.message}`);
        fetchUsers();
        setTimeout(() => setActionMsg(''), 4000);
      } else {
        setErrorMsg(data.detail || 'Could not delete user.');
      }
    } catch (err) {
      setErrorMsg('Error deleting user.');
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      {/* Notifications */}
      {actionMsg && (
        <div style={{
          background: 'rgba(16, 185, 129, 0.15)',
          border: '1px solid rgba(16, 185, 129, 0.3)',
          borderRadius: '8px',
          padding: '10px 14px',
          color: '#34d399',
          fontSize: '0.84rem',
          display: 'flex',
          alignItems: 'center',
          gap: '8px'
        }}>
          <CheckCircle2 size={16} />
          <span>{actionMsg}</span>
        </div>
      )}

      {errorMsg && (
        <div style={{
          background: 'rgba(239, 68, 68, 0.15)',
          border: '1px solid rgba(239, 68, 68, 0.3)',
          borderRadius: '8px',
          padding: '10px 14px',
          color: '#f87171',
          fontSize: '0.84rem',
          display: 'flex',
          alignItems: 'center',
          gap: '8px'
        }}>
          <AlertCircle size={16} />
          <span>{errorMsg}</span>
        </div>
      )}

      {/* Staff Invitation Card */}
      <div style={{
        background: 'rgba(15, 23, 42, 0.8)',
        border: '1px solid rgba(99, 102, 241, 0.3)',
        borderRadius: '14px',
        padding: '20px 24px'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '14px' }}>
          <UserPlus size={18} color="#818cf8" />
          <h3 style={{ fontSize: '1rem', fontWeight: 600, color: '#f8fafc', margin: 0 }}>
            Invite Operations Staff (ADMIN)
          </h3>
        </div>

        <form onSubmit={handleInvite} style={{ display: 'flex', gap: '12px', alignItems: 'center', flexWrap: 'wrap' }}>
          <div style={{ position: 'relative', flex: 1, minWidth: '240px' }}>
            <Mail size={16} color="#64748b" style={{ position: 'absolute', left: '12px', top: '12px' }} />
            <input
              type="email"
              required
              placeholder="staff@condigence.com"
              value={inviteEmail}
              onChange={(e) => setInviteEmail(e.target.value)}
              style={{
                width: '100%',
                padding: '10px 12px 10px 38px',
                background: 'rgba(0, 0, 0, 0.3)',
                border: '1px solid rgba(255, 255, 255, 0.12)',
                borderRadius: '8px',
                color: '#f8fafc',
                fontSize: '0.84rem'
              }}
            />
          </div>

          <select
            value={inviteRole}
            onChange={(e) => setInviteRole(e.target.value)}
            style={{
              padding: '10px 14px',
              background: 'rgba(0, 0, 0, 0.4)',
              border: '1px solid rgba(255, 255, 255, 0.12)',
              borderRadius: '8px',
              color: '#f8fafc',
              fontSize: '0.84rem'
            }}
          >
            <option value="ADMIN">Role: ADMIN (Staff)</option>
            <option value="OWNER">Role: OWNER (Partner)</option>
          </select>

          <button
            type="submit"
            disabled={loading}
            className="btn btn-primary"
            style={{ padding: '10px 20px', fontSize: '0.84rem' }}
          >
            {loading ? 'Sending...' : 'Dispatch Invite'}
          </button>
        </form>
      </div>

      {/* Users Registry Table */}
      <div style={{
        background: 'rgba(15, 23, 42, 0.8)',
        border: '1px solid rgba(255, 255, 255, 0.08)',
        borderRadius: '14px',
        overflow: 'hidden'
      }}>
        <div style={{
          padding: '16px 20px',
          borderBottom: '1px solid rgba(255, 255, 255, 0.08)',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center'
        }}>
          <h3 style={{ fontSize: '0.98rem', fontWeight: 600, color: '#f8fafc', margin: 0 }}>
            System Users & Role Privileges ({users.length})
          </h3>
          <button
            onClick={fetchUsers}
            style={{
              background: 'none',
              border: 'none',
              color: '#94a3b8',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              fontSize: '0.78rem'
            }}
          >
            <RefreshCw size={14} /> Refresh
          </button>
        </div>

        <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.82rem' }}>
          <thead>
            <tr style={{ background: 'rgba(0, 0, 0, 0.3)', borderBottom: '1px solid rgba(255, 255, 255, 0.05)', color: '#64748b' }}>
              <th style={{ padding: '12px 16px' }}>User / Name</th>
              <th style={{ padding: '12px 16px' }}>Role</th>
              <th style={{ padding: '12px 16px' }}>Status</th>
              <th style={{ padding: '12px 16px' }}>Email Domain</th>
              <th style={{ padding: '12px 16px' }}>Joined Date</th>
              <th style={{ padding: '12px 16px', textAlign: 'right' }}>Security Actions</th>
            </tr>
          </thead>
          <tbody>
            {users.map((u) => (
              <tr key={u.id} style={{ borderBottom: '1px solid rgba(255, 255, 255, 0.04)' }}>
                <td style={{ padding: '12px 16px' }}>
                  <div style={{ fontWeight: 600, color: '#f1f5f9' }}>{u.full_name || 'Anonymous User'}</div>
                  <div style={{ fontSize: '0.74rem', color: '#94a3b8' }}>{u.email}</div>
                </td>
                <td style={{ padding: '12px 16px' }}>
                  <span className={`type-pill ${u.role.toLowerCase()}`} style={{ fontSize: '0.74rem' }}>
                    {u.role}
                  </span>
                </td>
                <td style={{ padding: '12px 16px' }}>
                  <span style={{
                    color: u.status === 'ACTIVE' ? '#34d399' : '#f87171',
                    background: u.status === 'ACTIVE' ? 'rgba(16, 185, 129, 0.1)' : 'rgba(239, 68, 68, 0.1)',
                    padding: '2px 8px',
                    borderRadius: '10px',
                    fontSize: '0.72rem',
                    fontWeight: 600
                  }}>
                    {u.status}
                  </span>
                </td>
                <td style={{ padding: '12px 16px', color: '#94a3b8' }}>
                  {u.email_domain || '—'}
                </td>
                <td style={{ padding: '12px 16px', color: '#64748b' }}>
                  {new Date(u.created_at).toLocaleDateString()}
                </td>
                <td style={{ padding: '12px 16px', textAlign: 'right' }}>
                  <div style={{ display: 'inline-flex', gap: '8px' }}>
                    {/* Suspend / Reactivate */}
                    <button
                      onClick={() => handleToggleStatus(u)}
                      style={{
                        background: u.status === 'ACTIVE' ? 'rgba(239, 68, 68, 0.1)' : 'rgba(16, 185, 129, 0.1)',
                        border: '1px solid rgba(255, 255, 255, 0.08)',
                        color: u.status === 'ACTIVE' ? '#f87171' : '#34d399',
                        padding: '4px 8px',
                        borderRadius: '6px',
                        fontSize: '0.74rem',
                        cursor: 'pointer'
                      }}
                    >
                      {u.status === 'ACTIVE' ? 'Suspend' : 'Activate'}
                    </button>

                    {/* Revoke Sessions */}
                    <button
                      onClick={() => handleRevokeSessions(u)}
                      title="Invalidate all active sessions"
                      style={{
                        background: 'rgba(255, 255, 255, 0.05)',
                        border: '1px solid rgba(255, 255, 255, 0.08)',
                        color: '#a5b4fc',
                        padding: '4px 8px',
                        borderRadius: '6px',
                        fontSize: '0.74rem',
                        cursor: 'pointer'
                      }}
                    >
                      Revoke
                    </button>

                    {/* Delete */}
                    <button
                      onClick={() => handleDeleteUser(u)}
                      title="Permanently Delete User"
                      style={{
                        background: 'rgba(239, 68, 68, 0.15)',
                        border: 'none',
                        color: '#f87171',
                        padding: '4px 8px',
                        borderRadius: '6px',
                        cursor: 'pointer'
                      }}
                    >
                      <Trash2 size={14} />
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

