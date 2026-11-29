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
    step: 'Stage 03',
    title: 'Strategic Triage',
    owner: 'AI_CEO Orchestrator',
    color: '#818cf8',
    latency: '~1.5s',
    input: 'Sanitized client goal & requester role',
    logic: 'LangGraph StateGraph extracts client entities and locks deterministic 6-worker execution chain.',
    output: 'Typed `AgentState` strategic execution plan'
  },
  {
    id: 4,
    step: 'Stage 04',
    title: 'MVP Scoping & Comms',
    owner: 'CommsAgent + ORC-02',
    color: '#c084fc',
    latency: '~2.5s',
    input: 'Extracted client entities & business problem',
    logic: 'Decomposes P0 feature modules, effort days, timeline weeks, and drafts tailored client outreach email.',
    output: '`mvp_proposal` & `comms_draft` (validated by Evaluator)'
  },
  {
    id: 5,
    step: 'Stage 05',
    title: 'Commercial Math & Tax',
    owner: 'FinanceAgent + ORC-02',
    color: '#34d399',
    latency: '~2.0s',
    input: 'P0 effort days & infrastructure requirements',
    logic: 'Applies deterministic hourly rate cards, 10% contingency, 18% GST, and 40/40/20 milestone split.',
    output: 'Itemized INR `quotation` with `grand_total > 0` check'
  },
  {
    id: 6,
    step: 'Stage 06',
    title: 'Legal, Staffing & ROI',
    owner: 'Compliance + HR + Analytics',
    color: '#22d3ee',
    latency: '~3.5s',
    input: 'Scope, quotation revenue & sprint hours',
    logic: 'Enforces Indian Law SOW + IP assignment, DPDP Act 2023, developer roster, and >= 55% gross margin.',
    output: '`project_sow`, `resource_allocation` & `project_analytics`'
  },
  {
    id: 7,
    step: 'Stage 07',
    title: 'Hero MVP Blueprint',
    owner: 'Hero ProjectAgent',
    color: '#0ea5e9',
    latency: '~3.0s',
    input: 'Validated scope, pricing, legal & team roster',
    logic: 'Architects 3 User Journeys, System Architecture stack, Prototype flow, P0/P1 boundaries & 3-Milestone WBS.',
    output: 'Client-closing `project_delivery_plan` & Notion WBS'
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
    output: 'Branded ReportLab Proposal PDF + Live Gmail Dispatch'
  }
];

