import React, { useState, useEffect } from 'react';
import {
  Layers,
  Sparkles,
  ShieldCheck,
  Zap,
  ArrowRight,
  CheckCircle2,
  Mail,
  MessageSquare,
  FileText,
  DollarSign,
  Scale,
  Users,
  TrendingUp,
  FolderKanban,
  Play,
  Code2,
  Database,
  Lock,
  Cpu,
  Clock,
  ChevronRight,
  Copy,
  Check,
  Terminal,
  GitBranch,
  Activity
} from 'lucide-react';

const WATERFALL_STAGES = [
  {
    id: 1,
    step: 'Stage 01',
    title: 'Multi-Channel Intake',
    owner: 'Webhooks & 24/7 Poller',
    color: '#38bdf8',
    latency: '< 100ms ACK',
    input: 'Google Form submit, Gmail unread email, or Meta WhatsApp text',
    logic: 'Non-blocking FastAPI BackgroundTasks return 200 OK immediately while queuing inquiry.',
    output: 'Persistent record in MongoDB Atlas `intakes` collection'
  },
  {
    id: 2,
    step: 'Stage 02',
    title: 'EVT-03 Security Guard',
    owner: 'InboundService',
    color: '#f43f5e',
    latency: '~15ms',
    input: 'Raw client requirement string & sender email/phone',
    logic: 'Regex prompt-injection filter, 4,000-char token guard, 1-hour deduplication, and customer ID correlation.',
    output: 'Clean sanitized prompt + verified organization context'
  },
  {
    id: 3,
    step: 'Stage 03 (#1)',
    title: 'AI_CEO Strategic Triage',
    owner: 'AI_CEO Orchestrator',
    color: '#818cf8',
    latency: '~1.5s',
    input: 'Sanitized client goal & requester role',
    logic: 'LangGraph StateGraph extracts client entities and immediately dispatches ProjectAgent as #2 Architect.',
    output: 'Typed `AgentState` strategic execution plan'
  },
  {
    id: 4,
    step: 'Stage 04 (#2 CORE)',
    title: 'Hero ProjectAgent MVP',
    owner: 'ProjectAgent + ORC-02',
    color: '#38bdf8',
    latency: '~3.0s',
    input: 'Client business goal from AI_CEO',
    logic: 'Most crucial specialist agent: generates 3 User Journeys, System Architecture, Interactive Prototype Flow, P0 vs P1 Scope & 3-Milestone WBS for client agreement.',
    output: '`project_delivery_plan` (Foundation for all downstream agents)'
  },
  {
    id: 5,
    step: 'Stage 05',
    title: 'Scope & Outreach',
    owner: 'CommsAgent + ORC-02',
    color: '#c084fc',
    latency: '~2.2s',
    input: 'ProjectAgent MVP blueprint & client contact details',
    logic: 'Packages MVP modules, timeline weeks, and drafts persuasive proposal outreach matching client tone.',
    output: '`mvp_proposal` & `comms_draft` (validated by Evaluator)'
  },
  {
    id: 6,
    step: 'Stage 06',
    title: 'Commercial Math & Tax',
    owner: 'FinanceAgent + ORC-02',
    color: '#34d399',
    latency: '~2.0s',
    input: 'ProjectAgent WBS effort & infrastructure stack',
    logic: 'Applies deterministic hourly rate cards, 10% contingency, 18% GST, and 40/40/20 milestone split.',
    output: 'Itemized INR `quotation` with `grand_total > 0` check'
  },
  {
    id: 7,
    step: 'Stage 07',
    title: 'Legal, Staffing & ROI',
    owner: 'Compliance + HR + Analytics',
    color: '#22d3ee',
    latency: '~3.2s',
    input: 'Architecture blueprint, quotation & WBS tasks',
    logic: 'Enforces Indian Law SOW + IP assignment, DPDP Act 2023, role roster, and >= 55% gross profit margin.',
    output: '`project_sow`, `resource_allocation` & `project_analytics`'
  },
  {
    id: 8,
    step: 'Stage 08',
    title: 'Policy Gate & Delivery',
    owner: 'HITL / L2 CEO + PDF',
    color: '#f59e0b',
    latency: '1-Click Release',
    input: 'Unified `PROJECT_PACKAGE` in Atlas `approvals`',
    logic: 'Owner approves (L3) OR Admin clicks Delegate to AI CEO (`policy.yaml` L2: margin >= 50% & valid SOW).',
    output: 'Branded ReportLab Proposal PDF + Live Gmail Dispatch to Client'
  }
];

