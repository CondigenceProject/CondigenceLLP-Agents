import React, { useState, useEffect } from 'react';
import {
  LayoutDashboard,
  CheckCircle2,
  AlertCircle,
  Clock,
  Send,
  FileText,
  DollarSign,
  Mail,
  ShieldCheck,
  FolderKanban,
  Users,
  BarChart3,
  RefreshCw,
  Eye,
  Check,
  X,
  Sparkles,
  ArrowRight,
  Database,
  Cpu,
  Layers,
  History,
  ChevronRight,
  ChevronDown,
  ChevronUp,
  Code2,
  Copy,
  ExternalLink,
  Scale,
  Briefcase,
  TrendingUp,
  UserCheck,
  LogOut,
  Zap
} from 'lucide-react';
import AuthView from './components/AuthView';
import CustomerPortal from './components/CustomerPortal';
import UsersAdminView from './components/UsersAdminView';
import ConnectorsAdminView from './components/ConnectorsAdminView';
import LandingPage from './components/LandingPage';

const QUICK_DIRECTIVES = [
  { label: '🚀 Client MVP & Quotation', prompt: 'Client: Nexus Retail (contact: rishav.condigence@gmail.com). Raw requirement: Hume ek AI WhatsApp customer support bot chahiye hamare e-commerce store ke liye, jo order tracking bata sake, Notion inventory se connect ho, aur agar customer gussa ho toh human team ko notify kare. Timeline urgent hai around 3 weeks.' },
  { label: '💰 Invoice & Email', prompt: 'Draft monthly client invoice for Acme Global Corp for ₹50,000 and prepare notification email' },
  { label: '🛡️ Form 11 Compliance', prompt: 'Check MCA statutory compliance deadline for Form 11 Annual Return and prepare sign-off dossier' },
  { label: '👥 August Payroll', prompt: 'Calculate August payroll disbursement and prepare HR approval request' },
  { label: '📊 Q3 P&L Report', prompt: 'Generate Q3 P&L report, margin breakdown, and cash flow health analysis' },
  { label: '📁 Sync Notion Board', prompt: 'Sync Notion project board, detect blocked milestones and report sprint progress' }
];

const FLEET_AGENTS = [
  {
    id: 'AI_CEO',
    name: 'AI CEO',
    role: 'Strategic Orchestrator',
    tag: 'STRATEGIC_PLANNING',
    color: '#818cf8',
    gradient: 'linear-gradient(135deg, #6366f1, #4338ca)',
    icon: Sparkles,
    tools: ['Executive Router', 'Goal Decomposition', 'HITL Guardrails'],
    description: 'Parses executive directives, extracts client entities, and schedules ProjectAgent first for MVP formulation.'
  },
  {
    id: 'ProjectAgent',
    name: 'Project Agent',
    role: '#2 Core MVP Architect',
    tag: 'ARCHITECT_MVP_BLUEPRINT',
    color: '#38bdf8',
    gradient: 'linear-gradient(135deg, #0284c7, #0369a1)',
    icon: FolderKanban,
    tools: ['User Journey Mapper', 'Architecture Blueprint', 'P0/P1 Boundary', 'Notion WBS'],
    description: 'Most crucial agent after AI CEO: designs the interactive MVP blueprint, user journeys, architecture & 3-milestone sprints.'
  },
  {
    id: 'CommsAgent',
    name: 'Comms Agent',
    role: 'Product & Outreach',
    tag: 'FORMULATE_MVP_PROPOSAL',
    color: '#c084fc',
    gradient: 'linear-gradient(135deg, #8b5cf6, #7c3aed)',
    icon: Mail,
    tools: ['Proposal Packager', 'Gmail API', 'Meta WhatsApp Cloud', 'Notion Sync'],
    description: 'Synthesizes client requirements into structured P0 deliverables and drafts executive client outreach emails.'
  },
  {
    id: 'FinanceAgent',
    name: 'Finance Agent',
    role: 'Commercial Rates',
    tag: 'GENERATE_MARKET_QUOTATION',
    color: '#34d399',
    gradient: 'linear-gradient(135deg, #10b981, #059669)',
    icon: DollarSign,
    tools: ['Rate Card Engine', '18% GST Engine', 'Milestone Scheduler', 'Zoho Books'],
    description: 'Calculates developer hourly rates, 10% contingency buffer, cloud infra allowance, and 40/40/20 milestone billing.'
  },
  {
    id: 'ComplianceAgent',
    name: 'Compliance Agent',
    role: 'Legal SOW & IP',
    tag: 'GENERATE_PROJECT_SOW',
    color: '#22d3ee',
    gradient: 'linear-gradient(135deg, #06b6d4, #0891b2)',
    icon: Scale,
    tools: ['SOW Generator', 'IP Rights Guard', 'NDA Registry', 'MCA/ROC Monitor'],
    description: 'Drafts legally binding Statements of Work (SOW), IP ownership transfer terms, 3-year mutual NDAs, and DPDP Act compliance.'
  },
  {
    id: 'HRAgent',
    name: 'HR Agent',
    role: 'Developer Staffing',
    tag: 'ALLOCATE_PROJECT_RESOURCES',
    color: '#f472b6',
    gradient: 'linear-gradient(135deg, #ec4899, #db2777)',
    icon: Users,
    tools: ['Talent Roster', 'Capacity Allocator', 'TDS Calculator', 'Leave Tracker'],
    description: 'Assigns engineering team members (AI Architect, Fullstack, UI/UX, DevOps) and verifies sprint capacity readiness.'
  },
  {
    id: 'AnalyticsAgent',
    name: 'Analytics Agent',
    role: 'Profitability Margin',
    tag: 'EVALUATE_PROJECT_MARGINS',
    color: '#fbbf24',
    gradient: 'linear-gradient(135deg, #f59e0b, #d97706)',
    icon: TrendingUp,
    tools: ['Unit Economics', 'Breakeven Engine', 'Gross Margin Model', 'P&L Analytics'],
    description: 'Computes direct delivery wage costs, breakeven milestones, and confirms 55%+ gross margins for commercial viability.'
  }
];

const API_BASE = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '');

