import React, { useState, useEffect } from 'react';
import { Mail, FileText, Table, CheckCircle, AlertCircle, RefreshCw, ExternalLink, Copy, Check, Send, ShieldCheck, Zap } from 'lucide-react';

export default function ConnectorsAdminView({ apiBase, authToken }) {
  const [googleStatus, setGoogleStatus] = useState(null);
  const [loading, setLoading] = useState(true);
  const [syncingGmail, setSyncingGmail] = useState(false);
  const [syncingSheet, setSyncingSheet] = useState(false);
  const [submittingTestForm, setSubmittingTestForm] = useState(false);
  const [sheetId, setSheetId] = useState('');
  const [msg, setMsg] = useState(null);
  const [copiedWebhook, setCopiedWebhook] = useState(false);
  const [copiedScript, setCopiedScript] = useState(false);

  const webhookUrl = `${window.location.origin.replace(':3000', ':8000')}/api/v1/webhooks/form`;

  const appsScriptCode = `// Google Apps Script for Google Forms / Google Sheets
// Open Google Form -> Script editor -> Paste this function:
function onFormSubmit(e) {
  var itemResponses = e.response.getItemResponses();
  var payload = {
    email: e.response.getRespondentEmail() || (itemResponses[1] ? itemResponses[1].getResponse() : "client@example.com"),
    name: itemResponses[0] ? itemResponses[0].getResponse() : "Valued Client",
    company: itemResponses[2] ? itemResponses[2].getResponse() : "Client Organization",
    requirement: itemResponses[3] ? itemResponses[3].getResponse() : "Inbound Requirement",
    timeline_weeks: 4,
    budget_indicative: 250000
  };

  var options = {
    method: "post",
    contentType: "application/json",
    payload: JSON.stringify(payload),
    muteHttpExceptions: true
  };

  UrlFetchApp.fetch("${webhookUrl}", options);
}`;

  const fetchStatus = async () => {
    try {
      setLoading(true);
      const res = await fetch(`${apiBase}/api/v1/connectors/google/status`, {
        headers: { 'Authorization': `Bearer ${authToken}` }
      });
      if (res.ok) {
        const data = await res.json();
        setGoogleStatus(data);
      }
    } catch (err) {
      console.error("Failed to fetch Google connector status:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchStatus();
  }, [authToken]);

  const handleConnectGoogle = async () => {
    try {
      const res = await fetch(`${apiBase}/api/v1/connectors/google/auth-url`, {
        headers: { 'Authorization': `Bearer ${authToken}` }
      });
      if (res.ok) {
        const data = await res.json();
        if (data.auth_url) {
          window.open(data.auth_url, '_blank', 'width=600,height=700');
          setMsg({ type: 'info', text: 'Opened Google authorization in a new window. Complete sign-in and click "Refresh Status".' });
        }
      } else {
        const err = await res.json();
        setMsg({ type: 'error', text: err.detail || 'Failed to start Google OAuth.' });
      }
    } catch (e) {
      setMsg({ type: 'error', text: e.message });
    }
  };

  const handleSyncGmail = async () => {
    setSyncingGmail(true);
    setMsg(null);
    try {
      const res = await fetch(`${apiBase}/api/v1/connectors/google/sync-gmail`, {
        method: 'POST',
        headers: { 'Authorization': `Bearer ${authToken}` }
      });
      const data = await res.json();
      if (res.ok) {
        setMsg({
          type: 'success',
          text: `Gmail Sync Complete! ${data.processed_count || 0} unread emails ingested into Multi-Agent Pipeline.`
        });
      } else {
        setMsg({ type: 'error', text: data.detail || 'Gmail sync failed.' });
      }
    } catch (e) {
      setMsg({ type: 'error', text: e.message });
    } finally {
      setSyncingGmail(false);
    }
  };

  const handleSyncSheet = async () => {
    if (!sheetId.trim()) {
      setMsg({ type: 'error', text: 'Please enter a Google Spreadsheet ID.' });
      return;
    }
    setSyncingSheet(true);
    setMsg(null);
    try {
      const res = await fetch(`${apiBase}/api/v1/connectors/google/sync-sheets`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${authToken}`
        },
        body: JSON.stringify({ spreadsheet_id: sheetId.trim() })
      });
      const data = await res.json();
      if (res.ok) {
        setMsg({
          type: 'success',
          text: `Sheet Sync Complete! ${data.processed_count || 0} rows ingested into Multi-Agent Pipeline.`
        });
      } else {
        setMsg({ type: 'error', text: data.detail || 'Sheet sync failed.' });
      }
    } catch (e) {
      setMsg({ type: 'error', text: e.message });
    } finally {
      setSyncingSheet(false);
    }
  };

  const handleTestFormSubmission = async () => {
    setSubmittingTestForm(true);
    setMsg(null);
    try {
      const res = await fetch(`${apiBase}/api/v1/webhooks/form`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: "Rajesh Kulkarni",
          email: "rajesh@techmatrix.in",
          company: "TechMatrix Systems",
          requirement: "Need a multi-agent inventory & billing intelligence dashboard integrating with Tally and WhatsApp. Budget 3.5 Lakhs, delivery 3 weeks.",
          timeline_weeks: 3,
          budget_indicative: 350000.0
        })
      });
      const data = await res.json();
      if (res.ok) {
        setMsg({
          type: 'success',
          text: `Test Form Ingested! Agents triggered task ${data.task_id.slice(0, 8)}. Check Approvals tab!`
        });
      } else {
        setMsg({ type: 'error', text: data.detail || 'Test form submission failed.' });
      }
    } catch (e) {
      setMsg({ type: 'error', text: e.message });
    } finally {
      setSubmittingTestForm(false);
    }
  };

  const copyToClipboard = (text, setCopied) => {
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <h2 style={{ fontSize: '1.4rem', fontWeight: 600, color: '#f8fafc', margin: 0 }}>
            Inbound Connectors: Gmail, Google Forms & Google Sheets
          </h2>
          <p style={{ color: '#94a3b8', fontSize: '0.88rem', margin: '4px 0 0' }}>
            Automatically ingest inquiries from emails and forms, and dispatch the full 6-agent operating fleet.
          </p>
        </div>
        <button
          onClick={fetchStatus}
          style={{
            background: 'rgba(255,255,255,0.05)',
            border: '1px solid rgba(255,255,255,0.1)',
            color: '#cbd5e1',
            padding: '8px 14px',
            borderRadius: '8px',
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
            fontSize: '0.85rem'
          }}
        >
          <RefreshCw size={14} className={loading ? 'spin' : ''} /> Refresh Status
        </button>
      </div>

      {msg && (
        <div style={{
          padding: '12px 16px',
          borderRadius: '8px',
          background: msg.type === 'error' ? 'rgba(239, 68, 68, 0.15)' : 'rgba(16, 185, 129, 0.15)',
          border: `1px solid ${msg.type === 'error' ? '#ef4444' : '#10b981'}`,
          color: msg.type === 'error' ? '#fca5a5' : '#6ee7b7',
          fontSize: '0.88rem',
          display: 'flex',
          alignItems: 'center',
          gap: '8px'
        }}>
          {msg.type === 'error' ? <AlertCircle size={16} /> : <CheckCircle size={16} />}
          <span>{msg.text}</span>
        </div>
      )}

      {/* Grid of Connectors */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(360px, 1fr))', gap: '20px' }}>
        
        {/* CARD 1: Google Account & Gmail */}
        <div className="glass-panel" style={{ padding: '20px', borderRadius: '12px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '14px' }}>
            <div style={{ background: 'rgba(99, 102, 241, 0.15)', padding: '10px', borderRadius: '10px' }}>
              <Mail size={22} color="#818cf8" />
            </div>
            <div>
              <h3 style={{ margin: 0, fontSize: '1.05rem', color: '#f8fafc' }}>Gmail & Google Workspace</h3>
              <span style={{ fontSize: '0.78rem', color: '#94a3b8' }}>Live Inbox Ingestion & Proposal Delivery</span>
            </div>
          </div>

          <div style={{ background: 'rgba(0,0,0,0.2)', padding: '12px', borderRadius: '8px', marginBottom: '16px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '6px', fontSize: '0.85rem' }}>
              <span style={{ color: '#94a3b8' }}>Client Secret Config:</span>
              <span style={{ color: googleStatus?.has_credentials_file ? '#10b981' : '#f59e0b', fontWeight: 600 }}>
                {googleStatus?.has_credentials_file ? '✓ Detected' : 'Missing'}
              </span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '6px', fontSize: '0.85rem' }}>
              <span style={{ color: '#94a3b8' }}>OAuth Authorization:</span>
              <span style={{ color: googleStatus?.connected ? '#10b981' : '#f59e0b', fontWeight: 600 }}>
                {googleStatus?.connected ? '✓ Connected' : 'Authorization Needed'}
              </span>
            </div>
            {googleStatus?.account_email && (
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.85rem' }}>
                <span style={{ color: '#94a3b8' }}>Connected Account:</span>
                <span style={{ color: '#38bdf8', fontWeight: 600 }}>{googleStatus.account_email}</span>
              </div>
            )}
          </div>

          <div style={{ display: 'flex', gap: '10px', flexWrap: 'wrap' }}>
            <button
              onClick={handleConnectGoogle}
              style={{
                flex: 1,
                background: 'linear-gradient(135deg, #4f46e5, #6366f1)',
                color: '#fff',
                border: 'none',
                padding: '9px 14px',
                borderRadius: '8px',
                fontWeight: 600,
                fontSize: '0.85rem',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                gap: '6px'
              }}
            >
              <ExternalLink size={14} /> {googleStatus?.connected ? 'Reconnect Account' : 'Authorize Google'}
            </button>
            <button
              onClick={handleSyncGmail}
              disabled={syncingGmail}
              style={{
                flex: 1,
                background: 'rgba(255,255,255,0.06)',
                border: '1px solid rgba(255,255,255,0.12)',
                color: '#e2e8f0',
                padding: '9px 14px',
                borderRadius: '8px',
                fontWeight: 600,
                fontSize: '0.85rem',
                cursor: syncingGmail ? 'not-allowed' : 'pointer',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                gap: '6px'
              }}
            >
              <RefreshCw size={14} className={syncingGmail ? 'spin' : ''} />
              {syncingGmail ? 'Checking...' : 'Sync Gmail Now'}
            </button>
          </div>
        </div>

        {/* CARD 2: Google Forms Real-Time Webhook */}
        <div className="glass-panel" style={{ padding: '20px', borderRadius: '12px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '14px' }}>
            <div style={{ background: 'rgba(16, 185, 129, 0.15)', padding: '10px', borderRadius: '10px' }}>
              <FileText size={22} color="#10b981" />
            </div>
            <div>
              <h3 style={{ margin: 0, fontSize: '1.05rem', color: '#f8fafc' }}>Google Forms Real-Time Trigger</h3>
              <span style={{ fontSize: '0.78rem', color: '#94a3b8' }}>Zero-Latency Intake Formulation</span>
            </div>
          </div>

          <div style={{ marginBottom: '12px' }}>
            <label style={{ fontSize: '0.8rem', color: '#94a3b8', display: 'block', marginBottom: '4px' }}>
              Webhook Endpoint URL:
            </label>
            <div style={{
              display: 'flex',
              alignItems: 'center',
              background: 'rgba(0,0,0,0.3)',
              border: '1px solid rgba(255,255,255,0.1)',
              borderRadius: '6px',
              padding: '6px 10px'
            }}>
              <input
                type="text"
                readOnly
                value={webhookUrl}
                style={{
                  background: 'transparent',
                  border: 'none',
                  color: '#38bdf8',
                  fontSize: '0.82rem',
                  width: '100%',
                  outline: 'none',
                  fontFamily: 'monospace'
                }}
              />
              <button
                onClick={() => copyToClipboard(webhookUrl, setCopiedWebhook)}
                style={{ background: 'transparent', border: 'none', color: '#94a3b8', cursor: 'pointer' }}
                title="Copy Webhook URL"
              >
                {copiedWebhook ? <Check size={14} color="#10b981" /> : <Copy size={14} />}
              </button>
            </div>
          </div>

          <div style={{ display: 'flex', gap: '10px', marginTop: '16px' }}>
            <button
              onClick={handleTestFormSubmission}
              disabled={submittingTestForm}
              style={{
                flex: 1,
                background: 'rgba(16, 185, 129, 0.15)',
                border: '1px solid #10b981',
                color: '#6ee7b7',
                padding: '9px 14px',
                borderRadius: '8px',
                fontWeight: 600,
                fontSize: '0.85rem',
                cursor: submittingTestForm ? 'not-allowed' : 'pointer',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                gap: '6px'
              }}
            >
              <Zap size={14} className={submittingTestForm ? 'spin' : ''} />
              {submittingTestForm ? 'Agents Running...' : 'Test Form Ingestion'}
            </button>
            <button
              onClick={() => copyToClipboard(appsScriptCode, setCopiedScript)}
              style={{
                background: 'rgba(255,255,255,0.06)',
                border: '1px solid rgba(255,255,255,0.12)',
                color: '#e2e8f0',
                padding: '9px 14px',
                borderRadius: '8px',
                fontWeight: 500,
                fontSize: '0.85rem',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '6px'
              }}
            >
              {copiedScript ? <Check size={14} color="#10b981" /> : <Copy size={14} />}
              {copiedScript ? 'Script Copied!' : 'Copy Apps Script'}
            </button>
          </div>
        </div>

        {/* CARD 3: Google Sheets Poller */}
        <div className="glass-panel" style={{ padding: '20px', borderRadius: '12px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '14px' }}>
            <div style={{ background: 'rgba(245, 158, 11, 0.15)', padding: '10px', borderRadius: '10px' }}>
              <Table size={22} color="#f59e0b" />
            </div>
            <div>
              <h3 style={{ margin: 0, fontSize: '1.05rem', color: '#f8fafc' }}>Google Sheets Batch Ingestion</h3>
              <span style={{ fontSize: '0.78rem', color: '#94a3b8' }}>Ingest Rows from Linked Response Sheet</span>
            </div>
          </div>

          <div style={{ marginBottom: '12px' }}>
            <label style={{ fontSize: '0.8rem', color: '#94a3b8', display: 'block', marginBottom: '4px' }}>
              Google Spreadsheet ID:
            </label>
            <input
              type="text"
              placeholder="e.g. 1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgvE2upms"
              value={sheetId}
              onChange={(e) => setSheetId(e.target.value)}
              style={{
                background: 'rgba(0,0,0,0.3)',
                border: '1px solid rgba(255,255,255,0.1)',
                borderRadius: '6px',
                padding: '8px 10px',
                color: '#f8fafc',
                fontSize: '0.82rem',
                width: '100%',
                outline: 'none',
                fontFamily: 'monospace'
              }}
            />
          </div>

          <button
            onClick={handleSyncSheet}
            disabled={syncingSheet}
            style={{
              width: '100%',
              marginTop: '8px',
              background: 'rgba(245, 158, 11, 0.15)',
              border: '1px solid #f59e0b',
              color: '#fcd34d',
              padding: '9px 14px',
              borderRadius: '8px',
              fontWeight: 600,
              fontSize: '0.85rem',
              cursor: syncingSheet ? 'not-allowed' : 'pointer',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              gap: '6px'
            }}
          >
            <RefreshCw size={14} className={syncingSheet ? 'spin' : ''} />
            {syncingSheet ? 'Syncing Sheet...' : 'Sync Sheet Rows'}
          </button>
        </div>

      </div>

      {/* Guide & Architecture Section */}
      <div className="glass-panel" style={{ padding: '20px', borderRadius: '12px' }}>
        <h4 style={{ margin: '0 0 10px', color: '#f8fafc', display: 'flex', alignItems: 'center', gap: '8px' }}>
          <ShieldCheck size={18} color="#10b981" />
          How the Inbound Autonomous Operating Pipeline Works
        </h4>
        <div style={{ color: '#94a3b8', fontSize: '0.86rem', lineHeight: 1.6 }}>
          <ol style={{ paddingLeft: '20px', margin: 0 }}>
            <li><strong>Inbound Detection:</strong> A client submits your Google Form or sends an email to your connected Gmail address.</li>
            <li><strong>Anti-Injection & Identity Match:</strong> The system sanitizes malicious prompts and cross-references the sender email with your verified customer accounts.</li>
            <li><strong>Full 6-Agent Execution:</strong> <code>AI_CEO</code> coordinates <code>CommsAgent</code> (MVP scope), <code>FinanceAgent</code> (₹ Quote + 18% GST), <code>ComplianceAgent</code> (SOW clauses), <code>HRAgent</code> (engineer staffing), and <code>AnalyticsAgent</code> (profit margin).</li>
            <li><strong>Human-in-the-Loop Sign-off:</strong> The complete proposal package is staged in your <strong>Approvals</strong> tab. Once you click <em>Approve</em>, the official proposal and quotation email is delivered back to the client via Gmail API!</li>
          </ol>
        </div>
      </div>
    </div>
  );
}