const AGENT_SHOWCASE = [
  {
    id: 'AI_CEO',
    name: '#1 AI CEO',
    badge: 'STRATEGIC COMMANDER',
    color: '#818cf8',
    icon: Sparkles,
    summary: 'Primary orchestrator: triages raw client requirements, extracts entities, routes directly to Hero ProjectAgent (#2), and handles L2 delegated approvals.',
    guarantee: 'Zero bottleneck 24/7 routing'
  },
  {
    id: 'ProjectAgent',
    name: '#2 Hero ProjectAgent',
    badge: 'MOST CRUCIAL AFTER CEO',
    color: '#38bdf8',
    icon: FolderKanban,
    highlight: true,
    summary: 'Runs immediately after AI CEO: turns raw Gmail/WhatsApp requirements into 3 User Journeys, System Architecture, Prototype Flow, P0 vs P1 Scope & Sprint Plan so the client agrees to build the real product.',
    guarantee: 'Client agrees to MVP before dev starts'
  },
  {
    id: 'CommsAgent',
    name: '#3 Comms Agent',
    badge: 'PROPOSAL & OUTREACH',
    color: '#c084fc',
    icon: Mail,
    summary: 'Packages ProjectAgent’s MVP architecture and clarifying questions into tailored, executive-ready client emails.',
    guarantee: 'ORC-02 validated email bodies'
  },
  {
    id: 'FinanceAgent',
    name: '#4 Finance Agent',
    badge: '18% GST ENGINE',
    color: '#34d399',
    icon: DollarSign,
    summary: 'Prices ProjectAgent’s MVP scope using deterministic hourly rate cards, 10% contingency buffers, 18% GST, and 40/40/20 billing milestones.',
    guarantee: 'Zero hallucinated pricing'
  },
  {
    id: 'ComplianceAgent',
    name: '#5 Compliance Agent',
    badge: 'LEGAL & MCA GUARD',
    color: '#22d3ee',
    icon: Scale,
    summary: 'Generates Indian Law SOWs, IP ownership transfers, 3-year mutual NDAs, DPDP Act 2023 checks & exact MCA deadlines.',
    guarantee: 'Mandatory IP clause enforced'
  },
  {
    id: 'HRAgent',
    name: '#6 HR Agent',
    badge: 'TALENT ROSTER',
    color: '#f472b6',
    icon: Users,
    summary: 'Maps AI Architects, Fullstack Engineers, UI/UX & DevOps specialists directly to ProjectAgent’s WBS tasks and sprint hours.',
    guarantee: 'Verified sprint capacity'
  },
  {
    id: 'AnalyticsAgent',
    name: '#7 Analytics Agent',
    badge: 'MARGIN GUARD',
    color: '#fbbf24',
    icon: TrendingUp,
    summary: 'Calculates direct delivery wage costs vs quoted revenue to enforce >= 55% gross profit margins on every deal.',
    guarantee: '57.8% avg verified margin'
  }
];

const MERMAID_SNIPPETS = {
  architecture: `flowchart TD
    Inbound["Google Form | Gmail Poller | WhatsApp"] --> Guard["EVT-03 Injection Guard + Atlas Dedup"]
    Guard --> CEO["#1 AI_CEO Strategic Commander"]
    CEO --> PRJ["#2 Hero ProjectAgent (User Journeys, Architecture & MVP Blueprint)"]
    PRJ --> Comms["#3 CommsAgent"] --> Fin["#4 FinanceAgent (18% GST)"]
    Fin --> Comp["#5 ComplianceAgent (SOW & IP)"] --> HR["#6 HRAgent"] --> Anl["#7 AnalyticsAgent (>=55%)"]
    Anl --> Gate{"policy.yaml (L2 CEO / L3 Owner)"}
    Gate -->|Approved| Out["ReportLab PDF Proposal + Live Gmail"]`,
  sequence: `sequenceDiagram
    actor Client
    participant Webhook as FastAPI (<100ms ACK)
    participant CEO as #1 AI_CEO
    participant PRJ as #2 Hero ProjectAgent
    participant Chain as Comms/Fin/Comp/HR/Anl
    participant Gate as HITL / L2 CEO
    Client->>Webhook: Send Requirement (Gmail / WhatsApp / Form)
    Webhook-->>Client: 200 ACCEPTED
    Webhook->>CEO: Triage & Sanitize (EVT-03)
    CEO->>PRJ: Build Interactive MVP Blueprint FIRST
    PRJ-->>Chain: Pass User Journeys, Architecture & WBS
    Chain->>Gate: Stage Complete PROJECT_PACKAGE in Atlas
    Gate-->>Client: Send MVP Proposal + Branded PDF for Client Sign-off`,
  waterfall: `flowchart LR
    S1["1. Capture & EVT-03"] --> S2["2. #1 AI_CEO Triage"] --> S3["3. #2 Hero ProjectAgent MVP"]
    S3 --> S4["4. Comms & 18% GST"] --> S5["5. SOW & DPDP"]
    S5 --> S6["6. Staffing & 57% Margin"] --> S7["7. L2/L3 Gate"] --> S8["8. Client Agrees & PDF"]`
};

const DEMO_SIMULATION_STEPS = [
  { label: 'Inbound Webhook Received (< 82ms)', detail: 'Source: Gmail / WhatsApp / Form • Client: QuickCart Retail', pct: 12 },
  { label: 'EVT-03 Sanitizer & #1 AI_CEO Triage', detail: '0 threats • Routed immediately to #2 Hero ProjectAgent', pct: 28 },
  { label: '#2 Hero ProjectAgent Building MVP Blueprint', detail: 'Architected 3 User Journeys, Tech Stack, P0 vs P1 & 3-Milestone WBS', pct: 52 },
  { label: 'Comms, Finance (18% GST) & Legal SOW', detail: 'Quote: ₹3,54,000 (40/40/20) • Indian Law SOW + DPDP Act locked', pct: 74 },
  { label: 'HR Staffing & Analytics Margin Verified', detail: '4 Specialists allocated • Verified Gross Margin: 57.8% (PASS)', pct: 90 },
  { label: 'Ready for Client "Agree to Build" & PDF', detail: 'Staged in Atlas HITL • Branded Proposal PDF & Gmail dispatch ready', pct: 100 }
];