export default function App() {
  const [currentUser, setCurrentUser] = useState(() => {
    try {
      const saved = localStorage.getItem('condigence_user');
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });
  const [authToken, setAuthToken] = useState(() => localStorage.getItem('condigence_token') || '');
  const [refreshToken, setRefreshToken] = useState(() => localStorage.getItem('condigence_refresh_token') || '');

  const handleLoginSuccess = (user, token, refToken = '') => {
    setCurrentUser(user);
    setAuthToken(token);
    if (refToken) setRefreshToken(refToken);
    localStorage.setItem('condigence_user', JSON.stringify(user));
    localStorage.setItem('condigence_token', token);
    if (refToken) localStorage.setItem('condigence_refresh_token', refToken);
  };

  const tryRefreshToken = async () => {
    const curRefToken = refreshToken || localStorage.getItem('condigence_refresh_token');
    if (!curRefToken) return null;
    try {
      const res = await fetch(`${API_BASE}/api/v1/auth/refresh`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ refresh_token: curRefToken })
      });
      if (res.ok) {
        const data = await res.json();
        setAuthToken(data.access_token);
        localStorage.setItem('condigence_token', data.access_token);
        if (data.refresh_token) {
          setRefreshToken(data.refresh_token);
          localStorage.setItem('condigence_refresh_token', data.refresh_token);
        }
        return data.access_token;
      }
    } catch (e) {
      console.error('Failed to auto-refresh session:', e);
    }
    return null;
  };

  const handleLogout = async () => {
    try {
      await fetch(`${API_BASE}/api/v1/auth/logout`, {
        method: 'POST',
        headers: authToken ? { 'Authorization': `Bearer ${authToken}` } : {},
        body: JSON.stringify({ refresh_token: refreshToken })
      });
    } catch (e) {}
    setCurrentUser(null);
    setAuthToken('');
    setRefreshToken('');
    localStorage.removeItem('condigence_user');
    localStorage.removeItem('condigence_token');
    localStorage.removeItem('condigence_refresh_token');
  };

  const [activeTab, setActiveTab] = useState('overview');
  const [health, setHealth] = useState(null);
  const [serverOnline, setServerOnline] = useState(true);
  const [approvals, setApprovals] = useState([]);
  const [auditLogs, setAuditLogs] = useState([]);
  const [tasksHistory, setTasksHistory] = useState([]);
  const [selectedTask, setSelectedTask] = useState(null);
  const [actionMsg, setActionMsg] = useState('');
  const [errorMsg, setErrorMsg] = useState('');

  // Command Center Goal execution state
  const [goalInput, setGoalInput] = useState('');
  const [runningTask, setRunningTask] = useState(null);
  const [taskInProgress, setTaskInProgress] = useState(false);
  const [simulatedExecutionStep, setSimulatedExecutionStep] = useState(0);

  // HITL Approval editing state
  const [editingTicketId, setEditingTicketId] = useState(null);
  const [editedPayloadText, setEditedPayloadText] = useState('');
  const [approvalFilter, setApprovalFilter] = useState('ALL');

  // Audit Deliverable Inspection state
  const [selectedAuditLog, setSelectedAuditLog] = useState(null);
  const [expandedAuditIdx, setExpandedAuditIdx] = useState(null);
  const [copiedNotification, setCopiedNotification] = useState(false);
  const [selectedFleetAgent, setSelectedFleetAgent] = useState(null);
  const [domainReports, setDomainReports] = useState({});
  const [systemAlerts, setSystemAlerts] = useState([]);
  const [selectedDomainAgent, setSelectedDomainAgent] = useState(null);
  const [showShowcase, setShowShowcase] = useState(() => !localStorage.getItem('condigence_token'));

  // Kinetic Simulation Loop during task execution
  useEffect(() => {
    let interval = null;
    if (taskInProgress) {
      setSimulatedExecutionStep(0);
      interval = setInterval(() => {
        setSimulatedExecutionStep((prev) => (prev + 1) % FLEET_AGENTS.length);
      }, 2500);
    } else {
      setSimulatedExecutionStep(0);
    }
    return () => {
      if (interval) clearInterval(interval);
    };
  }, [taskInProgress]);

  // Fetch initial data
  const fetchData = async () => {
    try {
      const authHeader = authToken ? { 'Authorization': `Bearer ${authToken}` } : {};

      // 1. Health
      const hRes = await fetch(`${API_BASE}/health`);
      if (hRes.ok) {
        setHealth(await hRes.json());
        setServerOnline(true);
      } else {
        setServerOnline(false);
      }

      if (!authToken || currentUser?.role === 'CUSTOMER') return;

      // 2. Approvals
      const appRes = await fetch(`${API_BASE}/api/v1/approvals`, { headers: authHeader });
      if (appRes.ok) setApprovals(await appRes.json());

      // 3. Audit Logs
      const aRes = await fetch(`${API_BASE}/api/v1/audit/logs?limit=40`, { headers: authHeader });
      if (aRes.ok) setAuditLogs(await aRes.json());

      // 4. Task History
      const tRes = await fetch(`${API_BASE}/api/v1/agents/tasks`, { headers: authHeader });
      if (tRes.ok) {
        const tasks = await tRes.json();
        setTasksHistory(tasks);
      }

      // 5. Agent Domain Reports
      const dRes = await fetch(`${API_BASE}/api/v1/agents/domain-reports`, { headers: authHeader });
      if (dRes.ok) {
        const dData = await dRes.json();
        setDomainReports(dData.reports || {});
      }

      // 6. 24/7 Watchdog Alerts
      const alRes = await fetch(`${API_BASE}/api/v1/agents/alerts`, { headers: authHeader });
      if (alRes.ok) {
        const alData = await alRes.json();
        setSystemAlerts(alData.alerts || []);
      }
    } catch (e) {
      console.error('Error fetching dashboard data:', e);
      setServerOnline(false);
    }
  };

  useEffect(() => {
    if (currentUser?.role === 'CUSTOMER') return;
    fetchData();
    const interval = setInterval(fetchData, 4000);
    return () => clearInterval(interval);
  }, [authToken, currentUser?.role]);

  // Handle Goal Launch
  const handleLaunchGoal = async (e, customPrompt = null) => {
    if (e && e.preventDefault) e.preventDefault();
    const targetGoal = (customPrompt !== null ? customPrompt : goalInput).trim();
    if (!targetGoal) return;

    setTaskInProgress(true);
    setRunningTask(null);
    setActionMsg('');
    setErrorMsg('');

    try {
      const res = await fetch(`${API_BASE}/api/v1/agents/run`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${authToken}`
        },
        body: JSON.stringify({
          goal: targetGoal,
          requester_role: currentUser?.role || 'OWNER',
          context: {}
        })
      });

      if (res.ok) {
        const data = await res.json();
        setRunningTask(data);
        setSelectedTask(data);
        if (!customPrompt) setGoalInput('');
        setActionMsg(`✅ Strategic Directive successfully executed across ${data.steps?.length || 0} agents!`);
        fetchData();
        setTimeout(() => setActionMsg(''), 5000);
      } else {
        const errJson = await res.json().catch(() => ({ detail: res.statusText }));
        setErrorMsg(`Execution Failed (${res.status}): ${errJson.detail || 'Server could not complete multi-agent workflow.'}`);
      }
    } catch (err) {
      console.error('Task launch failed:', err);
      setErrorMsg(`Connection Error: Cannot communicate with the FastAPI backend at ${API_BASE || 'http://127.0.0.1:8000'}.`);
      setServerOnline(false);
    } finally {
      setTaskInProgress(false);
    }
  };

  // Handle Approval Action
  const handleApprovalAction = async (ticketId, action, modifiedPayload = null) => {
    setErrorMsg('');
    try {
      const bodyPayload = {
        action: action,
        notes: `Actioned via Owner Portal by ${currentUser?.full_name || 'Admin'}`
      };
      if (modifiedPayload) {
        bodyPayload.modified_payload = modifiedPayload;
      }

      let activeToken = authToken;
      let res = await fetch(`${API_BASE}/api/v1/approvals/${ticketId}/action`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${activeToken}`
        },
        body: JSON.stringify(bodyPayload)
      });

      // If token expired, try silent auto-refresh once
      if (res.status === 401) {
        const refreshedToken = await tryRefreshToken();
        if (refreshedToken) {
          activeToken = refreshedToken;
          res = await fetch(`${API_BASE}/api/v1/approvals/${ticketId}/action`, {
            method: 'POST',
            headers: {
              'Content-Type': 'application/json',
              'Authorization': `Bearer ${activeToken}`
            },
            body: JSON.stringify(bodyPayload)
          });
        }
      }

      if (res.ok) {
        setActionMsg(`Ticket ${ticketId} was successfully ${action.toLowerCase()}d.`);
        fetchData();
        setTimeout(() => setActionMsg(''), 4000);
      } else {
        const errJson = await res.json().catch(() => ({ detail: res.statusText }));
        if (res.status === 401) {
          setErrorMsg('Session expired. Please click Log Out at bottom-left and log back in to approve.');
        } else {
          setErrorMsg(`Approval Action Failed (${res.status}): ${errJson.detail || 'Could not update ticket status.'}`);
        }
      }
    } catch (err) {
      console.error('Approval action error:', err);
      setErrorMsg(`Failed to connect to approval service: ${err.message}`);
    }
  };

  const handleExportTicket = async (ticketId, fmt = 'pdf') => {
    setErrorMsg('');
    try {
      let activeToken = authToken;
      let res = await fetch(`${API_BASE}/api/v1/approvals/${ticketId}/export?fmt=${fmt}`, {
        headers: { 'Authorization': `Bearer ${activeToken}` }
      });
      if (res.status === 401) {
        const refreshed = await tryRefreshToken();
        if (refreshed) {
          activeToken = refreshed;
          res = await fetch(`${API_BASE}/api/v1/approvals/${ticketId}/export?fmt=${fmt}`, {
            headers: { 'Authorization': `Bearer ${activeToken}` }
          });
        }
      }
      if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: res.statusText }));
        setErrorMsg(`Export Failed (${res.status}): ${err.detail || 'Could not generate file.'}`);
        return;
      }
      const extMap = { pdf: 'pdf', docx: 'docx', xlsx: 'xlsx', ods: 'ods', odt: 'odt', csv: 'csv', png: 'png' };
      const ext = extMap[fmt] || fmt;
      const blob = await res.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `Condigence_${ticketId}.${ext}`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
      setActionMsg(`Exported ${fmt.toUpperCase()} deliverable for Ticket #${ticketId}.`);
      setTimeout(() => setActionMsg(''), 4000);
    } catch (err) {
      setErrorMsg(`Failed to export ${fmt.toUpperCase()}: ${err.message}`);
    }
  };

  const handleOpenPrototype = async (ticketId) => {
    setErrorMsg('');
    try {
      const res = await fetch(`${API_BASE}/api/v1/approvals/${ticketId}/prototype`, {
        headers: { 'Authorization': `Bearer ${authToken}` }
      });
      if (!res.ok) {
        setErrorMsg(`Could not load prototype preview (${res.status}).`);
        return;
      }
      const htmlText = await res.text();
      const blob = new Blob([htmlText], { type: 'text/html' });
      const url = window.URL.createObjectURL(blob);
      window.open(url, '_blank', 'noopener,noreferrer');
    } catch (err) {
      setErrorMsg(`Prototype preview error: ${err.message}`);
    }
  };

  const copyToClipboard = (text) => {
    navigator.clipboard.writeText(typeof text === 'string' ? text : JSON.stringify(text, null, 2));
    setCopiedNotification(true);
    setTimeout(() => setCopiedNotification(false), 2000);
  };

  const pendingCount = approvals.filter(a => a.status === 'PENDING').length;

  // Helper to render Deliverables for an Audit Log or Task Artifact
  const renderDeliverableCard = (logOrArtifacts) => {
    const data = logOrArtifacts?.details?.output || logOrArtifacts?.details?.input || logOrArtifacts?.artifacts || logOrArtifacts || {};
    
    const mvp = data.mvp_proposal || data.mvp || (data.p0_features ? data : null);
    const quotation = data.quotation || (data.line_items ? data : null);
    const sow = data.sow || data.project_sow || (data.ip_assignment ? data : null);
    const staffing = data.staffing || data.resource_allocation || (data.staffing_roster ? data : null);
    const analytics = data.project_analytics || (data.gross_margin_percentage ? data : null);
    const invoice = data.invoice || data.invoice_draft || (data.invoice_number ? data : null);
    const comms = data.draft_email || data.comms_draft || (data.body && data.subject ? data : null);
    const payroll = data.payroll || data.payroll_draft || (data.net_payable ? data : null);
    const compliance = data.filing_checklist || data.compliance_filing;
    const strategicPlan = data.strategic_plan || (data.identified_agents ? data : null);
    const projectPlan = data.project_delivery_plan || data.project_status || (data.user_journeys ? data : null);

    return (
      <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
        {/* 1. STRATEGIC PLAN (AI CEO) */}
        {strategicPlan && (
          <div style={{
            background: 'rgba(30, 41, 59, 0.75)',
            border: '1px solid rgba(99, 102, 241, 0.4)',
            borderRadius: '12px',
            padding: '16px'
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
              <span style={{ fontWeight: 600, color: '#a5b4fc', fontSize: '0.88rem', display: 'flex', alignItems: 'center', gap: '6px' }}>
                <Sparkles size={16} /> Strategic Directive & Agent Chain
              </span>
              <span className="type-pill" style={{ background: 'rgba(99, 102, 241, 0.2)', color: '#818cf8' }}>AI_CEO</span>
            </div>
            <div style={{ fontSize: '0.82rem', color: '#cbd5e1', marginBottom: '8px' }}>
              <strong>Directive: </strong>{strategicPlan.directive}
            </div>
            {strategicPlan.identified_agents && (
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap', fontSize: '0.78rem' }}>
                <span style={{ color: '#64748b' }}>Scheduled Agents:</span>
                {strategicPlan.identified_agents.map((ag, i) => (
                  <span key={i} className="agent-tag" style={{ fontSize: '0.74rem' }}>{ag}</span>
                ))}
              </div>
            )}
            {strategicPlan.reasoning && (
              <p style={{ fontSize: '0.78rem', color: '#94a3b8', margin: '6px 0 0', fontStyle: 'italic' }}>
                Strategy: {strategicPlan.reasoning}
              </p>
            )}
          </div>
        )}

        {/* 1B. HERO PROJECT AGENT MVP BLUEPRINT & ARCHITECTURE */}
        {projectPlan && (
          <div style={{
            background: 'rgba(15, 23, 42, 0.9)',
            border: '1px solid rgba(56, 189, 248, 0.45)',
            borderRadius: '12px',
            padding: '18px'
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
              <span style={{ fontWeight: 700, color: '#38bdf8', fontSize: '0.94rem', display: 'flex', alignItems: 'center', gap: '8px' }}>
                <FolderKanban size={17} /> Hero ProjectAgent: MVP Solution Blueprint &amp; Architecture
              </span>
              <span className="type-pill" style={{ background: 'rgba(56, 189, 248, 0.2)', color: '#7dd3fc' }}>
                {projectPlan.total_sprint_weeks || 3} Weeks Roadmap
              </span>
            </div>

            {projectPlan.executive_vision && (
              <p style={{ fontSize: '0.82rem', color: '#e2e8f0', lineHeight: '1.5', margin: '0 0 12px', background: 'rgba(56, 189, 248, 0.06)', padding: '10px 12px', borderRadius: '8px', borderLeft: '3px solid #38bdf8' }}>
                <strong style={{ color: '#7dd3fc' }}>Executive Vision: </strong>{projectPlan.executive_vision}
              </p>
            )}

            {projectPlan.user_journeys && projectPlan.user_journeys.length > 0 && (
              <div style={{ marginBottom: '12px' }}>
                <div style={{ fontSize: '0.76rem', fontWeight: 600, color: '#38bdf8', textTransform: 'uppercase', marginBottom: '6px' }}>
                  User Journeys ({projectPlan.user_journeys.length} Core Flows):
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(210px, 1fr))', gap: '8px' }}>
                  {projectPlan.user_journeys.map((uj, i) => (
                    <div key={i} style={{ background: 'rgba(0, 0, 0, 0.35)', padding: '10px', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.06)', fontSize: '0.78rem' }}>
                      <div style={{ fontWeight: 600, color: '#f8fafc', marginBottom: '4px' }}>{uj.scenario}</div>
                      <div style={{ color: '#94a3b8', fontSize: '0.74rem', marginBottom: '4px' }}><i>Trigger: {uj.trigger}</i></div>
                      <div style={{ color: '#34d399', fontSize: '0.74rem' }}>Outcome: {uj.outcome}</div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {projectPlan.system_architecture && (
              <div style={{ marginBottom: '10px', background: 'rgba(0, 0, 0, 0.3)', padding: '10px 12px', borderRadius: '8px', fontSize: '0.78rem' }}>
                <div style={{ fontWeight: 600, color: '#7dd3fc', marginBottom: '4px', textTransform: 'uppercase', fontSize: '0.74rem' }}>
                  Target System Architecture:
                </div>
                <div style={{ color: '#cbd5e1', display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6px' }}>
                  <div><strong>Frontend:</strong> {projectPlan.system_architecture.frontend}</div>
                  <div><strong>Backend:</strong> {projectPlan.system_architecture.backend}</div>
                  <div><strong>Database:</strong> {projectPlan.system_architecture.database}</div>
                  <div><strong>AI Engine:</strong> {projectPlan.system_architecture.ai_engine}</div>
                </div>
              </div>
            )}

            {projectPlan.milestones && (
              <div style={{ fontSize: '0.78rem', color: '#cbd5e1' }}>
                <div style={{ fontWeight: 600, color: '#7dd3fc', marginBottom: '4px', textTransform: 'uppercase', fontSize: '0.74rem' }}>
                  3-Milestone Agile Sprint Plan:
                </div>
                {projectPlan.milestones.map((ms, i) => (
                  <div key={i} style={{ display: 'flex', justifyContent: 'space-between', padding: '4px 0', borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
                    <span><strong>{ms.milestone}</strong> ({ms.duration_days}d)</span>
                    <span style={{ color: '#34d399', fontWeight: 600 }}>{ms.payment_percentage}</span>
                  </div>
                ))}
              </div>
            )}

            {projectPlan.live_data_sample?.sample_records?.length > 0 && (
              <div style={{ marginTop: '12px', background: 'rgba(16, 185, 129, 0.08)', border: '1px solid rgba(16, 185, 129, 0.3)', borderRadius: '8px', padding: '10px 12px', fontSize: '0.76rem' }}>
                <div style={{ fontWeight: 700, color: '#34d399', marginBottom: '6px' }}>
                  Live Sample Data Collected ({projectPlan.live_data_sample.total_returned} records via {projectPlan.live_data_sample.source_api}):
                </div>
                {projectPlan.live_data_sample.sample_records.slice(0, 4).map((rec, i) => (
                  <div key={i} style={{ color: '#e2e8f0', padding: '3px 0', borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
                    <strong>{rec.name}</strong> — {rec.address} ({rec.phone})
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* 2. MVP PROPOSAL (CommsAgent) */}
        {mvp && (
          <div style={{
            background: 'rgba(15, 23, 42, 0.85)',
            border: '1px solid rgba(139, 92, 246, 0.4)',
            borderRadius: '12px',
            padding: '18px'
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
              <span style={{ fontWeight: 600, color: '#c4b5fd', fontSize: '0.92rem', display: 'flex', alignItems: 'center', gap: '6px' }}>
                <Briefcase size={16} /> Phase 1 MVP Scope & Feature Matrix
              </span>
              <span className="type-pill mvp">⚡ {mvp.timeline_weeks || 3} Weeks Delivery</span>
            </div>
            <div style={{ fontSize: '0.84rem', color: '#e2e8f0', marginBottom: '8px' }}>
              <strong>Project: </strong> {mvp.project_name} | <strong>Client: </strong> {mvp.client_name} ({mvp.contact_email})
            </div>
            <p style={{ fontSize: '0.8rem', color: '#94a3b8', marginBottom: '10px', lineHeight: '1.4' }}>
              {mvp.summary}
            </p>

            {mvp.p0_features && (
              <div style={{ marginBottom: '10px' }}>
                <div style={{ fontSize: '0.76rem', fontWeight: 600, color: '#a78bfa', textTransform: 'uppercase', marginBottom: '6px' }}>
                  Must-Have MVP Modules (P0):
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                  {mvp.p0_features.map((feat, idx) => (
                    <div key={idx} style={{
                      background: 'rgba(0, 0, 0, 0.3)',
                      borderRadius: '6px',
                      padding: '8px 10px',
                      display: 'flex',
                      justifyContent: 'space-between',
                      fontSize: '0.8rem'
                    }}>
                      <div>
                        <strong style={{ color: '#f1f5f9' }}>{feat.feature}: </strong>
                        <span style={{ color: '#94a3b8' }}>{feat.description}</span>
                      </div>
                      <span style={{ color: '#818cf8', fontWeight: 600, marginLeft: '8px', whiteSpace: 'nowrap' }}>
                        {feat.effort_days}d
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {mvp.tech_stack && (
              <div style={{ display: 'flex', gap: '4px', flexWrap: 'wrap', alignItems: 'center', marginTop: '8px' }}>
                <span style={{ fontSize: '0.76rem', color: '#64748b', marginRight: '4px' }}>Tech Stack:</span>
                {mvp.tech_stack.map((t, idx) => (
                  <span key={idx} className="tool-tag" style={{ fontSize: '0.72rem' }}>{t}</span>
                ))}
              </div>
            )}

            {mvp.draft_email && (
              <div style={{ marginTop: '10px', background: 'rgba(0,0,0,0.3)', padding: '10px', borderRadius: '6px' }}>
                <div style={{ color: '#6ee7b7', fontSize: '0.78rem', fontWeight: 600, marginBottom: '4px' }}>
                  Drafted Proposal Email ({mvp.draft_email.recipient}):
                </div>
                <pre style={{ margin: 0, fontSize: '0.76rem', color: '#cbd5e1', whiteSpace: 'pre-wrap', maxHeight: '100px', overflowY: 'auto' }}>
                  {mvp.draft_email.body}
                </pre>
              </div>
            )}
          </div>
        )}

        {/* 3. COMMERCIAL QUOTATION (FinanceAgent) */}
        {quotation && (
          <div style={{
            background: 'rgba(15, 23, 42, 0.85)',
            border: '1px solid rgba(16, 185, 129, 0.4)',
            borderRadius: '12px',
            padding: '18px'
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
              <span style={{ fontWeight: 600, color: '#6ee7b7', fontSize: '0.92rem', display: 'flex', alignItems: 'center', gap: '6px' }}>
                <DollarSign size={16} /> Commercial Quotation & Rates
              </span>
              <span className="type-pill quotation">{quotation.quotation_number || 'QUO-2026'}</span>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(120px, 1fr))', gap: '8px', fontSize: '0.8rem', marginBottom: '12px' }}>
              <div>
                <span style={{ color: '#64748b', display: 'block' }}>Dev Subtotal</span>
                <span>₹{Number(quotation.dev_subtotal || 0).toLocaleString('en-IN')}</span>
              </div>
              <div>
                <span style={{ color: '#64748b', display: 'block' }}>Contingency (10%)</span>
                <span>₹{Number(quotation.contingency_amount || 0).toLocaleString('en-IN')}</span>
              </div>
              <div>
                <span style={{ color: '#64748b', display: 'block' }}>Cloud Infra Buffer</span>
                <span>₹{Number(quotation.cloud_infra_allowance || 0).toLocaleString('en-IN')}</span>
              </div>
              <div>
                <span style={{ color: '#64748b', display: 'block' }}>GST (18%)</span>
                <span>₹{Number(quotation.gst_amount || 0).toLocaleString('en-IN')}</span>
              </div>
              <div>
                <span style={{ color: '#64748b', display: 'block' }}>Grand Total (INR)</span>
                <strong style={{ color: '#34d399', fontSize: '1rem' }}>
                  ₹{Number(quotation.grand_total || 0).toLocaleString('en-IN')}
                </strong>
              </div>
            </div>

            {/* Line items */}
            {quotation.line_items && (
              <div style={{ background: 'rgba(0,0,0,0.3)', borderRadius: '6px', padding: '8px 10px', fontSize: '0.78rem', marginBottom: '8px' }}>
                <div style={{ color: '#94a3b8', fontWeight: 600, marginBottom: '4px' }}>Engineering Role Rates:</div>
                {quotation.line_items.map((it, idx) => (
                  <div key={idx} style={{ display: 'flex', justifyContent: 'space-between', color: '#cbd5e1', padding: '2px 0' }}>
                    <span>{it.role} ({it.hours} hrs @ ₹{it.hourly_rate}/hr)</span>
                    <strong style={{ color: '#f1f5f9' }}>₹{Number(it.amount).toLocaleString('en-IN')}</strong>
                  </div>
                ))}
              </div>
            )}

            {/* Milestones */}
            {quotation.milestones && (
              <div style={{ background: 'rgba(0,0,0,0.25)', borderRadius: '6px', padding: '8px 10px', fontSize: '0.76rem' }}>
                <div style={{ color: '#94a3b8', fontWeight: 600, marginBottom: '4px' }}>Payment Terms:</div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '3px' }}>
                  {quotation.milestones.map((m, idx) => (
                    <div key={idx} style={{ display: 'flex', justifyContent: 'space-between' }}>
                      <span style={{ color: '#cbd5e1' }}>{m.phase} ({m.percentage}%)</span>
                      <strong style={{ color: '#6ee7b7' }}>₹{Number(m.amount).toLocaleString('en-IN')}</strong>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* 4. STATEMENT OF WORK / LEGAL TERMS (ComplianceAgent) */}
        {sow && (
          <div style={{
            background: 'rgba(15, 23, 42, 0.85)',
            border: '1px solid rgba(6, 182, 212, 0.4)',
            borderRadius: '12px',
            padding: '18px'
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
              <span style={{ fontWeight: 600, color: '#67e8f9', fontSize: '0.92rem', display: 'flex', alignItems: 'center', gap: '6px' }}>
                <Scale size={16} /> Statement of Work (SOW) & Legal Terms
              </span>
              <span className="type-pill compliance">{sow.sow_number || 'SOW-2026'}</span>
            </div>
            <div style={{ fontSize: '0.8rem', color: '#e2e8f0', marginBottom: '8px' }}>
              <strong>Governing Law: </strong> {sow.governing_law || 'Laws of India'} | <strong>Warranty: </strong> {sow.warranty_period_days || 30} Days
            </div>
            
            <div style={{ background: 'rgba(0, 0, 0, 0.3)', padding: '10px', borderRadius: '6px', fontSize: '0.78rem', marginBottom: '8px' }}>
              <div style={{ color: '#67e8f9', fontWeight: 600, marginBottom: '3px' }}>IP Ownership Assignment Clause:</div>
              <p style={{ margin: 0, color: '#cbd5e1', lineHeight: '1.4' }}>{sow.ip_assignment}</p>
            </div>

            <div style={{ background: 'rgba(0, 0, 0, 0.3)', padding: '10px', borderRadius: '6px', fontSize: '0.78rem', marginBottom: '8px' }}>
              <div style={{ color: '#a5b4fc', fontWeight: 600, marginBottom: '3px' }}>Confidentiality & NDA:</div>
              <p style={{ margin: 0, color: '#cbd5e1', lineHeight: '1.4' }}>{sow.confidentiality}</p>
            </div>

            {sow.domain_compliance && (
              <div style={{ fontSize: '0.76rem', color: '#94a3b8' }}>
                <strong>Domain Regulatory Checks: </strong>
                {Array.isArray(sow.domain_compliance) ? sow.domain_compliance.join(', ') : sow.domain_compliance}
              </div>
            )}
          </div>
        )}

        {/* 5. TEAM RESOURCE ALLOCATION (HRAgent) */}
        {staffing && (
          <div style={{
            background: 'rgba(15, 23, 42, 0.85)',
            border: '1px solid rgba(236, 72, 153, 0.4)',
            borderRadius: '12px',
            padding: '18px'
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
              <span style={{ fontWeight: 600, color: '#f472b6', fontSize: '0.92rem', display: 'flex', alignItems: 'center', gap: '6px' }}>
                <UserCheck size={16} /> Engineering Staffing & Capacity Roster
              </span>
              <span className="type-pill payroll">{staffing.resource_readiness || 'TEAM_LOCKED'}</span>
            </div>

            <div style={{ fontSize: '0.8rem', color: '#cbd5e1', marginBottom: '8px' }}>
              Total Sprint Hours: <strong style={{ color: '#f472b6' }}>{staffing.total_allocated_hours} hrs</strong> | Capacity Risk: <strong style={{ color: '#34d399' }}>{staffing.capacity_risk || 'LOW'}</strong>
            </div>

            {staffing.staffing_roster && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '4px', background: 'rgba(0,0,0,0.3)', padding: '8px 10px', borderRadius: '6px' }}>
                {staffing.staffing_roster.map((r, idx) => (
                  <div key={idx} style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.78rem', color: '#cbd5e1' }}>
                    <span><strong>{r.role}: </strong>{r.engineer_name || 'Assigned Specialist'}</span>
                    <span style={{ color: '#a5b4fc', fontWeight: 600 }}>{r.assigned_hours}h ({r.availability || 'CONFIRMED'})</span>
                  </div>
                ))}
              </div>
            )}
            {staffing.summary && (
              <p style={{ fontSize: '0.76rem', color: '#94a3b8', margin: '6px 0 0' }}>{staffing.summary}</p>
            )}
          </div>
        )}

        {/* 6. PROJECT MARGIN & UNIT ECONOMICS (AnalyticsAgent) */}
        {analytics && (
          <div style={{
            background: 'rgba(15, 23, 42, 0.85)',
            border: '1px solid rgba(234, 179, 8, 0.4)',
            borderRadius: '12px',
            padding: '18px'
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
              <span style={{ fontWeight: 600, color: '#fde047', fontSize: '0.92rem', display: 'flex', alignItems: 'center', gap: '6px' }}>
                <TrendingUp size={16} /> Project Profitability & Unit Economics
              </span>
              <span className="type-pill" style={{ background: 'rgba(234, 179, 8, 0.2)', color: '#fde047' }}>
                {analytics.commercial_health || 'HEALTHY'}
              </span>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(130px, 1fr))', gap: '8px', fontSize: '0.8rem', marginBottom: '10px' }}>
              <div>
                <span style={{ color: '#64748b', display: 'block' }}>Contract Value</span>
                <strong>₹{Number(analytics.contract_value || 0).toLocaleString('en-IN')}</strong>
              </div>
              <div>
                <span style={{ color: '#64748b', display: 'block' }}>Net Revenue (ex. GST)</span>
                <span>₹{Number(analytics.net_revenue || 0).toLocaleString('en-IN')}</span>
              </div>
              <div>
                <span style={{ color: '#64748b', display: 'block' }}>Delivery Wage Cost</span>
                <span>₹{Number(analytics.internal_delivery_cost || 0).toLocaleString('en-IN')}</span>
              </div>
              <div>
                <span style={{ color: '#64748b', display: 'block' }}>Gross Profit Margin</span>
                <strong style={{ color: '#34d399', fontSize: '1rem' }}>{analytics.gross_margin_percentage}</strong>
              </div>
            </div>

            <div style={{ background: 'rgba(0,0,0,0.3)', padding: '8px 10px', borderRadius: '6px', fontSize: '0.78rem', color: '#cbd5e1' }}>
              <div><strong>Breakeven: </strong>{analytics.breakeven_milestone}</div>
              <p style={{ margin: '4px 0 0', color: '#94a3b8' }}>{analytics.strategic_recommendations}</p>
            </div>
          </div>
        )}

        {/* 7. INVOICE DRAFT */}
        {invoice && !quotation && (
          <div style={{
            background: 'rgba(15, 23, 42, 0.7)',
            border: '1px solid rgba(99, 102, 241, 0.3)',
            borderRadius: '10px',
            padding: '14px',
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
              <span style={{ fontWeight: 600, color: '#a5b4fc', fontSize: '0.86rem' }}>💵 Invoice Draft: {invoice.invoice_number}</span>
              <span className="type-pill invoice">{invoice.status || 'DRAFT'}</span>
            </div>
            <div style={{ fontSize: '0.82rem', color: '#cbd5e1' }}>
              Client: <strong>{invoice.client_name}</strong> | Total: <strong style={{ color: '#34d399' }}>₹{Number(invoice.total_amount).toLocaleString('en-IN')}</strong> (incl. 18% GST)
            </div>
          </div>
        )}

        {/* 8. GENERAL EMAIL DRAFT */}
        {comms && !mvp && (
          <div style={{
            background: 'rgba(15, 23, 42, 0.7)',
            border: '1px solid rgba(16, 185, 129, 0.3)',
            borderRadius: '10px',
            padding: '14px',
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '6px' }}>
              <span style={{ fontWeight: 600, color: '#6ee7b7', fontSize: '0.86rem' }}>✉️ Client Email Draft</span>
              <span className="type-pill email">{comms.channel || 'EMAIL'}</span>
            </div>
            <div style={{ fontSize: '0.8rem', color: '#cbd5e1', marginBottom: '4px' }}>
              <strong>To: </strong>{comms.recipient} | <strong>Subject: </strong>{comms.subject}
            </div>
            <pre style={{ background: 'rgba(0, 0, 0, 0.3)', padding: '8px', borderRadius: '6px', fontSize: '0.78rem', color: '#94a3b8', whiteSpace: 'pre-wrap', margin: 0 }}>
              {comms.body}
            </pre>
          </div>
        )}

        {/* 9. PAYROLL DRAFT */}
        {payroll && (
          <div style={{
            background: 'rgba(15, 23, 42, 0.7)',
            border: '1px solid rgba(236, 72, 153, 0.3)',
            borderRadius: '10px',
            padding: '14px',
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '6px' }}>
              <span style={{ fontWeight: 600, color: '#f472b6', fontSize: '0.86rem' }}>📋 Monthly Payroll Draft ({payroll.month})</span>
              <span className="type-pill payroll">{payroll.status || 'DRAFT'}</span>
            </div>
            <div style={{ fontSize: '0.8rem', color: '#cbd5e1' }}>
              Headcount: <strong>{payroll.employee_count} Employees</strong> | Net Payable: <strong style={{ color: '#f472b6' }}>₹{Number(payroll.net_payable).toLocaleString('en-IN')}</strong>
            </div>
          </div>
        )}

        {/* 10. STATUTORY COMPLIANCE */}
        {compliance && !sow && (
          <div style={{
            background: 'rgba(15, 23, 42, 0.7)',
            border: '1px solid rgba(6, 182, 212, 0.3)',
            borderRadius: '10px',
            padding: '14px',
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '6px' }}>
              <span style={{ fontWeight: 600, color: '#67e8f9', fontSize: '0.86rem' }}>🛡️ Statutory Filing ({compliance.form})</span>
              <span className="type-pill compliance">{compliance.status || 'PREPARED'}</span>
            </div>
            <div style={{ fontSize: '0.8rem', color: '#cbd5e1' }}>
              Authority: <strong>{compliance.statutory_body}</strong> | Deadline: <strong>{compliance.upcoming_deadline}</strong>
            </div>
          </div>
        )}
      </div>
    );
  };

  // 0. Product Showcase Homepage (Public Landing or Client Demo Mode)
  if (showShowcase) {
    return (
      <LandingPage
        isAuthenticated={Boolean(currentUser)}
        onLaunchPortal={() => setShowShowcase(false)}
      />
    );
  }

  // 1. Unauthenticated Gate
  if (!currentUser) {
    return (
      <AuthView
        apiBase={API_BASE}
        onLoginSuccess={handleLoginSuccess}
        onBackToHome={() => setShowShowcase(true)}
      />
    );
  }

  // 2. Customer Portal Gate
  if (currentUser.role === 'CUSTOMER') {
    return (
      <CustomerPortal
        apiBase={API_BASE}
        currentUser={currentUser}
        authToken={authToken}
        onLogout={handleLogout}
      />
    );
  }

  return (
    <div className="app-container">
      {/* Sidebar */}
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">
            <Layers size={22} />
          </div>
          <div className="brand-text">
            <h1 className="shimmer-text">Condigence</h1>
            <span>AI Operations</span>
          </div>
        </div>

        <nav className="nav-menu">
          <button
            className="nav-item"
            onClick={() => setShowShowcase(true)}
            style={{ borderColor: 'rgba(56, 189, 248, 0.25)', background: 'rgba(56, 189, 248, 0.06)', color: '#7dd3fc' }}
          >
            <div className="nav-item-content">
              <ExternalLink size={17} />
              <span>Showcase Homepage</span>
            </div>
          </button>

          <button
            className={`nav-item ${activeTab === 'overview' ? 'active' : ''}`}
            onClick={() => setActiveTab('overview')}
          >
            <div className="nav-item-content">
              <LayoutDashboard size={18} />
              <span>Overview</span>
            </div>
          </button>

          <button
            className={`nav-item ${activeTab === 'approvals' ? 'active' : ''}`}
            onClick={() => setActiveTab('approvals')}
          >
            <div className="nav-item-content">
              <ShieldCheck size={18} />
              <span>HITL Approvals</span>
            </div>
            {pendingCount > 0 && <span className="nav-badge">{pendingCount}</span>}
          </button>

          <button
            className={`nav-item ${activeTab === 'command' ? 'active' : ''}`}
            onClick={() => setActiveTab('command')}
          >
            <div className="nav-item-content">
              <Sparkles size={18} />
              <span>AI Command</span>
            </div>
          </button>

          <button
            className={`nav-item ${activeTab === 'history' ? 'active' : ''}`}
            onClick={() => setActiveTab('history')}
          >
            <div className="nav-item-content">
              <History size={18} />
              <span>Task History</span>
            </div>
            {tasksHistory.length > 0 && <span className="nav-badge" style={{ background: 'rgba(99, 102, 241, 0.2)', color: '#818cf8' }}>{tasksHistory.length}</span>}
          </button>

          <button
            className={`nav-item ${activeTab === 'fleet' ? 'active' : ''}`}
            onClick={() => setActiveTab('fleet')}
          >
            <div className="nav-item-content">
              <Cpu size={18} />
              <span>Agent Fleet</span>
            </div>
          </button>

          <button
            className={`nav-item ${activeTab === 'audit' ? 'active' : ''}`}
            onClick={() => setActiveTab('audit')}
          >
            <div className="nav-item-content">
              <FileText size={18} />
              <span>Audit Trail</span>
            </div>
          </button>

          {(currentUser?.role === 'OWNER' || currentUser?.role === 'ADMIN') && (
            <button
              className={`nav-item ${activeTab === 'connectors' ? 'active' : ''}`}
              onClick={() => setActiveTab('connectors')}
            >
              <div className="nav-item-content">
                <Zap size={18} />
                <span>Inbound Connectors</span>
              </div>
            </button>
          )}

          {currentUser?.role === 'OWNER' && (
            <button
              className={`nav-item ${activeTab === 'users' ? 'active' : ''}`}
              onClick={() => setActiveTab('users')}
            >
              <div className="nav-item-content">
                <Users size={18} />
                <span>Team & Staff</span>
              </div>
            </button>
          )}
        </nav>

        <div className="user-profile" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '12px 14px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <div className="user-avatar" style={{ background: 'linear-gradient(135deg, #6366f1, #3b82f6)' }}>
              {currentUser?.full_name ? currentUser.full_name.slice(0, 2).toUpperCase() : 'OW'}
            </div>
            <div className="user-info">
              <div className="name" style={{ fontSize: '0.84rem' }}>{currentUser?.full_name || currentUser?.email}</div>
              <div className="role" style={{ fontSize: '0.72rem', color: '#a5b4fc' }}>{currentUser?.role} • Strategic Access</div>
            </div>
          </div>
          <button
            onClick={handleLogout}
            title="Sign Out"
            style={{
              background: 'rgba(239, 68, 68, 0.1)',
              border: '1px solid rgba(239, 68, 68, 0.25)',
              color: '#f87171',
              cursor: 'pointer',
              padding: '6px',
              borderRadius: '6px',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center'
            }}
          >
            <LogOut size={15} />
          </button>
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="main-content">
        {/* Header */}
        <header className="header">
          <div>
            <h2>
              {activeTab === 'overview' && 'Executive Virtual Operations'}
              {activeTab === 'approvals' && 'Human-in-the-Loop Approval Queue'}
              {activeTab === 'command' && 'AI CEO Directive Center'}
              {activeTab === 'history' && 'Agent Execution & Directive History'}
              {activeTab === 'fleet' && 'Specialized Agent Fleet'}
              {activeTab === 'audit' && 'Immutable Audit Logs & Deliverable Inspector'}
              {activeTab === 'connectors' && 'Inbound Connectors (Gmail, Google Forms & Sheets)'}
              {activeTab === 'users' && 'Staff Directory & Privilege Governance'}
            </h2>
            <p>Autonomous Multi-Agent operations with strict Human-In-The-Loop authorization gates.</p>
          </div>

          <div className="system-status-bar">
            <div className="status-pill">
              <div className={`status-dot ${serverOnline ? 'active' : 'idle'}`} />
              <span>Backend API: {serverOnline ? 'Connected' : 'Offline'}</span>
            </div>
            <div className="status-pill">
              <div className={`status-dot ${health?.database_connected ? 'active' : 'idle'}`} />
              <span>Atlas DB: {health?.database_connected ? 'Online' : 'Mock/Local'}</span>
            </div>
            <div className="status-pill">
              <div className={`status-dot ${health?.redis_connected ? 'active' : 'idle'}`} />
              <span>Redis: {health?.redis_connected ? 'Active' : 'Local'}</span>
            </div>
          </div>
        </header>

        {/* BACKEND OFFLINE ALERT */}
        {!serverOnline && (
          <div style={{
            background: 'rgba(239, 68, 68, 0.15)',
            border: '1px solid rgba(239, 68, 68, 0.4)',
            color: '#f87171',
            padding: '14px 18px',
            borderRadius: '10px',
            marginBottom: '20px',
            fontSize: '0.88rem',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: '12px'
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
              <AlertCircle size={20} />
              <span>
                <strong>Backend Server Disconnected:</strong> FastAPI backend is not running at <code>http://127.0.0.1:8000</code>. Start it with <code>python main.py</code> in your project root to run agents.
              </span>
            </div>
            <button
              className="btn-secondary"
              onClick={fetchData}
              style={{ fontSize: '0.8rem', padding: '6px 12px', whiteSpace: 'nowrap', display: 'flex', alignItems: 'center', gap: '6px' }}
            >
              <RefreshCw size={14} /> Reconnect
            </button>
          </div>
        )}

        {actionMsg && (
          <div style={{
            background: 'rgba(16, 185, 129, 0.15)',
            border: '1px solid rgba(16, 185, 129, 0.3)',
            color: '#34d399',
            padding: '12px 18px',
            borderRadius: '10px',
            marginBottom: '20px',
            fontSize: '0.9rem',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between'
          }}>
            <span>{actionMsg}</span>
            <button onClick={() => setActionMsg('')} style={{ background: 'none', border: 'none', color: '#34d399', cursor: 'pointer' }}>
              <X size={16} />
            </button>
          </div>
        )}

        {errorMsg && (
          <div style={{
            background: 'rgba(239, 68, 68, 0.15)',
            border: '1px solid rgba(239, 68, 68, 0.4)',
            color: '#f87171',
            padding: '12px 18px',
            borderRadius: '10px',
            marginBottom: '20px',
            fontSize: '0.9rem',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between'
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <AlertCircle size={18} />
              <span>{errorMsg}</span>
            </div>
            <button onClick={() => setErrorMsg('')} style={{ background: 'none', border: 'none', color: '#f87171', cursor: 'pointer' }}>
              <X size={16} />
            </button>
          </div>
        )}

        {/* METRICS ROW (Overview, Command & Approvals) */}
        <div className="metrics-grid">
          <div className="metric-card amber">
            <div className="icon-wrap"><AlertCircle size={20} /></div>
            <div className="value">{pendingCount}</div>
            <div className="label">Pending HITL Approvals</div>
          </div>

          <div className="metric-card emerald">
            <div className="icon-wrap"><CheckCircle2 size={20} /></div>
            <div className="value">7</div>
            <div className="label">Active Autonomous Agents</div>
          </div>

          <div className="metric-card purple">
            <div className="icon-wrap"><DollarSign size={20} /></div>
            <div className="value">₹14.5L</div>
            <div className="label">Monthly Revenue Managed</div>
          </div>

          <div className="metric-card cyan">
            <div className="icon-wrap"><History size={20} /></div>
            <div className="value">{tasksHistory.length}</div>
            <div className="label">Total Directives Executed</div>
          </div>
        </div>

        {/* CLEAN EXECUTIVE OVERVIEW SNAPSHOT (To-The-Point Action Panel) */}
        {activeTab === 'overview' && (
          <div className="glass-panel" style={{ padding: '20px 24px', marginBottom: '24px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '12px', marginBottom: '16px' }}>
              <div>
                <h3 style={{ margin: 0, fontSize: '1.05rem', fontWeight: 700, color: '#f8fafc', display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <Cpu size={18} color="#38bdf8" />
                  <span>Operations Pulse &amp; 7-Agent Mesh</span>
                  <span className="type-pill" style={{ background: 'rgba(16, 185, 129, 0.15)', color: '#34d399', fontSize: '0.68rem', padding: '2px 8px' }}>
                    ● 24/7 ACTIVE
                  </span>
                </h3>
                <p style={{ margin: '3px 0 0', fontSize: '0.8rem', color: '#94a3b8' }}>
                  #1 AI_CEO &rarr; #2 ProjectAgent (MVP Core) &rarr; Specialist Execution Fleet
                </p>
              </div>
              <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                {pendingCount > 0 && (
                  <button
                    className="btn-approve"
                    onClick={() => setActiveTab('approvals')}
                    style={{ padding: '7px 14px', fontSize: '0.8rem', flex: 'none' }}
                  >
                    <ShieldCheck size={15} /> Review {pendingCount} Pending Approvals
                  </button>
                )}
                <button
                  className="btn-primary"
                  onClick={() => setSelectedDomainAgent('AI_CEO')}
                  style={{ padding: '7px 14px', fontSize: '0.8rem', display: 'flex', alignItems: 'center', gap: '6px' }}
                >
                  <FileText size={14} /> Agent Domain Reports
                </button>
              </div>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))', gap: '10px' }}>
              {FLEET_AGENTS.map((agent, idx) => {
                const AgentIcon = agent.icon;
                return (
                  <button
                    key={agent.id}
                    type="button"
                    onClick={() => setSelectedDomainAgent(agent.id)}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: '10px',
                      padding: '10px 12px',
                      background: 'rgba(15, 23, 42, 0.72)',
                      border: `1px solid ${agent.color}38`,
                      borderRadius: '10px',
                      cursor: 'pointer',
                      textAlign: 'left',
                      minWidth: 0,
                      transition: 'border-color 0.2s, transform 0.15s'
                    }}
                    title={`Open ${agent.name} Domain Report`}
                  >
                    <div style={{ width: '32px', height: '32px', borderRadius: '8px', background: agent.gradient, display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}>
                      <AgentIcon size={16} color="#fff" />
                    </div>
                    <div style={{ minWidth: 0, overflow: 'hidden' }}>
                      <div style={{ fontSize: '0.78rem', fontWeight: 700, color: '#f8fafc', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                        {idx + 1}. {agent.name}
                      </div>
                      <div style={{ fontSize: '0.68rem', color: agent.color, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                        {agent.role}
                      </div>
                    </div>
                  </button>
                );
              })}
            </div>
          </div>
        )}

        {/* KINETIC AGENT COLLABORATION WAR ROOM CANVAS (Command & Fleet Tabs) */}
        {(activeTab === 'command' || activeTab === 'fleet') && (
          <div className="glass-panel war-room-wrap">
            <div className="war-room-header">
              <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                <div className="brand-icon" style={{ width: '34px', height: '34px', borderRadius: '8px' }}>
                  <Cpu size={18} />
                </div>
                <div>
                  <h3 style={{ margin: 0, fontSize: '1rem', fontWeight: 700, color: '#f8fafc', display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <span>Agentic Operations War Room &amp; Live Mesh</span>
                    <span className="type-pill" style={{ background: 'rgba(16, 185, 129, 0.15)', color: '#34d399', fontSize: '0.68rem', padding: '2px 8px' }}>
                      ● ACTIVE MESH
                    </span>
                  </h3>
                  <p style={{ margin: '2px 0 0', fontSize: '0.78rem', color: '#94a3b8' }}>
                    Kinetic coordination across #1 AI CEO, #2 Hero ProjectAgent &amp; Specialist Workers
                  </p>
                </div>
              </div>

              <div style={{ display: 'flex', gap: '8px' }}>
                <button
                  className="btn-primary"
                  onClick={() => setSelectedDomainAgent(selectedDomainAgent ? null : 'AI_CEO')}
                  style={{ padding: '6px 12px', fontSize: '0.78rem', display: 'flex', alignItems: 'center', gap: '6px' }}
                >
                  <FileText size={14} />
                  <span>Agent Domain Reports</span>
                </button>
                <button
                  className="btn-secondary"
                  onClick={() => setSelectedFleetAgent(selectedFleetAgent ? null : FLEET_AGENTS[0])}
                  style={{ padding: '6px 12px', fontSize: '0.78rem', display: 'flex', alignItems: 'center', gap: '6px' }}
                >
                  <Layers size={14} />
                  <span>{selectedFleetAgent ? 'Hide Spec Panel' : 'Inspect Agent Specs'}</span>
                </button>
              </div>
            </div>

            <div className="war-room-canvas">
              {/* Telemetry HUD Bar */}
              <div className="telemetry-hud">
                <div className="telemetry-item">
                  <div className="telemetry-dot" />
                  <span>MESH STATE: <strong>{taskInProgress ? 'PIPELINE_ORCHESTRATING' : 'READY_STANDBY'}</strong></span>
                </div>
                <div className="telemetry-item">
                  <span>MODEL: <strong>GROQ_LLAMA_3.3_70B</strong></span>
                </div>
                <div className="telemetry-item">
                  <span>ORCHESTRATOR: <strong>LANGGRAPH_v0.2</strong></span>
                </div>
                <div className="telemetry-item">
                  <span>SECURITY GATEWAY: <strong style={{ color: '#34d399' }}>HITL_ENFORCED</strong></span>
                </div>
              </div>

              {/* Kinetic Nodes Grid */}
              <div className="agent-nodes-grid">
                {FLEET_AGENTS.map((agent, idx) => {
                  const isCurrentActive = taskInProgress && (simulatedExecutionStep === idx);
                  const isTaskCompleted = Boolean(runningTask?.steps?.some(s => s.agent === agent.id));
                  const isSelected = selectedFleetAgent?.id === agent.id;
                  const AgentIcon = agent.icon;

                  return (
                    <div
                      key={agent.id}
                      className={`agent-node-card ${isCurrentActive ? 'active' : ''} ${isTaskCompleted ? 'completed' : ''}`}
                      style={{
                        borderColor: isSelected ? agent.color : (isCurrentActive ? agent.color : undefined)
                      }}
                      onClick={() => setSelectedFleetAgent(agent)}
                    >
                      {/* Pulsing radar wave when actively computing */}
                      {isCurrentActive && <div className="radar-ring" style={{ borderColor: agent.color }} />}

                      <div
                        className="agent-node-avatar"
                        style={{
                          background: agent.gradient,
                          boxShadow: isCurrentActive ? `0 0 20px ${agent.color}` : `0 4px 12px rgba(0,0,0,0.5)`
                        }}
                      >
                        <AgentIcon size={22} color="#fff" />
                      </div>

                      <div className="agent-node-name">{agent.name}</div>
                      <div className="agent-node-role">{agent.role}</div>

                      <div
                        className="agent-node-badge"
                        style={{
                          background: isCurrentActive
                            ? `${agent.color}33`
                            : isTaskCompleted
                            ? 'rgba(16, 185, 129, 0.2)'
                            : 'rgba(255, 255, 255, 0.05)',
                          color: isCurrentActive
                            ? agent.color
                            : isTaskCompleted
                            ? '#34d399'
                            : '#94a3b8',
                          border: `1px solid ${isCurrentActive ? agent.color : isTaskCompleted ? 'rgba(16, 185, 129, 0.4)' : 'transparent'}`
                        }}
                      >
                        {isCurrentActive ? (
                          <>
                            <RefreshCw size={10} className="animate-spin" />
                            <span>Computing</span>
                          </>
                        ) : isTaskCompleted ? (
                          <>
                            <CheckCircle2 size={10} />
                            <span>Verified</span>
                          </>
                        ) : (
                          <span>Ready</span>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>

              {/* Selected Fleet Agent Quick Inspector Card */}
              {selectedFleetAgent && (
                <div style={{
                  marginTop: '18px',
                  background: 'rgba(10, 15, 29, 0.95)',
                  border: `1px solid ${selectedFleetAgent.color}44`,
                  borderRadius: '12px',
                  padding: '16px 20px',
                  position: 'relative'
                }}>
                  <button
                    onClick={() => setSelectedFleetAgent(null)}
                    style={{
                      position: 'absolute',
                      top: '12px',
                      right: '12px',
                      background: 'none',
                      border: 'none',
                      color: '#94a3b8',
                      cursor: 'pointer'
                    }}
                  >
                    <X size={16} />
                  </button>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '8px' }}>
                    <span style={{ fontSize: '0.95rem', fontWeight: 700, color: selectedFleetAgent.color }}>
                      {selectedFleetAgent.name} ({selectedFleetAgent.role})
                    </span>
                    <span className="type-pill" style={{ background: `${selectedFleetAgent.color}22`, color: selectedFleetAgent.color, fontSize: '0.72rem' }}>
                      Directive Tag: {selectedFleetAgent.tag}
                    </span>
                  </div>
                  <p style={{ fontSize: '0.82rem', color: '#cbd5e1', margin: '0 0 10px', lineHeight: '1.4' }}>
                    {selectedFleetAgent.description}
                  </p>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
                    <span style={{ fontSize: '0.76rem', color: '#64748b' }}>Connected Tools & Skills:</span>
                    {selectedFleetAgent.tools.map((t, idx) => (
                      <span key={idx} className="tool-tag" style={{ border: `1px solid ${selectedFleetAgent.color}33`, color: '#e2e8f0' }}>
                        {t}
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        )}

        {/* AI COMMAND BOX (Visible on Overview & Command) */}
        {(activeTab === 'overview' || activeTab === 'command') && (
          <div className="command-box">
            <h3><Sparkles size={18} color="#818cf8" /> Submit Strategic Directive to AI CEO</h3>
            <p>Enter an executive instruction. The AI CEO will parse intent, and the Supervisor will coordinate workers.</p>

            {/* Quick Directive Templates */}
            <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', marginBottom: '14px' }}>
              <span style={{ fontSize: '0.8rem', color: '#64748b', alignSelf: 'center', marginRight: '4px' }}>Quick Prompts:</span>
              {QUICK_DIRECTIVES.map((tpl, i) => (
                <button
                  key={i}
                  type="button"
                  onClick={() => {
                    setGoalInput(tpl.prompt);
                    handleLaunchGoal(null, tpl.prompt);
                  }}
                  disabled={taskInProgress}
                  style={{
                    background: 'rgba(99, 102, 241, 0.1)',
                    border: '1px solid rgba(99, 102, 241, 0.25)',
                    color: '#a5b4fc',
                    borderRadius: '20px',
                    padding: '4px 12px',
                    fontSize: '0.78rem',
                    cursor: taskInProgress ? 'not-allowed' : 'pointer',
                    transition: 'all 0.15s ease'
                  }}
                  onMouseEnter={(e) => { e.currentTarget.style.background = 'rgba(99, 102, 241, 0.25)'; }}
                  onMouseLeave={(e) => { e.currentTarget.style.background = 'rgba(99, 102, 241, 0.1)'; }}
                >
                  {tpl.label}
                </button>
              ))}
            </div>
            
            <form onSubmit={handleLaunchGoal} className="command-input-row">
              <input
                type="text"
                className="command-input"
                placeholder="e.g. Client: Nexus Retail. Raw requirement: Build an AI WhatsApp bot with Notion inventory sync..."
                value={goalInput}
                onChange={(e) => setGoalInput(e.target.value)}
                disabled={taskInProgress}
              />
              <button type="submit" className="btn-primary" disabled={taskInProgress || !goalInput.trim()}>
                {taskInProgress ? (
                  <>
                    <RefreshCw className="animate-spin" size={16} />
                    <span>Orchestrating...</span>
                  </>
                ) : (
                  <>
                    <Send size={16} />
                    <span>Execute</span>
                  </>
                )}
              </button>
            </form>

            {/* Live Task Result Stepper */}
            {runningTask && (
              <div className="task-live-box">
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <strong style={{ fontSize: '0.95rem', display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <Sparkles size={16} color="#818cf8" />
                    Task Execution Plan & Trace:
                  </strong>
                  <span className="type-pill" style={{ background: 'rgba(99, 102, 241, 0.2)', color: '#818cf8' }}>
                    Status: {runningTask.status}
                  </span>
                </div>

                <div className="task-steps">
                  {runningTask.steps?.map((step, idx) => (
                    <div key={idx} className="task-step">
                      <span className="agent-tag">{step.agent}</span>
                      <ArrowRight size={14} color="#64748b" />
                      <span>{step.action}</span>
                    </div>
                  ))}
                </div>

                {runningTask.summary && (
                  <p style={{ marginTop: '12px', fontSize: '0.88rem', color: '#94a3b8' }}>
                    💡 <em>{runningTask.summary}</em>
                  </p>
                )}

                {/* Generated Artifacts Section */}
                {runningTask.artifacts && Object.keys(runningTask.artifacts).length > 0 && (
                  <div style={{ marginTop: '18px' }}>
                    {renderDeliverableCard(runningTask.artifacts)}
                  </div>
                )}
              </div>
            )}
          </div>
        )}

        {/* TASK HISTORY VIEW (When History Tab is selected) */}
        {activeTab === 'history' && (
          <div>
            <div className="section-header">
              <h3>Directives & Multi-Agent Execution History ({tasksHistory.length})</h3>
              <button className="btn-secondary" onClick={fetchData} style={{ display: 'flex', alignItems: 'center', gap: '6px', padding: '6px 12px', fontSize: '0.82rem' }}>
                <RefreshCw size={14} /> Refresh History
              </button>
            </div>

            {tasksHistory.length === 0 ? (
              <div style={{
                background: 'var(--bg-card)',
                padding: '30px',
                borderRadius: '12px',
                textAlign: 'center',
                color: '#64748b',
                border: '1px dashed var(--border-subtle)'
              }}>
                <Clock size={32} color="#6366f1" style={{ margin: '0 auto 10px' }} />
                <p>No task history yet. Submit a directive in "AI Command" to see agents in action.</p>
              </div>
            ) : (
              <div style={{ display: 'grid', gridTemplateColumns: selectedTask ? '1fr 1.25fr' : '1fr', gap: '20px' }}>
                {/* Tasks List */}
                <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                  {tasksHistory.map((task) => (
                    <div
                      key={task.task_id}
                      onClick={() => setSelectedTask(task)}
                      style={{
                        background: selectedTask?.task_id === task.task_id ? 'rgba(99, 102, 241, 0.15)' : 'var(--bg-card)',
                        border: selectedTask?.task_id === task.task_id ? '1px solid #6366f1' : '1px solid var(--border-subtle)',
                        borderRadius: '12px',
                        padding: '16px',
                        cursor: 'pointer',
                        transition: 'all 0.2s ease'
                      }}
                    >
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
                        <span style={{ fontWeight: 600, color: '#f8fafc', fontSize: '0.9rem', flex: 1, marginRight: '10px' }}>
                          {task.goal}
                        </span>
                        <span className={`type-pill ${task.status === 'COMPLETED' ? 'compliance' : 'invoice'}`}>
                          {task.status}
                        </span>
                      </div>

                      <div style={{ display: 'flex', alignItems: 'center', gap: '14px', fontSize: '0.78rem', color: '#94a3b8' }}>
                        <span>🕒 {new Date(task.created_at).toLocaleTimeString()}</span>
                        <span>🤖 {task.steps?.length || 0} Agents Executed</span>
                        {task.artifacts && Object.keys(task.artifacts).length > 0 && (
                          <span style={{ color: '#34d399' }}>📦 {Object.keys(task.artifacts).length} Artifacts</span>
                        )}
                      </div>

                      {task.summary && (
                        <p style={{ fontSize: '0.8rem', color: '#64748b', marginTop: '8px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                          {task.summary}
                        </p>
                      )}
                    </div>
                  ))}
                </div>

                {/* Selected Task Deep-Dive Panel */}
                {selectedTask && (
                  <div style={{
                    background: 'var(--bg-card)',
                    border: '1px solid var(--border-subtle)',
                    borderRadius: '12px',
                    padding: '20px',
                    height: 'fit-content'
                  }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '12px' }}>
                      <h4 style={{ margin: 0, fontSize: '0.98rem', display: 'flex', alignItems: 'center', gap: '8px', color: '#a5b4fc' }}>
                        <Sparkles size={16} /> Detailed Execution Trace & Deliverables
                      </h4>
                      <span className="type-pill" style={{ background: 'rgba(99, 102, 241, 0.2)', color: '#818cf8' }}>
                        {selectedTask.status}
                      </span>
                    </div>

                    <div style={{ marginBottom: '16px' }}>
                      <span style={{ color: '#64748b', fontSize: '0.8rem', display: 'block' }}>Directive:</span>
                      <p style={{ margin: '4px 0 0', fontWeight: 600, fontSize: '0.9rem' }}>{selectedTask.goal}</p>
                    </div>

                    {/* Stepper Breakdown */}
                    <div style={{ marginBottom: '18px' }}>
                      <span style={{ color: '#64748b', fontSize: '0.8rem', display: 'block', marginBottom: '8px' }}>Agent Execution Flow:</span>
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                        {selectedTask.steps?.map((step, idx) => (
                          <div key={idx} style={{
                            background: 'rgba(15, 23, 42, 0.6)',
                            border: '1px solid rgba(255, 255, 255, 0.05)',
                            borderRadius: '8px',
                            padding: '8px 12px'
                          }}>
                            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                              <span className="agent-tag" style={{ fontSize: '0.78rem' }}>{step.agent}</span>
                              <span style={{ fontSize: '0.75rem', color: '#34d399' }}>✓ {step.status}</span>
                            </div>
                            <div style={{ fontSize: '0.8rem', fontWeight: 500, color: '#e2e8f0', marginTop: '4px' }}>
                              Action: <code>{step.action}</code>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>

                    {/* Generated Artifacts Visual Display */}
                    {selectedTask.artifacts && Object.keys(selectedTask.artifacts).length > 0 && (
                      <div style={{ marginTop: '14px' }}>
                        <div style={{ color: '#a5b4fc', fontSize: '0.84rem', fontWeight: 600, marginBottom: '10px' }}>
                          📦 Generated Deliverables by Agents:
                        </div>
                        {renderDeliverableCard(selectedTask.artifacts)}

                        {/* Collapsible Raw JSON Details */}
                        <details style={{ marginTop: '14px', fontSize: '0.78rem', color: '#64748b' }}>
                          <summary style={{ cursor: 'pointer', userSelect: 'none' }}>View Raw JSON Data</summary>
                          <pre style={{
                            background: 'rgba(0, 0, 0, 0.5)',
                            padding: '10px',
                            borderRadius: '6px',
                            color: '#38bdf8',
                            overflowX: 'auto',
                            maxHeight: '200px',
                            marginTop: '6px'
                          }}>
                            {JSON.stringify(selectedTask.artifacts, null, 2)}
                          </pre>
                        </details>
                      </div>
                    )}
                  </div>
                )}
              </div>
            )}
          </div>
        )}

        {/* HITL APPROVALS SECTION */}
        {(activeTab === 'overview' || activeTab === 'approvals') && (() => {
          const pendingApprovals = approvals.filter(a => a.status === 'PENDING');
          const resolvedApprovals = approvals.filter(a => a.status !== 'PENDING');
          const displayedApprovals = approvalFilter === 'PENDING'
            ? pendingApprovals
            : approvalFilter === 'APPROVED'
            ? resolvedApprovals
            : approvals;

          return (
            <div>
              <div className="section-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '12px' }}>
                <h3>Human-in-the-Loop Approvals ({displayedApprovals.length})</h3>
                <div style={{ display: 'flex', gap: '8px' }}>
                  <button
                    className="type-pill"
                    style={{
                      background: approvalFilter === 'PENDING' ? '#6366f1' : 'rgba(99, 102, 241, 0.1)',
                      color: approvalFilter === 'PENDING' ? '#ffffff' : '#a5b4fc',
                      cursor: 'pointer',
                      border: '1px solid rgba(99, 102, 241, 0.3)',
                      padding: '6px 14px',
                      fontSize: '0.8rem'
                    }}
                    onClick={() => setApprovalFilter('PENDING')}
                  >
                    ⏳ Pending ({pendingApprovals.length})
                  </button>
                  <button
                    className="type-pill"
                    style={{
                      background: approvalFilter === 'APPROVED' ? '#10b981' : 'rgba(16, 185, 129, 0.1)',
                      color: approvalFilter === 'APPROVED' ? '#ffffff' : '#6ee7b7',
                      cursor: 'pointer',
                      border: '1px solid rgba(16, 185, 129, 0.3)',
                      padding: '6px 14px',
                      fontSize: '0.8rem'
                    }}
                    onClick={() => setApprovalFilter('APPROVED')}
                  >
                    ✅ Approved & Released ({resolvedApprovals.length})
                  </button>
                  <button
                    className="type-pill"
                    style={{
                      background: approvalFilter === 'ALL' ? '#3b82f6' : 'rgba(59, 130, 246, 0.1)',
                      color: approvalFilter === 'ALL' ? '#ffffff' : '#93c5fd',
                      cursor: 'pointer',
                      border: '1px solid rgba(59, 130, 246, 0.3)',
                      padding: '6px 14px',
                      fontSize: '0.8rem'
                    }}
                    onClick={() => setApprovalFilter('ALL')}
                  >
                    📋 All ({approvals.length})
                  </button>
                </div>
              </div>

              {displayedApprovals.length === 0 ? (
                <div style={{
                  background: 'var(--bg-card)',
                  padding: '30px',
                  borderRadius: '12px',
                  textAlign: 'center',
                  color: '#64748b',
                  border: '1px dashed var(--border-subtle)',
                  marginBottom: '32px'
                }}>
                  <CheckCircle2 size={32} color="#10b981" style={{ margin: '0 auto 10px' }} />
                  <p>No approvals found for filter: <strong>{approvalFilter}</strong>.</p>
                </div>
              ) : (
                <div className="approvals-grid">
                  {displayedApprovals.map((ticket) => {
                    const isEditing = editingTicketId === ticket.id;
                    const isPackage = ticket.approval_type === 'PROJECT_PACKAGE';
                    const isMVP = ticket.approval_type === 'MVP_PROPOSAL';
                    const isQuotation = ticket.approval_type === 'QUOTATION';
                    const isSOW = ticket.approval_type === 'PROJECT_SOW';

                  return (
                    <div key={ticket.id} className="approval-card" style={{ gridColumn: (isPackage || isMVP || isQuotation) ? 'span 2' : 'span 1' }}>
                      <div>
                        <div className="approval-card-top">
                          <div>
                            <div className="approval-title">{ticket.title}</div>
                            <span style={{ fontSize: '0.78rem', color: '#64748b' }}>Ticket ID: {ticket.id} | Coordinator: {ticket.agent_name}</span>
                          </div>
                          <span className={`type-pill ${
                            ticket.approval_type === 'PROJECT_PACKAGE' ? 'mvp' :
                            ticket.approval_type === 'INVOICE' ? 'invoice' :
                            ticket.approval_type === 'CLIENT_EMAIL' ? 'email' :
                            ticket.approval_type === 'MVP_PROPOSAL' ? 'mvp' :
                            ticket.approval_type === 'QUOTATION' ? 'quotation' :
                            ticket.approval_type === 'PAYROLL' ? 'payroll' : 'compliance'
                          }`}>
                            {ticket.approval_type}
                          </span>
                        </div>

                        <p style={{ fontSize: '0.84rem', color: '#94a3b8', marginBottom: '14px' }}>
                          {ticket.description}
                        </p>

                        {/* Interactive Edit Box */}
                        {isEditing ? (
                          <div style={{ marginBottom: '16px' }}>
                            <div style={{ fontSize: '0.8rem', color: '#a5b4fc', marginBottom: '6px', fontWeight: 600 }}>
                              ✏️ Modify Payload JSON before Human Sign-off:
                            </div>
                            <textarea
                              style={{
                                width: '100%',
                                minHeight: '260px',
                                background: '#090d16',
                                color: '#34d399',
                                border: '1px solid #6366f1',
                                borderRadius: '8px',
                                padding: '12px',
                                fontFamily: 'monospace',
                                fontSize: '0.82rem',
                                resize: 'vertical',
                                boxSizing: 'border-box'
                              }}
                              value={editedPayloadText}
                              onChange={(e) => setEditedPayloadText(e.target.value)}
                            />
                            <div style={{ display: 'flex', gap: '8px', marginTop: '8px' }}>
                              <button
                                className="btn-approve"
                                style={{ padding: '6px 14px', fontSize: '0.82rem', flex: 'none' }}
                                onClick={() => {
                                  try {
                                    const parsed = JSON.parse(editedPayloadText);
                                    handleApprovalAction(ticket.id, 'APPROVE', parsed);
                                    setEditingTicketId(null);
                                  } catch (e) {
                                    alert('Invalid JSON: ' + e.message);
                                  }
                                }}
                              >
                                <Check size={14} /> Save & Release
                              </button>
                              <button
                                className="btn-reject"
                                style={{ padding: '6px 14px', fontSize: '0.82rem', flex: 'none', background: '#334155' }}
                                onClick={() => setEditingTicketId(null)}
                              >
                                Cancel
                              </button>
                            </div>
                          </div>
                        ) : (
                          <>
                            {/* Rich Project Package View (All-In-One Dossier) */}
                            {isPackage && ticket.payload && (
                              <div style={{ marginBottom: '14px' }}>
                                {renderDeliverableCard(ticket.payload)}
                              </div>
                            )}

                            {/* Rich MVP Preview */}
                            {isMVP && ticket.payload && (
                              <div style={{ marginBottom: '14px' }}>
                                {renderDeliverableCard({ mvp_proposal: ticket.payload })}
                              </div>
                            )}

                            {/* Rich Quotation Preview */}
                            {isQuotation && ticket.payload && (
                              <div style={{ marginBottom: '14px' }}>
                                {renderDeliverableCard({ quotation: ticket.payload })}
                              </div>
                            )}

                            {/* Rich SOW Preview */}
                            {isSOW && ticket.payload && (
                              <div style={{ marginBottom: '14px' }}>
                                {renderDeliverableCard({ project_sow: ticket.payload })}
                              </div>
                            )}

                            {/* Standard Preview for other types */}
                            {!isPackage && !isMVP && !isQuotation && !isSOW && (
                              <div className="approval-payload-preview">
                                {JSON.stringify(ticket.payload, null, 2)}
                              </div>
                            )}
                          </>
                        )}
                      </div>

                      <div className="approval-actions" style={{ marginTop: '12px', flexWrap: 'wrap' }}>
                        {ticket.status === 'PENDING' ? (
                          <>
                            <button
                              className="btn-approve"
                              onClick={() => handleApprovalAction(ticket.id, 'APPROVE')}
                            >
                              <Check size={16} /> Approve &amp; Release
                            </button>
                            <button
                              style={{
                                background: 'linear-gradient(135deg, #6366f1, #4f46e5)',
                                border: '1px solid rgba(99,102,241,0.4)',
                                color: '#ffffff',
                                borderRadius: '8px',
                                padding: '8px 14px',
                                fontSize: '0.84rem',
                                fontWeight: '600',
                                cursor: 'pointer',
                                display: 'flex',
                                alignItems: 'center',
                                gap: '6px'
                              }}
                              onClick={() => handleApprovalAction(ticket.id, 'DELEGATE_CEO')}
                              title="Request AI CEO to auto-evaluate and sign off under L2 Policy so operations never halt"
                            >
                              <Sparkles size={15} /> Delegate to AI CEO
                            </button>
                            <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
                              {['pdf', 'docx', 'xlsx', 'ods', 'png'].map((fmt) => (
                                <button
                                  key={fmt}
                                  style={{
                                    background: 'rgba(14, 165, 233, 0.14)',
                                    border: '1px solid rgba(56, 189, 248, 0.35)',
                                    color: '#38bdf8',
                                    borderRadius: '8px',
                                    padding: '7px 11px',
                                    fontSize: '0.76rem',
                                    fontWeight: 700,
                                    cursor: 'pointer',
                                    textTransform: 'uppercase'
                                  }}
                                  onClick={() => handleExportTicket(ticket.id, fmt)}
                                >
                                  {fmt === 'png' ? 'Snap PNG' : fmt}
                                </button>
                              ))}
                              <button
                                style={{
                                  background: 'rgba(16, 185, 129, 0.14)',
                                  border: '1px solid rgba(16, 185, 129, 0.35)',
                                  color: '#34d399',
                                  borderRadius: '8px',
                                  padding: '7px 11px',
                                  fontSize: '0.76rem',
                                  fontWeight: 700,
                                  cursor: 'pointer',
                                  display: 'flex',
                                  alignItems: 'center',
                                  gap: '5px'
                                }}
                                onClick={() => handleOpenPrototype(ticket.id)}
                              >
                                <Eye size={13} /> Live Prototype
                              </button>
                            </div>
                            <button
                              style={{
                                background: '#334155',
                                border: '1px solid rgba(255,255,255,0.1)',
                                color: '#cbd5e1',
                                borderRadius: '8px',
                                padding: '8px 14px',
                                fontSize: '0.84rem',
                                cursor: 'pointer',
                                display: 'flex',
                                alignItems: 'center',
                                gap: '6px'
                              }}
                              onClick={() => {
                                if (isEditing) {
                                  setEditingTicketId(null);
                                } else {
                                  setEditingTicketId(ticket.id);
                                  setEditedPayloadText(JSON.stringify(ticket.payload, null, 2));
                                }
                              }}
                            >
                              <Code2 size={15} /> {isEditing ? 'Close' : 'Edit'}
                            </button>
                            <button
                              className="btn-reject"
                              onClick={() => handleApprovalAction(ticket.id, 'REJECT')}
                            >
                              <X size={16} /> Reject
                            </button>
                          </>
                        ) : (
                          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', width: '100%', gap: '10px', flexWrap: 'wrap' }}>
                            <span style={{
                              background: 'rgba(16, 185, 129, 0.15)',
                              border: '1px solid rgba(16, 185, 129, 0.3)',
                              color: '#34d399',
                              borderRadius: '8px',
                              padding: '6px 14px',
                              fontSize: '0.84rem',
                              fontWeight: 600,
                              display: 'flex',
                              alignItems: 'center',
                              gap: '6px'
                            }}>
                              <CheckCircle2 size={16} /> {ticket.status} by {ticket.resolved_by || 'Admin'}
                            </span>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
                              {['pdf', 'docx', 'xlsx', 'ods', 'png'].map((fmt) => (
                                <button
                                  key={fmt}
                                  style={{
                                    background: 'rgba(14, 165, 233, 0.14)',
                                    border: '1px solid rgba(56, 189, 248, 0.35)',
                                    color: '#38bdf8',
                                    borderRadius: '7px',
                                    padding: '5px 10px',
                                    fontSize: '0.74rem',
                                    fontWeight: 700,
                                    cursor: 'pointer',
                                    textTransform: 'uppercase'
                                  }}
                                  onClick={() => handleExportTicket(ticket.id, fmt)}
                                >
                                  {fmt === 'png' ? 'Snap' : fmt}
                                </button>
                              ))}
                              <button
                                style={{
                                  background: 'rgba(16, 185, 129, 0.14)',
                                  border: '1px solid rgba(16, 185, 129, 0.35)',
                                  color: '#34d399',
                                  borderRadius: '7px',
                                  padding: '5px 10px',
                                  fontSize: '0.74rem',
                                  fontWeight: 700,
                                  cursor: 'pointer',
                                  display: 'flex',
                                  alignItems: 'center',
                                  gap: '4px'
                                }}
                                onClick={() => handleOpenPrototype(ticket.id)}
                              >
                                <Eye size={13} /> Prototype
                              </button>
                              {ticket.resolved_at && (
                                <span style={{ fontSize: '0.78rem', color: '#64748b' }}>
                                  Released at {new Date(ticket.resolved_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                                </span>
                              )}
                            </div>
                          </div>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        );
      })()}

        {/* AGENT FLEET SPEC GRID (Visible on Fleet tab) */}
        {activeTab === 'fleet' && (
          <div>
            <div className="section-header">
              <h3>Specialized Worker Agent Fleet Specifications</h3>
            </div>

            <div className="agents-grid">
              {FLEET_AGENTS.map((agent) => {
                const AgentIcon = agent.icon;
                return (
                  <div key={agent.id} className="agent-status-card" style={{ borderTop: `2px solid ${agent.color}` }}>
                    <div className="agent-card-header">
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <div style={{ width: '28px', height: '28px', borderRadius: '6px', background: agent.gradient, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                          <AgentIcon size={16} color="#fff" />
                        </div>
                        <div className="agent-name">{agent.name}</div>
                      </div>
                      <span className="type-pill" style={{ background: `${agent.color}22`, color: agent.color }}>
                        Active
                      </span>
                    </div>
                    <p style={{ fontSize: '0.8rem', color: '#94a3b8', margin: '4px 0' }}>
                      {agent.description}
                    </p>
                    <div className="agent-tools">
                      {agent.tools.map((t, idx) => (
                        <span key={idx} className="tool-tag">{t}</span>
                      ))}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {/* AUDIT LOG TABLE WITH INTERACTIVE DELIVERABLE INSPECTOR */}
        {(activeTab === 'overview' || activeTab === 'audit') && (
          <div>
            <div className="section-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div>
                <h3>Immutable Audit Trail (MongoDB Atlas + Kafka Stream)</h3>
                <p style={{ fontSize: '0.82rem', color: '#64748b', margin: '2px 0 0' }}>
                  Click on any row or click <strong>"Inspect Work"</strong> to view the exact deliverables, prompt context, and calculations produced by each agent.
                </p>
              </div>
            </div>

            <div className="audit-table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Timestamp</th>
                    <th>Actor</th>
                    <th>Type</th>
                    <th>Action</th>
                    <th>Status</th>
                    <th>Exact Deliverable</th>
                  </tr>
                </thead>
                <tbody>
                  {auditLogs.map((log, idx) => {
                    const isExpanded = expandedAuditIdx === idx;
                    const hasDeliverables = Boolean(log.details && (log.details.output || log.details.input || log.details.payload));

                    return (
                      <React.Fragment key={idx}>
                        <tr
                          onClick={() => setExpandedAuditIdx(isExpanded ? null : idx)}
                          style={{
                            cursor: 'pointer',
                            background: isExpanded ? 'rgba(99, 102, 241, 0.12)' : undefined,
                            transition: 'background 0.15s ease'
                          }}
                        >
                          <td style={{ color: '#64748b', fontSize: '0.78rem' }}>
                            {new Date(log.timestamp).toLocaleTimeString()}
                          </td>
                          <td style={{ fontWeight: 600 }}>{log.agent_name || log.actor_id}</td>
                          <td>
                            <span className="type-pill" style={{
                              background: log.actor_type === 'AGENT' ? 'rgba(99, 102, 241, 0.15)' : 'rgba(16, 185, 129, 0.15)',
                              color: log.actor_type === 'AGENT' ? '#818cf8' : '#34d399'
                            }}>
                              {log.actor_type}
                            </span>
                          </td>
                          <td><code>{log.action}</code></td>
                          <td><span className="status-badge-success">{log.status}</span></td>
                          <td>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                              <button
                                type="button"
                                onClick={(e) => {
                                  e.stopPropagation();
                                  setSelectedAuditLog(log);
                                }}
                                style={{
                                  background: 'rgba(99, 102, 241, 0.18)',
                                  border: '1px solid rgba(99, 102, 241, 0.4)',
                                  color: '#c7d2fe',
                                  borderRadius: '6px',
                                  padding: '4px 10px',
                                  fontSize: '0.76rem',
                                  cursor: 'pointer',
                                  display: 'inline-flex',
                                  alignItems: 'center',
                                  gap: '5px',
                                  fontWeight: 500
                                }}
                              >
                                <Eye size={13} />
                                <span>Inspect Work</span>
                              </button>
                              <span style={{ color: '#64748b' }}>
                                {isExpanded ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
                              </span>
                            </div>
                          </td>
                        </tr>

                        {/* Expandable Inline Deliverables View */}
                        {isExpanded && (
                          <tr>
                            <td colSpan={6} style={{
                              padding: '16px 20px',
                              background: 'rgba(10, 15, 29, 0.95)',
                              borderLeft: '3px solid #6366f1',
                              borderBottom: '1px solid rgba(99, 102, 241, 0.25)'
                            }}>
                              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
                                <span style={{ fontSize: '0.85rem', fontWeight: 600, color: '#a5b4fc', display: 'flex', alignItems: 'center', gap: '6px' }}>
                                  <Sparkles size={16} /> Deliverables generated by {log.agent_name || log.actor_id}:
                                </span>
                                <button
                                  type="button"
                                  onClick={() => setSelectedAuditLog(log)}
                                  className="btn-secondary"
                                  style={{ padding: '4px 10px', fontSize: '0.76rem', display: 'flex', alignItems: 'center', gap: '5px' }}
                                >
                                  <ExternalLink size={12} /> Open Full Inspector Modal
                                </button>
                              </div>

                              {hasDeliverables ? (
                                renderDeliverableCard(log)
                              ) : (
                                <p style={{ color: '#64748b', fontSize: '0.8rem', margin: 0 }}>No structured deliverable data available for this step.</p>
                              )}

                              {/* Collapsible Raw JSON Data */}
                              <details style={{ marginTop: '12px', fontSize: '0.78rem', color: '#64748b' }}>
                                <summary style={{ cursor: 'pointer', userSelect: 'none' }}>View Raw Log Details JSON</summary>
                                <pre style={{
                                  background: 'rgba(0, 0, 0, 0.6)',
                                  padding: '12px',
                                  borderRadius: '6px',
                                  color: '#38bdf8',
                                  overflowX: 'auto',
                                  maxHeight: '180px',
                                  marginTop: '6px'
                                }}>
                                  {JSON.stringify(log.details, null, 2)}
                                </pre>
                              </details>
                            </td>
                          </tr>
                        )}
                      </React.Fragment>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* USERS & STAFF MANAGEMENT TAB (OWNER ONLY) */}
        {activeTab === 'users' && currentUser?.role === 'OWNER' && (
          <UsersAdminView apiBase={API_BASE} authToken={authToken} />
        )}

        {/* INBOUND CONNECTORS TAB (GMAIL, FORMS, SHEETS) */}
        {activeTab === 'connectors' && (
          <ConnectorsAdminView apiBase={API_BASE} authToken={authToken} />
        )}

        {/* DEDICATED AUDIT DELIVERABLE INSPECTOR MODAL */}
        {selectedAuditLog && (
          <div style={{
            position: 'fixed',
            inset: 0,
            background: 'rgba(0, 0, 0, 0.75)',
            backdropFilter: 'blur(4px)',
            zIndex: 100,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            padding: '20px'
          }}>
            <div style={{
              background: '#0e1422',
              border: '1px solid rgba(99, 102, 241, 0.4)',
              borderRadius: '14px',
              width: '100%',
              maxWidth: '850px',
              maxHeight: '90vh',
              overflowY: 'auto',
              boxShadow: '0 25px 50px -12px rgba(0, 0, 0, 0.8)',
              padding: '24px',
              position: 'relative'
            }}>
              {/* Modal Header */}
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '16px', marginBottom: '20px' }}>
                <div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                    <h3 style={{ margin: 0, fontSize: '1.2rem', color: '#f8fafc', display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <Eye size={20} color="#818cf8" />
                      Deliverable Inspector: {selectedAuditLog.agent_name || selectedAuditLog.actor_id}
                    </h3>
                    <span className="type-pill" style={{
                      background: selectedAuditLog.actor_type === 'AGENT' ? 'rgba(99, 102, 241, 0.2)' : 'rgba(16, 185, 129, 0.2)',
                      color: selectedAuditLog.actor_type === 'AGENT' ? '#818cf8' : '#34d399'
                    }}>
                      {selectedAuditLog.actor_type}
                    </span>
                  </div>
                  <p style={{ margin: '6px 0 0', fontSize: '0.82rem', color: '#94a3b8' }}>
                    Action: <code>{selectedAuditLog.action}</code> • Recorded at {new Date(selectedAuditLog.timestamp).toLocaleString()}
                  </p>
                </div>

                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <button
                    className="btn-secondary"
                    onClick={() => copyToClipboard(selectedAuditLog.details)}
                    style={{ padding: '6px 12px', fontSize: '0.78rem', display: 'flex', alignItems: 'center', gap: '6px' }}
                  >
                    <Copy size={14} />
                    <span>{copiedNotification ? 'Copied!' : 'Copy JSON'}</span>
                  </button>
                  <button
                    onClick={() => setSelectedAuditLog(null)}
                    style={{ background: 'none', border: 'none', color: '#94a3b8', cursor: 'pointer', padding: '4px' }}
                  >
                    <X size={20} />
                  </button>
                </div>
              </div>

              {/* Modal Content */}
              <div>
                <h4 style={{ fontSize: '0.9rem', color: '#c7d2fe', marginBottom: '12px' }}>
                  Exact Output & Deliverable Produced:
                </h4>
                {renderDeliverableCard(selectedAuditLog)}

                {/* Raw Inspector */}
                <div style={{ marginTop: '20px', borderTop: '1px solid var(--border-subtle)', paddingTop: '16px' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                    <span style={{ fontSize: '0.8rem', color: '#64748b', fontWeight: 600 }}>Raw Log Payload:</span>
                  </div>
                  <pre style={{
                    background: '#070a13',
                    border: '1px solid rgba(255, 255, 255, 0.08)',
                    padding: '14px',
                    borderRadius: '8px',
                    color: '#38bdf8',
                    overflowX: 'auto',
                    maxHeight: '220px',
                    fontSize: '0.8rem',
                    margin: 0
                  }}>
                    {JSON.stringify(selectedAuditLog.details, null, 2)}
                  </pre>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* AGENT DOMAIN OPERATIONS REPORT MODAL (DONE VS PENDING) */}
        {selectedDomainAgent && (
          <div style={{
            position: 'fixed',
            inset: 0,
            background: 'rgba(0, 0, 0, 0.75)',
            backdropFilter: 'blur(5px)',
            zIndex: 110,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            padding: '20px'
          }} onClick={() => setSelectedDomainAgent(null)}>
            <div style={{
              background: '#0e1422',
              border: '1px solid rgba(129, 140, 248, 0.35)',
              borderRadius: '14px',
              width: '100%',
              maxWidth: '850px',
              maxHeight: '88vh',
              overflowY: 'auto',
              boxShadow: '0 25px 50px -12px rgba(0, 0, 0, 0.85)',
              padding: '24px',
              position: 'relative'
            }} onClick={e => e.stopPropagation()}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', borderBottom: '1px solid rgba(255,255,255,0.08)', paddingBottom: '16px', marginBottom: '18px' }}>
                <div>
                  <h3 style={{ margin: 0, fontSize: '1.25rem', color: '#f8fafc', display: 'flex', alignItems: 'center', gap: '10px' }}>
                    <FileText size={22} color="#818cf8" />
                    <span>Agent Domain Operations Report</span>
                  </h3>
                  <p style={{ margin: '4px 0 0', fontSize: '0.82rem', color: '#94a3b8' }}>
                    Real-time operational audit: Verified What's Done vs What's Yet To Be Done across the autonomous fleet.
                  </p>
                </div>
                <button
                  onClick={() => setSelectedDomainAgent(null)}
                  style={{ background: 'none', border: 'none', color: '#94a3b8', cursor: 'pointer', padding: '4px' }}
                >
                  <X size={20} />
                </button>
              </div>

              {/* Agent Filter Tabs */}
              <div style={{ display: 'flex', gap: '8px', marginBottom: '18px', overflowX: 'auto', paddingBottom: '4px' }}>
                {['AI_CEO', 'CommsAgent', 'FinanceAgent', 'ComplianceAgent', 'HRAgent', 'AnalyticsAgent', 'ProjectAgent'].map(k => (
                  <button
                    key={k}
                    onClick={() => setSelectedDomainAgent(k)}
                    style={{
                      background: selectedDomainAgent === k ? 'rgba(99, 102, 241, 0.25)' : 'rgba(30, 41, 59, 0.5)',
                      border: selectedDomainAgent === k ? '1px solid #818cf8' : '1px solid rgba(255, 255, 255, 0.08)',
                      color: selectedDomainAgent === k ? '#c7d2fe' : '#94a3b8',
                      borderRadius: '8px',
                      padding: '6px 12px',
                      fontSize: '0.78rem',
                      fontWeight: 600,
                      cursor: 'pointer',
                      whiteSpace: 'nowrap'
                    }}
                  >
                    {k}
                  </button>
                ))}
              </div>

              {/* Selected Agent Report Details */}
              {domainReports[selectedDomainAgent] ? (
                <div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', background: 'rgba(30, 41, 59, 0.6)', padding: '14px 18px', borderRadius: '10px', marginBottom: '16px', border: '1px solid rgba(255,255,255,0.06)' }}>
                    <div>
                      <h4 style={{ margin: 0, fontSize: '1.05rem', color: '#f8fafc' }}>{domainReports[selectedDomainAgent].name}</h4>
                      <span style={{ fontSize: '0.82rem', color: '#94a3b8' }}>{domainReports[selectedDomainAgent].role}</span>
                    </div>
                    <span className="type-pill" style={{ background: 'rgba(16, 185, 129, 0.2)', color: '#34d399', fontSize: '0.76rem', padding: '4px 10px' }}>
                      ● {domainReports[selectedDomainAgent].status}
                    </span>
                  </div>

                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
                    {/* What's Done Card */}
                    <div style={{ background: 'rgba(16, 185, 129, 0.06)', border: '1px solid rgba(16, 185, 129, 0.25)', borderRadius: '10px', padding: '16px' }}>
                      <h5 style={{ margin: '0 0 12px', fontSize: '0.9rem', color: '#34d399', display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <CheckCircle2 size={16} /> What's Done
                      </h5>
                      <ul style={{ margin: 0, paddingLeft: '18px', fontSize: '0.82rem', color: '#cbd5e1', lineHeight: '1.6' }}>
                        {domainReports[selectedDomainAgent].done?.map((d, i) => (
                          <li key={i}>{d}</li>
                        ))}
                      </ul>
                    </div>

                    {/* What's Yet To Be Done Card */}
                    <div style={{ background: 'rgba(245, 158, 11, 0.06)', border: '1px solid rgba(245, 158, 11, 0.25)', borderRadius: '10px', padding: '16px' }}>
                      <h5 style={{ margin: '0 0 12px', fontSize: '0.9rem', color: '#fbbf24', display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <Clock size={16} /> What's Yet To Be Done
                      </h5>
                      <ul style={{ margin: 0, paddingLeft: '18px', fontSize: '0.82rem', color: '#cbd5e1', lineHeight: '1.6' }}>
                        {domainReports[selectedDomainAgent].yet_to_be_done?.map((y, i) => (
                          <li key={i}>{y}</li>
                        ))}
                      </ul>
                    </div>
                  </div>
                </div>
              ) : (
                <p style={{ color: '#94a3b8', fontSize: '0.86rem', textAlign: 'center', padding: '20px' }}>Loading domain metrics from database...</p>
              )}
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
