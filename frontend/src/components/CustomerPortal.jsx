import React, { useState, useEffect } from 'react';
import {
  FolderKanban,
  Send,
  FileText,
  User,
  LogOut,
  Clock,
  CheckCircle2,
  AlertCircle,
  Building,
  Sparkles,
  ArrowRight,
  ShieldCheck
} from 'lucide-react';

export default function CustomerPortal({ apiBase, currentUser, authToken, onLogout }) {
  const [activeTab, setActiveTab] = useState('requests'); // 'requests' | 'new-request' | 'proposals' | 'profile'
  const [intakes, setIntakes] = useState([]);
  const [proposals, setProposals] = useState([]);
  const [profile, setProfile] = useState(currentUser || {});
  
  // New Request Form
  const [requirement, setRequirement] = useState('');
  const [timelineWeeks, setTimelineWeeks] = useState(3);
  const [budgetIndicative, setBudgetIndicative] = useState('');
  const [notes, setNotes] = useState('');
  
  // Profile update form
  const [fullName, setFullName] = useState(currentUser?.full_name || '');
  const [phone, setPhone] = useState(currentUser?.phone || '');

  const [loading, setLoading] = useState(false);
  const [statusMsg, setStatusMsg] = useState('');
  const [errorMsg, setErrorMsg] = useState('');

  const authHeaders = {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${authToken}`
  };

  const fetchCustomerData = async () => {
    try {
      // 1. Intakes
      const iRes = await fetch(`${apiBase}/api/v1/portal/intakes`, { headers: authHeaders });
      if (iRes.ok) setIntakes(await iRes.json());

      // 2. Proposals
      const pRes = await fetch(`${apiBase}/api/v1/portal/proposals`, { headers: authHeaders });
      if (pRes.ok) setProposals(await pRes.json());

      // 3. Profile
      const profRes = await fetch(`${apiBase}/api/v1/portal/profile`, { headers: authHeaders });
      if (profRes.ok) {
        const pData = await profRes.json();
        setProfile(pData);
        setFullName(pData.full_name || '');
        setPhone(pData.phone || '');
      }
    } catch (err) {
      console.error('Error fetching portal data:', err);
    }
  };

  useEffect(() => {
    fetchCustomerData();
    const interval = setInterval(fetchCustomerData, 6000);
    return () => clearInterval(interval);
  }, []);

  const handleSubmitIntake = async (e) => {
    e.preventDefault();
    if (!requirement.trim()) return;
    setLoading(true);
    setStatusMsg('');
    setErrorMsg('');

    try {
      const res = await fetch(`${apiBase}/api/v1/portal/intakes`, {
        method: 'POST',
        headers: authHeaders,
        body: JSON.stringify({
          requirement: requirement.trim(),
          timeline_weeks: Number(timelineWeeks) || 3,
          budget_indicative: budgetIndicative ? Number(budgetIndicative) : undefined,
          notes: notes.trim() || undefined
        })
      });

      if (res.ok) {
        setStatusMsg('✅ Project request submitted successfully! An Operations Admin is reviewing your scope.');
        setRequirement('');
        setNotes('');
        setActiveTab('requests');
        fetchCustomerData();
        setTimeout(() => setStatusMsg(''), 6000);
      } else {
        const errJson = await res.json().catch(() => ({}));
        setErrorMsg(errJson.detail || 'Could not submit request.');
      }
    } catch (err) {
      setErrorMsg('Failed to connect to portal service.');
    } finally {
      setLoading(false);
    }
  };

  const handleUpdateProfile = async (e) => {
    e.preventDefault();
    setLoading(true);
    setStatusMsg('');
    setErrorMsg('');
    try {
      const res = await fetch(`${apiBase}/api/v1/portal/profile`, {
        method: 'PATCH',
        headers: authHeaders,
        body: JSON.stringify({ full_name: fullName.trim(), phone: phone.trim() })
      });
      if (res.ok) {
        setStatusMsg('Profile updated successfully.');
        fetchCustomerData();
        setTimeout(() => setStatusMsg(''), 4000);
      } else {
        setErrorMsg('Failed to update profile.');
      }
    } catch (err) {
      setErrorMsg('Error updating profile.');
    } finally {
      setLoading(false);
    }
  };

  const handlePortalExport = async (ticketId, fmt) => {
    try {
      const res = await fetch(`${apiBase}/api/v1/portal/proposals/${ticketId}/export?fmt=${fmt}`, {
        headers: { 'Authorization': `Bearer ${authToken}` }
      });
      if (!res.ok) {
        setErrorMsg(`Could not download ${fmt.toUpperCase()} file.`);
        return;
      }
      const blob = await res.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `Condigence_${ticketId}.${fmt}`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
    } catch (e) {
      setErrorMsg('Failed to export proposal.');
    }
  };

  const handlePortalPrototype = async (ticketId) => {
    try {
      const res = await fetch(`${apiBase}/api/v1/portal/proposals/${ticketId}/prototype`, {
        headers: { 'Authorization': `Bearer ${authToken}` }
      });
      if (!res.ok) return;
      const htmlText = await res.text();
      const blob = new Blob([htmlText], { type: 'text/html' });
      window.open(window.URL.createObjectURL(blob), '_blank', 'noopener,noreferrer');
    } catch (e) {}
  };

  const handleAcceptProposal = async (ticketId) => {
    try {
      const res = await fetch(`${apiBase}/api/v1/portal/proposals/${ticketId}/accept`, {
        method: 'POST',
        headers: authHeaders
      });
      if (res.ok) {
        setStatusMsg('Awesome! Your kickoff confirmation has been received. Milestone 1 is now active!');
        fetchCustomerData();
      }
    } catch (e) {
      setErrorMsg('Failed to confirm acceptance.');
    }
  };

  return (
    <div style={{ minHeight: '100vh', background: 'var(--bg-primary)', display: 'flex', flexDirection: 'column' }}>
      {/* Top Navigation */}
      <header style={{
        background: 'rgba(15, 23, 42, 0.9)',
        backdropFilter: 'blur(20px)',
        borderBottom: '1px solid rgba(255, 255, 255, 0.08)',
        padding: '16px 32px',
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        position: 'sticky',
        top: 0,
        zIndex: 40
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
          <div style={{
            width: '38px',
            height: '38px',
            background: 'linear-gradient(135deg, #6366f1, #3b82f6)',
            borderRadius: '10px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            boxShadow: '0 0 15px rgba(99, 102, 241, 0.4)'
          }}>
            <Sparkles size={20} color="#fff" />
          </div>
          <div>
            <h2 style={{ fontSize: '1.1rem', fontWeight: 700, margin: 0, color: '#f8fafc' }}>
              Condigence Client Portal
            </h2>
            <div style={{ fontSize: '0.74rem', color: '#94a3b8', display: 'flex', alignItems: 'center', gap: '6px' }}>
              <Building size={12} />
              <span>{profile?.email_domain ? profile.email_domain.toUpperCase() : 'Enterprise Partner'}</span>
              <span>•</span>
              <span style={{ color: '#34d399', display: 'flex', alignItems: 'center', gap: '3px' }}>
                <ShieldCheck size={12} /> Verified Official Business
              </span>
            </div>
          </div>
        </div>

        {/* User Info & Logout */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
          <div style={{ textAlign: 'right' }}>
            <div style={{ fontSize: '0.84rem', fontWeight: 600, color: '#e2e8f0' }}>{profile?.full_name || 'Client'}</div>
            <div style={{ fontSize: '0.74rem', color: '#64748b' }}>{profile?.email || ''}</div>
          </div>
          <button
            onClick={onLogout}
            style={{
              background: 'rgba(239, 68, 68, 0.1)',
              border: '1px solid rgba(239, 68, 68, 0.25)',
              color: '#f87171',
              padding: '8px 14px',
              borderRadius: '8px',
              fontSize: '0.8rem',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              cursor: 'pointer'
            }}
          >
            <LogOut size={14} />
            <span>Sign Out</span>
          </button>
        </div>
      </header>

      {/* Main Content Area */}
      <div style={{ maxWidth: '1100px', width: '100%', margin: '0 auto', padding: '32px 24px', flex: 1 }}>
        {/* Navigation Tabs */}
        <div style={{
          display: 'flex',
          gap: '8px',
          borderBottom: '1px solid rgba(255, 255, 255, 0.08)',
          marginBottom: '28px'
        }}>
          {[
            { id: 'requests', label: 'My Project Requests', icon: FolderKanban, badge: intakes.length },
            { id: 'new-request', label: '+ Submit New Directive', icon: Send },
            { id: 'proposals', label: 'Proposals & SOWs', icon: FileText, badge: proposals.length },
            { id: 'profile', label: 'Organization Profile', icon: User }
          ].map((tab) => {
            const Icon = tab.icon;
            const isActive = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '8px',
                  padding: '12px 18px',
                  background: 'none',
                  border: 'none',
                  borderBottom: isActive ? '2px solid #6366f1' : '2px solid transparent',
                  color: isActive ? '#a5b4fc' : '#94a3b8',
                  fontWeight: isActive ? 600 : 500,
                  fontSize: '0.86rem',
                  cursor: 'pointer',
                  transition: 'all 0.2s'
                }}
              >
                <Icon size={16} />
                <span>{tab.label}</span>
                {tab.badge !== undefined && tab.badge > 0 && (
                  <span style={{
                    background: isActive ? 'rgba(99, 102, 241, 0.25)' : 'rgba(255, 255, 255, 0.08)',
                    color: isActive ? '#818cf8' : '#94a3b8',
                    padding: '2px 8px',
                    borderRadius: '12px',
                    fontSize: '0.72rem',
                    fontWeight: 600
                  }}>
                    {tab.badge}
                  </span>
                )}
              </button>
            );
          })}
        </div>

        {/* Global Notifications */}
        {statusMsg && (
          <div style={{
            background: 'rgba(16, 185, 129, 0.15)',
            border: '1px solid rgba(16, 185, 129, 0.3)',
            borderRadius: '10px',
            padding: '12px 16px',
            color: '#34d399',
            fontSize: '0.86rem',
            marginBottom: '20px',
            display: 'flex',
            alignItems: 'center',
            gap: '10px'
          }}>
            <CheckCircle2 size={18} />
            <span>{statusMsg}</span>
          </div>
        )}

        {errorMsg && (
          <div style={{
            background: 'rgba(239, 68, 68, 0.15)',
            border: '1px solid rgba(239, 68, 68, 0.3)',
            borderRadius: '10px',
            padding: '12px 16px',
            color: '#f87171',
            fontSize: '0.86rem',
            marginBottom: '20px',
            display: 'flex',
            alignItems: 'center',
            gap: '10px'
          }}>
            <AlertCircle size={18} />
            <span>{errorMsg}</span>
          </div>
        )}

        {/* TAB 1: MY REQUESTS */}
        {activeTab === 'requests' && (
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '18px' }}>
              <h3 style={{ fontSize: '1.1rem', fontWeight: 600, color: '#f8fafc', margin: 0 }}>
                Active Project Directives
              </h3>
              <button
                onClick={() => setActiveTab('new-request')}
                className="btn btn-primary"
                style={{ padding: '8px 16px', fontSize: '0.82rem' }}
              >
                + New Request
              </button>
            </div>

            {intakes.length === 0 ? (
              <div style={{
                background: 'rgba(15, 23, 42, 0.6)',
                border: '1px dashed rgba(255, 255, 255, 0.1)',
                borderRadius: '14px',
                padding: '48px 24px',
                textAlign: 'center'
              }}>
                <FolderKanban size={40} color="#64748b" style={{ margin: '0 auto 12px' }} />
                <h4 style={{ color: '#cbd5e1', fontSize: '1rem', marginBottom: '6px' }}>No Active Project Requests</h4>
                <p style={{ color: '#64748b', fontSize: '0.84rem', maxWidth: '420px', margin: '0 auto 20px' }}>
                  Submit your raw software requirements, AI bot needs, or workflows. Our autonomous multi-agent pipeline will formulate an MVP scope, commercial quotation, and legal SOW.
                </p>
                <button
                  onClick={() => setActiveTab('new-request')}
                  className="btn btn-primary"
                  style={{ padding: '10px 20px', fontSize: '0.86rem' }}
                >
                  Create First Request
                </button>
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
                {intakes.map((it) => (
                  <div key={it.id} style={{
                    background: 'rgba(15, 23, 42, 0.8)',
                    border: '1px solid rgba(255, 255, 255, 0.08)',
                    borderRadius: '14px',
                    padding: '20px',
                    transition: 'all 0.2s'
                  }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '10px' }}>
                      <div>
                        <span style={{ fontSize: '0.74rem', color: '#64748b', fontFamily: 'monospace' }}>#{it.id.slice(0, 8)}</span>
                        <h4 style={{ fontSize: '0.96rem', fontWeight: 600, color: '#f1f5f9', margin: '4px 0 0' }}>
                          {it.requirement.length > 80 ? it.requirement.slice(0, 80) + '...' : it.requirement}
                        </h4>
                      </div>
                      <span className={`status-badge status-${it.status.toLowerCase()}`} style={{ fontSize: '0.74rem' }}>
                        {it.status}
                      </span>
                    </div>

                    <p style={{ fontSize: '0.82rem', color: '#94a3b8', lineHeight: '1.5', margin: '0 0 14px' }}>
                      {it.requirement}
                    </p>

                    <div style={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: '16px',
                      fontSize: '0.76rem',
                      color: '#64748b',
                      borderTop: '1px solid rgba(255, 255, 255, 0.05)',
                      paddingTop: '12px'
                    }}>
                      <span style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                        <Clock size={12} /> Target Timeline: {it.timeline_weeks} Weeks
                      </span>
                      <span>•</span>
                      <span>Created: {new Date(it.created_at).toLocaleDateString()}</span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* TAB 2: NEW REQUEST FORM */}
        {activeTab === 'new-request' && (
          <div style={{
            background: 'rgba(15, 23, 42, 0.8)',
            border: '1px solid rgba(255, 255, 255, 0.1)',
            borderRadius: '16px',
            padding: '28px'
          }}>
            <h3 style={{ fontSize: '1.1rem', fontWeight: 600, color: '#f8fafc', marginBottom: '8px' }}>
              Submit Project Requirement
            </h3>
            <p style={{ fontSize: '0.82rem', color: '#94a3b8', marginBottom: '24px' }}>
              Your verified account details are automatically attached to this request.
            </p>

            <form onSubmit={handleSubmitIntake} style={{ display: 'flex', flexDirection: 'column', gap: '18px' }}>
              {/* Readonly Account Details */}
              <div style={{
                display: 'grid',
                gridTemplateColumns: '1fr 1fr',
                gap: '14px',
                background: 'rgba(0, 0, 0, 0.3)',
                padding: '14px 16px',
                borderRadius: '10px'
              }}>
                <div>
                  <span style={{ fontSize: '0.72rem', color: '#64748b', display: 'block', textTransform: 'uppercase' }}>Verified Email</span>
                  <strong style={{ fontSize: '0.86rem', color: '#a5b4fc' }}>{profile?.email || 'N/A'}</strong>
                </div>
                <div>
                  <span style={{ fontSize: '0.72rem', color: '#64748b', display: 'block', textTransform: 'uppercase' }}>Organization Domain</span>
                  <strong style={{ fontSize: '0.86rem', color: '#34d399' }}>{profile?.email_domain || 'N/A'}</strong>
                </div>
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.8rem', color: '#cbd5e1', marginBottom: '6px' }}>
                  Project Directive / Scope Requirements *
                </label>
                <textarea
                  required
                  rows={5}
                  placeholder="Describe what you want built (e.g. AI Customer Support bot connecting WhatsApp to Notion inventory, automated invoice drafting, etc.)..."
                  value={requirement}
                  onChange={(e) => setRequirement(e.target.value)}
                  style={{
                    width: '100%',
                    padding: '12px',
                    background: 'rgba(0, 0, 0, 0.3)',
                    border: '1px solid rgba(255, 255, 255, 0.12)',
                    borderRadius: '8px',
                    color: '#f8fafc',
                    fontSize: '0.86rem',
                    lineHeight: '1.4',
                    outline: 'none'
                  }}
                />
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
                <div>
                  <label style={{ display: 'block', fontSize: '0.8rem', color: '#cbd5e1', marginBottom: '6px' }}>
                    Desired Delivery Timeline (Weeks)
                  </label>
                  <input
                    type="number"
                    min={1}
                    max={52}
                    value={timelineWeeks}
                    onChange={(e) => setTimelineWeeks(e.target.value)}
                    style={{
                      width: '100%',
                      padding: '10px 12px',
                      background: 'rgba(0, 0, 0, 0.3)',
                      border: '1px solid rgba(255, 255, 255, 0.12)',
                      borderRadius: '8px',
                      color: '#f8fafc',
                      fontSize: '0.86rem'
                    }}
                  />
                </div>

                <div>
                  <label style={{ display: 'block', fontSize: '0.8rem', color: '#cbd5e1', marginBottom: '6px' }}>
                    Indicative Budget (Optional, INR)
                  </label>
                  <input
                    type="number"
                    placeholder="e.g. 150000"
                    value={budgetIndicative}
                    onChange={(e) => setBudgetIndicative(e.target.value)}
                    style={{
                      width: '100%',
                      padding: '10px 12px',
                      background: 'rgba(0, 0, 0, 0.3)',
                      border: '1px solid rgba(255, 255, 255, 0.12)',
                      borderRadius: '8px',
                      color: '#f8fafc',
                      fontSize: '0.86rem'
                    }}
                  />
                </div>
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.8rem', color: '#cbd5e1', marginBottom: '6px' }}>
                  Additional Notes or Tech Preferences
                </label>
                <input
                  type="text"
                  placeholder="e.g. Prefer FastAPI, PostgreSQL, Meta Cloud API"
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  style={{
                    width: '100%',
                    padding: '10px 12px',
                    background: 'rgba(0, 0, 0, 0.3)',
                    border: '1px solid rgba(255, 255, 255, 0.12)',
                    borderRadius: '8px',
                    color: '#f8fafc',
                    fontSize: '0.86rem'
                  }}
                />
              </div>

              <button
                type="submit"
                disabled={loading}
                className="btn btn-primary"
                style={{
                  padding: '12px 24px',
                  fontSize: '0.9rem',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  gap: '8px',
                  marginTop: '8px'
                }}
              >
                <span>{loading ? 'Submitting...' : 'Submit Directive to Operations Team'}</span>
                <Send size={16} />
              </button>
            </form>
          </div>
        )}

        {/* TAB 3: PROPOSALS */}
        {activeTab === 'proposals' && (
          <div>
            <h3 style={{ fontSize: '1.1rem', fontWeight: 600, color: '#f8fafc', marginBottom: '16px' }}>
              Released Client Proposals & Statements of Work
            </h3>
            {proposals.length === 0 ? (
              <div style={{
                background: 'rgba(15, 23, 42, 0.6)',
                border: '1px dashed rgba(255, 255, 255, 0.1)',
                borderRadius: '14px',
                padding: '48px 24px',
                textAlign: 'center'
              }}>
                <FileText size={40} color="#64748b" style={{ margin: '0 auto 12px' }} />
                <h4 style={{ color: '#cbd5e1', fontSize: '1rem', marginBottom: '6px' }}>No Released Proposals Yet</h4>
                <p style={{ color: '#64748b', fontSize: '0.84rem' }}>
                  Once our Operations team approves your project scope, the formal Proposal, Commercial Quotation, and Statement of Work will appear here for review.
                </p>
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
                {proposals.map((prop, idx) => (
                  <div key={idx} style={{
                    background: 'rgba(15, 23, 42, 0.85)',
                    border: '1px solid rgba(56, 189, 248, 0.28)',
                    borderRadius: '14px',
                    padding: '22px'
                  }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '8px', marginBottom: '10px' }}>
                      <h4 style={{ fontSize: '1.05rem', color: '#f8fafc', margin: 0 }}>{prop.project_name}</h4>
                      <span className="type-pill proposal">{prop.status || 'APPROVED PROPOSAL'}</span>
                    </div>
                    {prop.executive_vision && (
                      <p style={{ fontSize: '0.84rem', color: '#cbd5e1', margin: '0 0 12px', lineHeight: '1.5' }}>
                        {prop.executive_vision}
                      </p>
                    )}
                    <div style={{ display: 'flex', gap: '16px', flexWrap: 'wrap', fontSize: '0.8rem', color: '#94a3b8', marginBottom: '14px' }}>
                      <span>Timeline: <strong style={{ color: '#e2e8f0' }}>{prop.timeline_weeks} Weeks</strong></span>
                      <span>Total Quote (18% GST): <strong style={{ color: '#34d399' }}>{prop.currency || 'INR'} {Number(prop.grand_total || 0).toLocaleString('en-IN')}</strong></span>
                      <span>SOW: <strong style={{ color: '#7dd3fc' }}>{prop.sow_number}</strong></span>
                      {prop.sample_records_count > 0 && (
                        <span>Sample Data: <strong style={{ color: '#34d399' }}>{prop.sample_records_count} Records Included</strong></span>
                      )}
                    </div>
                    <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', alignItems: 'center' }}>
                      {['pdf', 'docx', 'xlsx', 'ods', 'png'].map((fmt) => (
                        <button
                          key={fmt}
                          type="button"
                          onClick={() => handlePortalExport(prop.ticket_id, fmt)}
                          style={{
                            background: 'rgba(14, 165, 233, 0.14)',
                            border: '1px solid rgba(56, 189, 248, 0.35)',
                            color: '#38bdf8',
                            borderRadius: '7px',
                            padding: '6px 12px',
                            fontSize: '0.76rem',
                            fontWeight: 700,
                            cursor: 'pointer',
                            textTransform: 'uppercase'
                          }}
                        >
                          Download {fmt === 'png' ? 'Snapshot PNG' : fmt}
                        </button>
                      ))}
                      <button
                        type="button"
                        onClick={() => handlePortalPrototype(prop.ticket_id)}
                        style={{
                          background: 'rgba(99, 102, 241, 0.2)',
                          border: '1px solid rgba(99, 102, 241, 0.45)',
                          color: '#a5b4fc',
                          borderRadius: '7px',
                          padding: '6px 12px',
                          fontSize: '0.76rem',
                          fontWeight: 700,
                          cursor: 'pointer'
                        }}
                      >
                        Launch Interactive Prototype
                      </button>
                      {prop.status !== 'CONVERTED_TO_PROJECT' && (
                        <button
                          type="button"
                          onClick={() => handleAcceptProposal(prop.ticket_id)}
                          style={{
                            background: 'linear-gradient(135deg, #10b981, #059669)',
                            border: 'none',
                            color: '#ffffff',
                            borderRadius: '7px',
                            padding: '7px 14px',
                            fontSize: '0.78rem',
                            fontWeight: 700,
                            cursor: 'pointer',
                            marginLeft: 'auto'
                          }}
                        >
                          ✓ Agree to Build &amp; Kickoff
                        </button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* TAB 4: PROFILE */}
        {activeTab === 'profile' && (
          <div style={{
            background: 'rgba(15, 23, 42, 0.8)',
            border: '1px solid rgba(255, 255, 255, 0.1)',
            borderRadius: '16px',
            padding: '28px',
            maxWidth: '600px'
          }}>
            <h3 style={{ fontSize: '1.1rem', fontWeight: 600, color: '#f8fafc', marginBottom: '18px' }}>
              Verified Profile Information
            </h3>
            <form onSubmit={handleUpdateProfile} style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
              <div>
                <label style={{ display: 'block', fontSize: '0.76rem', color: '#94a3b8', marginBottom: '4px' }}>
                  Official Email (Locked)
                </label>
                <input
                  type="email"
                  disabled
                  value={profile?.email || ''}
                  style={{
                    width: '100%',
                    padding: '10px 12px',
                    background: 'rgba(0, 0, 0, 0.5)',
                    border: '1px solid rgba(255, 255, 255, 0.05)',
                    borderRadius: '8px',
                    color: '#64748b'
                  }}
                />
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.76rem', color: '#94a3b8', marginBottom: '4px' }}>
                  Full Name
                </label>
                <input
                  type="text"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  style={{
                    width: '100%',
                    padding: '10px 12px',
                    background: 'rgba(0, 0, 0, 0.3)',
                    border: '1px solid rgba(255, 255, 255, 0.12)',
                    borderRadius: '8px',
                    color: '#f8fafc'
                  }}
                />
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.76rem', color: '#94a3b8', marginBottom: '4px' }}>
                  Phone Number
                </label>
                <input
                  type="tel"
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  style={{
                    width: '100%',
                    padding: '10px 12px',
                    background: 'rgba(0, 0, 0, 0.3)',
                    border: '1px solid rgba(255, 255, 255, 0.12)',
                    borderRadius: '8px',
                    color: '#f8fafc'
                  }}
                />
              </div>

              <button type="submit" disabled={loading} className="btn btn-primary" style={{ padding: '10px' }}>
                {loading ? 'Saving...' : 'Save Profile Changes'}
              </button>
            </form>
          </div>
        )}
      </div>
    </div>
  );
}