export default function LandingPage({ onLaunchPortal, isAuthenticated }) {
  const [selectedStage, setSelectedStage] = useState(WATERFALL_STAGES[3]); // Stage 04 (#2 Core Hero ProjectAgent)
  const [spotlightTab, setSpotlightTab] = useState('journeys'); // 'journeys' | 'architecture' | 'milestones'
  const [diagramTab, setDiagramTab] = useState('architecture'); // 'architecture' | 'sequence' | 'waterfall'
  const [showMermaidCode, setShowMermaidCode] = useState(false);
  const [copiedMermaid, setCopiedMermaid] = useState(false);
  const [simStepIdx, setSimStepIdx] = useState(0);
  const [simRunning, setSimRunning] = useState(true);

  useEffect(() => {
    if (!simRunning) return;
    const timer = setInterval(() => {
      setSimStepIdx((prev) => (prev + 1) % DEMO_SIMULATION_STEPS.length);
    }, 2400);
    return () => clearInterval(timer);
  }, [simRunning]);

  const handleCopyMermaid = () => {
    navigator.clipboard.writeText(MERMAID_SNIPPETS[diagramTab]);
    setCopiedMermaid(true);
    setTimeout(() => setCopiedMermaid(false), 2000);
  };

  const activeSim = DEMO_SIMULATION_STEPS[simStepIdx];

  return (
    <div className="landing-wrapper">
      {/* Ambient Brand Glow Orbs matching Condigence Logo */}
      <div className="landing-orb orb-indigo" />
      <div className="landing-orb orb-emerald" />
      <div className="landing-orb orb-cyan" />

      {/* Top Glassmorphic Navbar */}
      <nav className="landing-nav">
        <div className="landing-nav-inner">
          <div className="landing-brand">
            <div className="condigence-prism-logo">
              <Layers size={22} color="#ffffff" />
            </div>
            <div>
              <div className="landing-brand-title">Condigence <span className="landing-llp-tag">LLP</span></div>
              <div className="landing-brand-sub">Autonomous AI Operations v2.0</div>
            </div>
          </div>

          <div className="landing-nav-links">
            <a href="#project-agent">Hero ProjectAgent</a>
            <a href="#waterfall">Waterfall Flow</a>
            <a href="#diagrams">Mermaid &amp; Architecture</a>
            <a href="#agents">7-Agent Fleet</a>
          </div>

          <div className="landing-nav-actions">
            <button className="btn-ghost-nav" onClick={() => { setSimStepIdx(0); setSimRunning(true); document.getElementById('live-sim')?.scrollIntoView({ behavior: 'smooth' }); }}>
              <Play size={14} /> Live Demo
            </button>
            <button className="btn-hero-primary" onClick={onLaunchPortal}>
              <span>{isAuthenticated ? 'Return to War Room' : 'Launch Operations Portal'}</span>
              <ArrowRight size={16} />
            </button>
          </div>
        </div>
      </nav>

      {/* HERO SECTION */}
      <header className="landing-hero">
        <div className="landing-hero-left">
          <div className="hero-pill">
            <span className="telemetry-dot" />
            <span>#1 AI_CEO + #2 HERO PROJECT AGENT ARCHITECTURE</span>
          </div>

          <h1 className="hero-headline">
            Turn Any Client Message Into a{' '}
            <span className="hero-gradient-text">Client-Ready MVP Blueprint, Quote &amp; SOW</span>{' '}
            in 60 Seconds.
          </h1>

          <p className="hero-subtext">
            Built around our two core pillars: <strong>#1 AI_CEO</strong> orchestrates strategy while{' '}
            <strong>#2 Hero ProjectAgent</strong> immediately architects the client’s MVP (User Journeys,
            System Architecture, Prototype Flow &amp; Milestones) from Gmail, WhatsApp, or Google Forms —
            then Finance, Compliance, HR, and Analytics complete the deal package.
          </p>

          <div className="hero-cta-row">
            <button className="btn-hero-primary large" onClick={onLaunchPortal}>
              <Zap size={18} />
              <span>{isAuthenticated ? 'Open Operations War Room' : 'Sign In to Operations Portal'}</span>
              <ArrowRight size={18} />
            </button>
            <a href="#project-agent" className="btn-hero-secondary large">
              <FolderKanban size={18} />
              <span>See Hero ProjectAgent Live</span>
            </a>
          </div>

          <div className="hero-kpi-strip">
            <div className="kpi-chip">
              <strong>#1 + #2 Core</strong>
              <span>AI CEO &rarr; ProjectAgent</span>
            </div>
            <div className="kpi-chip">
              <strong>&lt; 100ms</strong>
              <span>Webhook Intake ACK</span>
            </div>
            <div className="kpi-chip">
              <strong>57.8%</strong>
              <span>Verified Margin Floor</span>
            </div>
            <div className="kpi-chip">
              <strong>24/7</strong>
              <span>Atlas DB &amp; Poller</span>
            </div>
          </div>
        </div>

        {/* Right Hero: Live Animated Execution Simulator */}
        <div className="landing-hero-right" id="live-sim">
          <div className="sim-terminal-card">
            <div className="sim-terminal-header">
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Terminal size={15} color="#38bdf8" />
                <span>LIVE PIPELINE TELEMETRY SIMULATOR</span>
              </div>
              <button
                className="sim-toggle-btn"
                onClick={() => setSimRunning(!simRunning)}
              >
                {simRunning ? 'Pause' : 'Resume'}
              </button>
            </div>

            <div className="sim-prompt-box">
              <div className="sim-prompt-label">INBOUND CLIENT REQUIREMENT (GMAIL / WHATSAPP / GOOGLE FORM)</div>
              <div className="sim-prompt-text">
                “Hi Condigence, we need an AI WhatsApp Customer Support &amp; Shopify Order Tracking Bot with live human escalation. Target launch in 3 weeks.”
              </div>
            </div>

            <div className="sim-progress-wrap">
              <div className="sim-progress-meta">
                <span style={{ color: '#38bdf8', fontWeight: 600 }}>{activeSim.label}</span>
                <span style={{ color: '#34d399', fontWeight: 700 }}>{activeSim.pct}%</span>
              </div>
              <div className="sim-progress-track">
                <div className="sim-progress-fill" style={{ width: `${activeSim.pct}%` }} />
              </div>
              <div className="sim-step-detail">{activeSim.detail}</div>
            </div>

            <div className="sim-steps-list">
              {DEMO_SIMULATION_STEPS.map((st, idx) => {
                const done = idx < simStepIdx || activeSim.pct === 100;
                const current = idx === simStepIdx && activeSim.pct < 100;
                return (
                  <div
                    key={idx}
                    onClick={() => { setSimRunning(false); setSimStepIdx(idx); }}
                    className={`sim-step-row ${done ? 'done' : ''} ${current ? 'current' : ''}`}
                  >
                    <div className="sim-step-dot">
                      {done ? <CheckCircle2 size={14} color="#34d399" /> : <Activity size={13} color={current ? '#818cf8' : '#64748b'} />}
                    </div>
                    <div className="sim-step-content">
                      <span className="sim-step-title">{st.label}</span>
                    </div>
                  </div>
                );
              })}
            </div>

            <div className="sim-output-preview">
              <div className="sim-output-badge">PROJECT AGENT + FLEET OUTPUT FOR CLIENT</div>
              <div className="sim-output-grid">
                <div><span>MVP Blueprint</span><strong>3 User Journeys</strong></div>
                <div><span>Quotation</span><strong>₹3,54,000 (18% GST)</strong></div>
                <div><span>Gross Margin</span><strong style={{ color: '#34d399' }}>57.8% Verified</strong></div>
                <div><span>Client Action</span><strong style={{ color: '#38bdf8' }}>Agree to Build + PDF</strong></div>
              </div>
            </div>
          </div>
        </div>
      </header>

      {/* DEDICATED SPOTLIGHT: WHY PROJECT AGENT IS #2 MOST CRUCIAL AGENT AFTER AI CEO */}
      <section className="landing-section" id="project-agent">
        <div className="spotlight-card">
          <div className="spotlight-grid">
            <div>
              <div className="spotlight-pill">
                <FolderKanban size={15} />
                <span>CO-PILOT CORE • #2 MOST CRUCIAL AGENT AFTER AI_CEO</span>
              </div>
              <h2 style={{ fontFamily: 'var(--font-heading)', fontSize: '1.95rem', marginBottom: '12px', lineHeight: 1.2 }}>
                Meet <span style={{ color: '#38bdf8' }}>Hero ProjectAgent</span>: Why Clients Say “Yes” Before Coding Begins
              </h2>
              <p style={{ color: '#94a3b8', fontSize: '0.94rem', lineHeight: 1.65 }}>
                Once <strong>#1 AI_CEO</strong> captures requirements from Gmail, WhatsApp, or Google Forms,{' '}
                <strong style={{ color: '#e2e8f0' }}>ProjectAgent runs immediately as Specialist #2</strong>. Instead of sending
                clients a dry price sheet, ProjectAgent creates the actual MVP Solution Blueprint so the client sees their product come alive and agrees to build the real system.
              </p>

              <div className="spotlight-list">
                <div className="spotlight-item">
                  <CheckCircle2 size={18} color="#38bdf8" style={{ flexShrink: 0, marginTop: '2px' }} />
                  <span><strong>Translates Raw Ideas into 3 Real User Journeys:</strong> Shows the client step-by-step how their end-users will actually interact with the product.</span>
                </div>
                <div className="spotlight-item">
                  <CheckCircle2 size={18} color="#38bdf8" style={{ flexShrink: 0, marginTop: '2px' }} />
                  <span><strong>Senior-Grade Architecture &amp; P0 vs P1 Boundary:</strong> Locks Phase 1 MVP modules for 3–4 week delivery while cleanly isolating Phase 2 upgrades.</span>
                </div>
                <div className="spotlight-item">
                  <CheckCircle2 size={18} color="#38bdf8" style={{ flexShrink: 0, marginTop: '2px' }} />
                  <span><strong>Drives Finance, Legal &amp; HR Downstream:</strong> Finance prices ProjectAgent’s WBS, Compliance protects its IP, and HR staffs engineers directly against its sprints.</span>
                </div>
              </div>

              <button className="btn-hero-primary" onClick={onLaunchPortal}>
                <FolderKanban size={16} />
                <span>Inspect ProjectAgent Live in Portal</span>
                <ArrowRight size={16} />
              </button>
            </div>

            {/* Right Column: Live Interactive ProjectAgent Blueprint Preview */}
            <div className="spotlight-preview-box">
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
                <span style={{ fontSize: '0.72rem', fontWeight: 700, color: '#38bdf8', letterSpacing: '0.06em' }}>
                  SAMPLE PROJECT AGENT OUTPUT (JSON &rarr; CLIENT BLUEPRINT)
                </span>
                <span style={{ fontSize: '0.7rem', background: 'rgba(16,185,129,0.18)', color: '#34d399', padding: '3px 8px', borderRadius: '6px', fontWeight: 700 }}>
                  ORC-02 VERIFIED
                </span>
              </div>

              <div className="spotlight-tabs">
                <button className={spotlightTab === 'journeys' ? 'active' : ''} onClick={() => setSpotlightTab('journeys')}>
                  3 User Journeys
                </button>
                <button className={spotlightTab === 'architecture' ? 'active' : ''} onClick={() => setSpotlightTab('architecture')}>
                  System Architecture
                </button>
                <button className={spotlightTab === 'milestones' ? 'active' : ''} onClick={() => setSpotlightTab('milestones')}>
                  3-Milestone Sprints
                </button>
              </div>

              {spotlightTab === 'journeys' && (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                  {[
                    { title: 'Flow 1: Instant WhatsApp Order Tracking', trigger: 'Customer texts "Where is my order?"', out: 'AI queries Shopify API & replies with live Delhivery link in < 4s' },
                    { title: 'Flow 2: Sentiment-Based Human Handover', trigger: 'Refund frustration detected in chat', out: 'Alerts live human support manager with full chat summary' },
                    { title: 'Flow 3: Owner Ops & ROI Visibility', trigger: 'Client opens Condigence Portal', out: 'Views live resolution telemetry, sprint progress & invoices' }
                  ].map((f, i) => (
                    <div key={i} style={{ background: 'rgba(30, 41, 59, 0.55)', padding: '10px 12px', borderRadius: '9px', border: '1px solid rgba(255,255,255,0.06)' }}>
                      <div style={{ fontSize: '0.82rem', fontWeight: 700, color: '#f8fafc', marginBottom: '3px' }}>{f.title}</div>
                      <div style={{ fontSize: '0.74rem', color: '#94a3b8' }}><i>Trigger:</i> {f.trigger}</div>
                      <div style={{ fontSize: '0.75rem', color: '#34d399', marginTop: '3px' }}><i>Outcome:</i> {f.out}</div>
                    </div>
                  ))}
                </div>
              )}

              {spotlightTab === 'architecture' && (
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px', fontSize: '0.78rem' }}>
                  <div style={{ background: 'rgba(30,41,59,0.55)', padding: '10px', borderRadius: '8px' }}><strong style={{ color: '#7dd3fc', display: 'block' }}>Frontend / Channel</strong>React + Meta WhatsApp Cloud</div>
                  <div style={{ background: 'rgba(30,41,59,0.55)', padding: '10px', borderRadius: '8px' }}><strong style={{ color: '#7dd3fc', display: 'block' }}>Backend &amp; Mesh</strong>FastAPI + LangGraph StateGraph</div>
                  <div style={{ background: 'rgba(30,41,59,0.55)', padding: '10px', borderRadius: '8px' }}><strong style={{ color: '#7dd3fc', display: 'block' }}>Cloud Persistence</strong>MongoDB Atlas + Redis Cache</div>
                  <div style={{ background: 'rgba(30,41,59,0.55)', padding: '10px', borderRadius: '8px' }}><strong style={{ color: '#7dd3fc', display: 'block' }}>Security &amp; Law</strong>JWT RBAC, EVT-03, DPDP Act 2023</div>
                </div>
              )}

              {spotlightTab === 'milestones' && (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', fontSize: '0.78rem' }}>
                  {[
                    { m: 'Milestone 1: Cloud Setup & Webhook Sandbox', split: '40%', acc: 'Authenticated staging API ping & Atlas schema ready' },
                    { m: 'Milestone 2: Core AI Engine & Interactive Beta', split: '40%', acc: 'Client tests all 3 User Journeys live in staging' },
                    { m: 'Milestone 3: Security Audit, UAT & Go-Live', split: '20%', acc: 'Zero critical bugs, signed UAT & production launch' }
                  ].map((ms, i) => (
                    <div key={i} style={{ background: 'rgba(30,41,59,0.55)', padding: '10px 12px', borderRadius: '8px', display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '10px' }}>
                      <div>
                        <strong style={{ color: '#f8fafc', display: 'block' }}>{ms.m}</strong>
                        <span style={{ color: '#94a3b8', fontSize: '0.73rem' }}>Acceptance: {ms.acc}</span>
                      </div>
                      <span style={{ color: '#34d399', fontWeight: 700, fontSize: '0.86rem' }}>{ms.split}</span>
                    </div>
                  ))}
                </div>
              )}

              <div style={{ marginTop: '14px', padding: '10px 12px', background: 'rgba(56, 189, 248, 0.1)', border: '1px dashed rgba(56, 189, 248, 0.4)', borderRadius: '9px', display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '10px' }}>
                <span style={{ fontSize: '0.76rem', color: '#e2e8f0' }}>Client CTA included in Proposal &amp; PDF:</span>
                <strong style={{ fontSize: '0.76rem', color: '#38bdf8' }}>“Agree to Build &amp; Kickoff” &rarr;</strong>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* SECTION 1: INTERACTIVE WATERFALL PIPELINE */}
      <section className="landing-section" id="waterfall">
        <div className="section-heading-center">
          <span className="section-eyebrow">HOW THIS SYSTEM WORKS</span>
          <h2>Deterministic 8-Stage Execution Waterfall</h2>
          <p>
            Unlike brittle single-prompt chatbots that invent numbers, Condigence runs an ordered engineering waterfall led by{' '}
            <strong>#1 AI_CEO</strong> and <strong>#2 Hero ProjectAgent</strong>. Click any stage below to inspect contracts.
          </p>
        </div>

        <div className="waterfall-track-container">
          <div className="waterfall-beam" />
          <div className="waterfall-nodes-row">
            {WATERFALL_STAGES.map((stage) => {
              const isSelected = selectedStage.id === stage.id;
              return (
                <button
                  key={stage.id}
                  onClick={() => setSelectedStage(stage)}
                  className={`waterfall-node-btn ${isSelected ? 'selected' : ''}`}
                  style={{ '--stage-color': stage.color }}
                >
                  <span className="wf-step-num">{stage.step}</span>
                  <strong className="wf-step-title">{stage.title}</strong>
                  <span className="wf-step-owner">{stage.owner}</span>
                  <span className="wf-step-latency">{stage.latency}</span>
                </button>
              );
            })}
          </div>
        </div>

        {/* Selected Stage Deep-Dive Card */}
        <div className="waterfall-inspector-card" style={{ borderColor: `${selectedStage.color}55` }}>
          <div className="wf-inspector-head">
            <div>
              <span className="wf-inspector-pill" style={{ background: `${selectedStage.color}22`, color: selectedStage.color }}>
                {selectedStage.step} • {selectedStage.owner}
              </span>
              <h3>{selectedStage.title}</h3>
            </div>
            <span className="wf-latency-badge">{selectedStage.latency}</span>
          </div>
          <div className="wf-inspector-grid">
            <div className="wf-detail-box">
              <div className="wf-detail-label">1. INPUT CONTRACT</div>
              <p>{selectedStage.input}</p>
            </div>
            <div className="wf-detail-box">
              <div className="wf-detail-label">2. DETERMINISTIC LOGIC &amp; GUARDRAILS</div>
              <p>{selectedStage.logic}</p>
            </div>
            <div className="wf-detail-box">
              <div className="wf-detail-label">3. VERIFIED ARTIFACT PRODUCED</div>
              <p style={{ color: '#34d399', fontWeight: 500 }}>{selectedStage.output}</p>
            </div>
          </div>
        </div>
      </section>

      {/* SECTION 2: INTERACTIVE ARCHITECTURE & MERMAID DIAGRAMS */}
      <section className="landing-section" id="diagrams">
        <div className="section-heading-center">
          <span className="section-eyebrow">SYSTEM ARCHITECTURE &amp; MERMAID BLUEPRINTS</span>
          <h2>Interactive Visual Architecture &amp; Sequence Flows</h2>
          <p>
            Inspect the live multi-agent topology (AI CEO &rarr; ProjectAgent &rarr; Fleet), execution sequence, and waterfall maturity — with exportable Mermaid specs.
          </p>
        </div>

        <div className="diagram-studio-card">
          <div className="diagram-toolbar">
            <div className="diagram-tabs">
              <button className={diagramTab === 'architecture' ? 'active' : ''} onClick={() => setDiagramTab('architecture')}>
                System Architecture Diagram
              </button>
              <button className={diagramTab === 'sequence' ? 'active' : ''} onClick={() => setDiagramTab('sequence')}>
                Execution Sequence (Swimlanes)
              </button>
              <button className={diagramTab === 'waterfall' ? 'active' : ''} onClick={() => setDiagramTab('waterfall')}>
                Delivery &amp; Phase Waterfall
              </button>
            </div>
            <div className="diagram-actions">
              <button className="btn-small-outline" onClick={() => setShowMermaidCode(!showMermaidCode)}>
                <Code2 size={14} /> {showMermaidCode ? 'Show Visual Diagram' : 'View Mermaid Source'}
              </button>
              <button className="btn-small-outline" onClick={handleCopyMermaid}>
                {copiedMermaid ? <Check size={14} color="#34d399" /> : <Copy size={14} />}
                {copiedMermaid ? 'Copied!' : 'Copy Mermaid'}
              </button>
            </div>
          </div>

          {showMermaidCode ? (
            <pre className="mermaid-code-viewer">
              {MERMAID_SNIPPETS[diagramTab]}
            </pre>
          ) : (
            <div className="diagram-visual-canvas">
              {diagramTab === 'architecture' && (
                <div className="arch-diagram-grid">
                  <div className="arch-column">
                    <div className="arch-col-title">1. Inbound Channels</div>
                    <div className="arch-box cyan"><FileText size={15} /> Google Form Webhook</div>
                    <div className="arch-box cyan"><Mail size={15} /> Gmail 24/7 Auto-Poller</div>
                    <div className="arch-box cyan"><MessageSquare size={15} /> Meta WhatsApp Webhook</div>
                    <div className="arch-box cyan"><Cpu size={15} /> War Room / Claude MCP</div>
                  </div>
                  <div className="arch-arrow"><ChevronRight size={22} /></div>
                  <div className="arch-column">
                    <div className="arch-col-title">2. Security &amp; State</div>
                    <div className="arch-box rose"><Lock size={15} /> EVT-03 Injection Guard</div>
                    <div className="arch-box rose"><ShieldCheck size={15} /> 1-Hr Deduplication</div>
                    <div className="arch-box emerald"><Database size={15} /> MongoDB Atlas Persist</div>
                  </div>
                  <div className="arch-arrow"><ChevronRight size={22} /></div>
                  <div className="arch-column wide">
                    <div className="arch-col-title">3. LangGraph 7-Agent Mesh + ORC-02</div>
                    <div className="arch-mesh-flow">
                      <span className="mesh-chip indigo">#1 AI_CEO</span>
                      <ChevronRight size={14} />
                      <span className="mesh-chip sky">#2 Hero ProjectAgent (MVP)</span>
                      <ChevronRight size={14} />
                      <span className="mesh-chip purple">CommsAgent</span>
                      <ChevronRight size={14} />
                      <span className="mesh-chip emerald">Finance (18% GST)</span>
                      <ChevronRight size={14} />
                      <span className="mesh-chip cyan">Compliance (SOW)</span>
                      <ChevronRight size={14} />
                      <span className="mesh-chip pink">HR Roster</span>
                      <ChevronRight size={14} />
                      <span className="mesh-chip amber">Analytics (57%)</span>
                    </div>
                  </div>
                  <div className="arch-arrow"><ChevronRight size={22} /></div>
                  <div className="arch-column">
                    <div className="arch-col-title">4. Governance &amp; Release</div>
                    <div className="arch-box amber"><ShieldCheck size={15} /> policy.yaml (L2/L3 Gate)</div>
                    <div className="arch-box emerald"><FileText size={15} /> ReportLab Proposal PDF</div>
                    <div className="arch-box indigo"><Mail size={15} /> Live Gmail Dispatch</div>
                  </div>
                </div>
              )}

              {diagramTab === 'sequence' && (
                <div className="seq-diagram-wrap">
                  {[
                    { step: '01', from: 'Client', to: 'FastAPI Webhook', msg: 'Submits requirement via Form / Gmail / WhatsApp', badge: '< 100ms 200 OK', color: '#38bdf8' },
                    { step: '02', from: 'InboundService', to: '#1 AI_CEO', msg: 'Runs EVT-03 sanitizer, 1h deduplication & extracts entities', badge: 'Atlas Persisted', color: '#f43f5e' },
                    { step: '03', from: '#1 AI_CEO', to: '#2 Hero ProjectAgent', msg: 'Invokes ProjectAgent FIRST to architect 3 User Journeys, Tech Stack, P0/P1 & WBS', badge: 'Core MVP Agent', color: '#38bdf8' },
                    { step: '04', from: 'ProjectAgent', to: 'Fleet + ORC-02', msg: 'Feeds MVP blueprint to Comms, Finance (18% GST), Compliance (SOW), HR & Analytics', badge: 'Auto-Retry Gate', color: '#34d399' },
                    { step: '05', from: 'Admin / Owner', to: 'policy.yaml Gate', msg: 'Owner approves directly OR Admin clicks "Delegate to AI CEO" (L2 policy check)', badge: 'Zero Stalls', color: '#f59e0b' },
                    { step: '06', from: 'Delivery Engine', to: 'Client Inbox', msg: 'Streams branded Proposal PDF & sends MVP Blueprint + Agree CTA via Gmail', badge: 'Deal Ready', color: '#818cf8' }
                  ].map((row) => (
                    <div key={row.step} className="seq-row">
                      <span className="seq-num" style={{ background: `${row.color}22`, color: row.color }}>{row.step}</span>
                      <span className="seq-actors"><strong>{row.from}</strong> <ArrowRight size={13} /> <strong>{row.to}</strong></span>
                      <span className="seq-msg">{row.msg}</span>
                      <span className="seq-badge" style={{ borderColor: `${row.color}55`, color: row.color }}>{row.badge}</span>
                    </div>
                  ))}
                </div>
              )}

              {diagramTab === 'waterfall' && (
                <div className="phase-waterfall-grid">
                  {[
                    { phase: 'Phase 0: Security & Persistence', pct: 95, color: '#10b981', desc: 'Bcrypt-12, 24h JWT + rotating refresh, Atlas Users/Intakes/Tasks/Approvals/Tokens' },
                    { phase: 'Phase 1: Autonomy & Inbound Triggers', pct: 80, color: '#6366f1', desc: 'Google Forms webhook, 24/7 Gmail poller, WhatsApp webhook, policy.yaml L2, ORC-02 retry' },
                    { phase: 'Phase 2: Hero ProjectAgent & PDF Delivery', pct: 70, color: '#38bdf8', desc: 'ProjectAgent #2 MVP Blueprints, ReportLab Proposal PDF Export, Live Domain Reports' },
                    { phase: 'Phase 3: Full 12-Agent Expansion', pct: 30, color: '#f59e0b', desc: '7 Core Agents Live; Sales, Marketing, Support, Legal MSA & EngOps on roadmap' },
                    { phase: 'Phase 4: Customer SaaS Portal', pct: 25, color: '#a855f7', desc: 'Multi-tenant IDOR Customer Portal live; self-serve billing upcoming' }
                  ].map((p, idx) => (
                    <div key={idx} className="phase-wf-item">
                      <div className="phase-wf-top">
                        <strong>{p.phase}</strong>
                        <span style={{ color: p.color, fontWeight: 700 }}>{p.pct}%</span>
                      </div>
                      <div className="phase-wf-bar">
                        <div className="phase-wf-fill" style={{ width: `${p.pct}%`, background: p.color }} />
                      </div>
                      <p>{p.desc}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      </section>

      {/* SECTION 3: MEET THE 7-AGENT FLEET */}
      <section className="landing-section" id="agents">
        <div className="section-heading-center">
          <span className="section-eyebrow">SPECIALIZED VIRTUAL WORKFORCE</span>
          <h2>Meet the 7-Agent Autonomous Fleet</h2>
          <p>
            Every agent maintains an isolated Domain Report (<strong>What’s Done vs What’s Yet To Be Done</strong>) inside the Operations Portal.
          </p>
        </div>

        <div className="fleet-showcase-grid">
          {AGENT_SHOWCASE.map((ag) => {
            const Icon = ag.icon;
            return (
              <div key={ag.id} className={`fleet-showcase-card ${ag.highlight ? 'featured' : ''}`} style={{ '--card-color': ag.color }}>
                <div className="fleet-card-top">
                  <div className="fleet-card-icon" style={{ background: `${ag.color}20`, color: ag.color }}>
                    <Icon size={22} />
                  </div>
                  <span className="fleet-card-badge" style={{ background: `${ag.color}20`, color: ag.color }}>
                    {ag.badge}
                  </span>
                </div>
                <h3>{ag.name}</h3>
                <p>{ag.summary}</p>
                <div className="fleet-card-footer">
                  <CheckCircle2 size={14} color="#34d399" />
                  <span>{ag.guarantee}</span>
                </div>
              </div>
            );
          })}
        </div>
      </section>

      {/* SECTION 4: SECURITY, GOVERNANCE & CONVENIENCE */}
      <section className="landing-section" id="governance">
        <div className="section-heading-center">
          <span className="section-eyebrow">ENTERPRISE TRUST &amp; GOVERNANCE</span>
          <h2>Engineered for Zero-Trust Security &amp; Non-Stop Flow</h2>
        </div>

        <div className="trust-bento-grid">
          <div className="trust-card">
            <Lock size={22} color="#f43f5e" />
            <h4>EVT-03 Injection Defense</h4>
            <p>Neutralizes malicious prompt-injection instructions from external emails/forms and enforces 1-hour duplicate blocking.</p>
          </div>
          <div className="trust-card">
            <ShieldCheck size={22} color="#6366f1" />
            <h4>policy.yaml Graded Autonomy</h4>
            <p>L0–L3 policy matrix lets Admins delegate safe packages (&gt;=50% margin) to AI CEO while locking payroll &amp; statutory filings to Owner.</p>
          </div>
          <div className="trust-card">
            <Clock size={22} color="#34d399" />
            <h4>24/7 Watchdog &amp; Atlas Persist</h4>
            <p>Tasks, approval tickets, OAuth tokens, and audit trails persist in MongoDB Atlas with a 120s automated Gmail polling scheduler.</p>
          </div>
          <div className="trust-card">
            <FileText size={22} color="#38bdf8" />
            <h4>Senior-Grade Client PDFs</h4>
            <p>1-click branded multi-page PDF generation including User Journeys, Architecture, 18% GST Quote, Legal SOW &amp; Signature Block.</p>
          </div>
        </div>
      </section>

      {/* BOTTOM CONVERSION CTA */}
      <section className="landing-bottom-cta">
        <div className="bottom-cta-box">
          <h2>Ready to Run Autonomous Operations?</h2>
          <p>Enter the Condigence War Room to test directives, inspect Hero ProjectAgent blueprints, check Agent Domain Reports, or download Proposal PDFs.</p>
          <button className="btn-hero-primary large" onClick={onLaunchPortal}>
            <span>{isAuthenticated ? 'Go Back to Dashboard' : 'Enter Operations Portal'}</span>
            <ArrowRight size={18} />
          </button>
        </div>
      </section>

      <footer className="landing-footer">
        <span>© 2026 Condigence LLP — AI Agentic Operations System</span>
        <span>Built with FastAPI • LangGraph • MongoDB Atlas • React</span>
      </footer>
    </div>
  );
}