const AGENT_SHOWCASE = [
  {
    id: 'AI_CEO',
    name: 'AI CEO',
    badge: 'STRATEGIC ROUTER',
    color: '#818cf8',
    icon: Sparkles,
    summary: 'Decomposes incoming leads into deterministic workflows and authorizes L2 delegated approvals under policy.yaml.',
    guarantee: 'Zero bottleneck 24/7 triage'
  },
  {
    id: 'ProjectAgent',
    name: 'Hero ProjectAgent',
    badge: 'STAR CLOSER',
    color: '#38bdf8',
    icon: FolderKanban,
    highlight: true,
    summary: 'Acts as Chief Solutions Architect: generates 3 User Journeys, System Architecture, Interactive Prototype Flow, P0 vs P1 Scope & WBS.',
    guarantee: 'Client sees product before signing'
  },
  {
    id: 'CommsAgent',
    name: 'Comms Agent',
    badge: 'SCOPE & OUTREACH',
    color: '#c084fc',
    icon: Mail,
    summary: 'Converts raw Hinglish/English inquiries into structured Phase 1 feature matrices and tailored client emails.',
    guarantee: 'ORC-02 validated email bodies'
  },
  {
    id: 'FinanceAgent',
    name: 'Finance Agent',
    badge: '18% GST ENGINE',
    color: '#34d399',
    icon: DollarSign,
    summary: 'Computes deterministic hourly engineering quotes, 10% contingency buffers, 18% GST, and 40/40/20 billing milestones.',
    guarantee: 'Zero hallucinated pricing'
  },
  {
    id: 'ComplianceAgent',
    name: 'Compliance Agent',
    badge: 'LEGAL & MCA GUARD',
    color: '#22d3ee',
    icon: Scale,
    summary: 'Generates Indian Law SOWs, IP ownership transfers, 3-year mutual NDAs, DPDP Act 2023 checks & exact MCA deadlines.',
    guarantee: 'Mandatory IP clause enforced'
  },
  {
    id: 'HRAgent',
    name: 'HR Agent',
    badge: 'TALENT ROSTER',
    color: '#f472b6',
    icon: Users,
    summary: 'Assigns AI Architects, Fullstack Engineers, UI/UX & DevOps specialists mapped to role day-rates and sprint hours.',
    guarantee: 'Verified sprint capacity'
  },
  {
    id: 'AnalyticsAgent',
    name: 'Analytics Agent',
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
    Guard --> CEO["AI_CEO Strategic Router"]
    CEO --> Comms["CommsAgent (P0 Scope)"] --> Fin["FinanceAgent (18% GST)"]
    Fin --> Comp["ComplianceAgent (SOW & IP)"] --> HR["HRAgent"] --> Anl["AnalyticsAgent (>=55%)"]
    Anl --> Prj["Hero ProjectAgent (Journeys & Architecture)"]
    Prj --> Gate{"policy.yaml (L2 CEO / L3 Owner)"}
    Gate -->|Approved| Out["ReportLab PDF Proposal + Live Gmail"]`,
  sequence: `sequenceDiagram
    actor Client
    participant Webhook as FastAPI (<100ms ACK)
    participant Fleet as 7-Agent LangGraph
    participant Eval as ORC-02 Evaluator
    participant Atlas as MongoDB Atlas
    participant Gate as HITL / L2 CEO
    Client->>Webhook: Submit Requirement
    Webhook-->>Client: 200 ACCEPTED
    Webhook->>Fleet: Dispatch Background Pipeline
    Fleet->>Eval: Validate Output & Math
    Fleet->>Atlas: Persist Task & PROJECT_PACKAGE
    Gate->>Atlas: Authorize (Owner or Delegate CEO)
    Gate-->>Client: Stream Branded Proposal PDF + Email`,
  waterfall: `flowchart LR
    S1["1. Capture & EVT-03"] --> S2["2. AI_CEO Triage"] --> S3["3. MVP Scope"]
    S3 --> S4["4. 18% GST Math"] --> S5["5. SOW & DPDP"]
    S5 --> S6["6. Staffing & Margin"] --> S7["7. Hero Blueprint"] --> S8["8. PDF & Gmail"]`
};

const DEMO_SIMULATION_STEPS = [
  { label: 'Inbound Webhook Received (< 82ms)', detail: 'Source: Google Form • Client: QuickCart Retail (aman@quickcart.in)', pct: 12 },
  { label: 'EVT-03 Sanitizer & Atlas Match', detail: '0 injection threats • Deduplication passed • Intake saved to Atlas', pct: 25 },
  { label: 'AI_CEO & CommsAgent Executing', detail: 'Extracted 4 P0 modules • Timeline: 3 Weeks • Drafted client outreach', pct: 44 },
  { label: 'Finance & Compliance Computed', detail: 'Quote: ₹3,54,000 (incl. 18% GST) • SOW-2026 + DPDP Act 2023 locked', pct: 65 },
  { label: 'HR & Analytics Margin Verified', detail: '4 Specialists allocated • Verified Gross Margin: 57.8% (PASS)', pct: 82 },
  { label: 'Hero ProjectAgent Blueprint Ready', detail: 'Generated 3 User Journeys, Architecture Stack & Branded Proposal PDF', pct: 100 }
];

export default function LandingPage({ onLaunchPortal, isAuthenticated }) {
  const [selectedStage, setSelectedStage] = useState(WATERFALL_STAGES[6]); // Highlight Hero ProjectAgent by default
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
            <a href="#waterfall">Waterfall Flow</a>
            <a href="#diagrams">Mermaid &amp; Architecture</a>
            <a href="#agents">7-Agent Fleet</a>
            <a href="#governance">Security &amp; Policy</a>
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
            <span>PRODUCTION-READY LANGGRAPH + ATLAS ARCHITECTURE</span>
          </div>

          <h1 className="hero-headline">
            Turn Raw Client Ideas Into{' '}
            <span className="hero-gradient-text">Signed MVP Blueprints, Quotes &amp; SOWs</span>{' '}
            Automatically.
          </h1>

          <p className="hero-subtext">
            Built like a senior engineering leadership team that works 24/7. When a client fills a{' '}
            <strong>Google Form</strong>, emails <strong>Gmail</strong>, or messages{' '}
            <strong>WhatsApp</strong>, Condigence’s 7-Agent Fleet designs the product architecture,
            computes 18% GST pricing, enforces Indian MCA/DPDP compliance, and compiles a{' '}
            <strong>branded Proposal PDF</strong> — governed by Human-In-The-Loop &amp; AI CEO policies.
          </p>

          <div className="hero-cta-row">
            <button className="btn-hero-primary large" onClick={onLaunchPortal}>
              <Zap size={18} />
              <span>{isAuthenticated ? 'Open Operations War Room' : 'Sign In to Operations Portal'}</span>
              <ArrowRight size={18} />
            </button>
            <a href="#diagrams" className="btn-hero-secondary large">
              <GitBranch size={18} />
              <span>Explore System Diagrams</span>
            </a>
          </div>

          <div className="hero-kpi-strip">
            <div className="kpi-chip">
              <strong>7 Agents</strong>
              <span>End-to-End Mesh</span>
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
              <div className="sim-prompt-label">INBOUND CLIENT REQUIREMENT (GOOGLE FORM / GMAIL / WHATSAPP)</div>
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
              <div className="sim-output-badge">OUTPUT GENERATED FOR CLIENT</div>
              <div className="sim-output-grid">
                <div><span>MVP Blueprint</span><strong>3 User Journeys</strong></div>
                <div><span>Quotation</span><strong>₹3,54,000 (18% GST)</strong></div>
                <div><span>Gross Margin</span><strong style={{ color: '#34d399' }}>57.8% Verified</strong></div>
                <div><span>Proposal PDF</span><strong style={{ color: '#38bdf8' }}>Ready (1-Click)</strong></div>
              </div>
            </div>
          </div>
        </div>
      </header>

      {/* SECTION 1: INTERACTIVE WATERFALL PIPELINE */}
      <section className="landing-section" id="waterfall">
        <div className="section-heading-center">
          <span className="section-eyebrow">HOW THIS SYSTEM WORKS</span>
          <h2>Deterministic 8-Stage Execution Waterfall</h2>
          <p>
            Unlike brittle single-prompt chatbots that invent numbers, Condigence runs an ordered engineering waterfall.
            Click any stage below to inspect exact inputs, guardrails, and output contracts.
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
            Inspect the live multi-agent topology, real-time execution sequence, and production waterfall progression — complete with exportable Mermaid specs.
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
                      <span className="mesh-chip indigo">AI_CEO</span>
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
                      <ChevronRight size={14} />
                      <span className="mesh-chip sky">Hero ProjectAgent</span>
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
                    { step: '02', from: 'InboundService', to: 'MongoDB Atlas', msg: 'Runs EVT-03 sanitizer, 1h deduplication & saves Intake record', badge: 'Persisted', color: '#f43f5e' },
                    { step: '03', from: 'AI_CEO', to: 'Specialist Fleet', msg: 'Chains Comms -> Finance -> Compliance -> HR -> Analytics -> Hero ProjectAgent', badge: '7 Agents', color: '#818cf8' },
                    { step: '04', from: 'ORC-02 Evaluator', to: 'Worker Nodes', msg: 'Validates grand_total > 0, SOW IP assignment, and >= 55% margin (auto-retries on fail)', badge: 'Quality Gate', color: '#34d399' },
                    { step: '05', from: 'Admin / Owner', to: 'policy.yaml Gate', msg: 'Owner approves directly OR Admin clicks "Delegate to AI CEO" (L2 policy check)', badge: 'Zero Stalls', color: '#f59e0b' },
                    { step: '06', from: 'Delivery Engine', to: 'Client Inbox', msg: 'Streams branded Condigence Proposal PDF & dispatches official Gmail proposal', badge: 'Deal Ready', color: '#38bdf8' }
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
                    { phase: 'Phase 2: Hero Delivery & Operations', pct: 65, color: '#38bdf8', desc: 'Hero ProjectAgent Blueprints, ReportLab Proposal PDF Export, Live Domain Reports' },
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
          <p>Enter the Condigence War Room to test directives, inspect Agent Domain Reports, delegate to AI CEO, or download Proposal PDFs.</p>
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
