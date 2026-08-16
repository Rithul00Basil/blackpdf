/**
 * Inkpress Mermaid 8K Studio & Video Director Client Controller
 * Copyright (c) 2026 Rithul Basil and Inkpress Contributors
 * SPDX-License-Identifier: Apache-2.0
 */

// ── Built-in Enterprise Template Library ──────────────────────────────
const BUILTIN_TEMPLATES = [
  {
    id: "microservices-mesh",
    title: "Microservices & Event Mesh",
    category: "Architecture",
    badge: "Cloud Native",
    desc: "API Gateway, Auth Service, Kafka Event Bus, and Microservices mesh with DB replica sets.",
    code: `flowchart TD
  subgraph Edge [Edge & Gateway]
    Client[Web & Mobile Clients] --> WAF[Cloudflare WAF / DDoS Shield]
    WAF --> Gateway[Kong API Gateway & Rate Limiter]
  end

  subgraph Core [Core Domain Services]
    Gateway -->|JWT Auth| AuthService[Auth & Session Service]
    Gateway -->|gRPC| UserService[User & Org Service]
    Gateway -->|REST / GraphQL| OrderService[Order Engine]
  end

  subgraph Async [Event-Driven Mesh]
    OrderService -->|Publish Events| Kafka{Apache Kafka Cluster}
    Kafka -->|Topic: orders.created| NotificationSvc[Notification Service]
    Kafka -->|Topic: orders.paid| InventorySvc[Inventory Dispatch]
    Kafka -->|Topic: telemetry| AnalyticsEngine[Analytics & ClickHouse]
  end

  subgraph Storage [Data Persistence]
    UserService --> UserDB[(PostgreSQL Primary)]
    OrderService --> OrderDB[(MongoDB Sharded)]
    AuthService --> RedisCache[(Redis Cluster)]
  end`
  },
  {
    id: "oauth2-pkce",
    title: "OAuth 2.0 PKCE Flow",
    category: "Security",
    badge: "Identity",
    desc: "Single-Page App Authorization Code Flow with Proof Key for Code Exchange (RFC 7636).",
    code: `sequenceDiagram
  autonumber
  actor User as End User
  participant SPA as Single Page App (Browser)
  participant AuthServer as Authorization Server (OIDC)
  participant API as Resource API

  User->>SPA: Click "Sign in with SSO"
  SPA->>SPA: Generate code_verifier & code_challenge (SHA-256)
  SPA->>AuthServer: GET /authorize (client_id, challenge, scope)
  AuthServer->>User: Display Consent & MFA Prompt
  User->>AuthServer: Submit Credentials & TOTP
  AuthServer->>SPA: 302 Redirect with Auth Code
  SPA->>AuthServer: POST /oauth/token (code + code_verifier)
  AuthServer->>AuthServer: Verify SHA-256(verifier) == challenge
  AuthServer-->>SPA: 200 OK (access_token, id_token, refresh_token)
  SPA->>API: GET /api/v1/profile (Bearer access_token)
  API-->>SPA: 200 OK (Secure User Profile Data)`
  },
  {
    id: "saas-database-erd",
    title: "SaaS Multi-Tenant ERD",
    category: "Database",
    badge: "Relational",
    desc: "Full relational database schema with Tenants, Users, Subscriptions, Teams, and Audits.",
    code: `erDiagram
  TENANT ||--o{ USER : "has many"
  TENANT ||--o{ SUBSCRIPTION : "maintains"
  TENANT ||--o{ PROJECT : "owns"
  USER ||--o{ TEAM_MEMBERSHIP : "belongs to"
  TEAM ||--o{ TEAM_MEMBERSHIP : "contains"
  PROJECT ||--o{ DOCUMENT : "stores"
  DOCUMENT ||--o{ AUDIT_LOG : "generates"

  TENANT {
    uuid id PK
    string name
    string slug
    timestamp created_at
  }

  USER {
    uuid id PK
    uuid tenant_id FK
    string email
    string hashed_password
    string role
  }

  SUBSCRIPTION {
    uuid id PK
    uuid tenant_id FK
    string stripe_customer_id
    string plan_tier
    string status
  }`
  },
  {
    id: "k8s-gitops-pipeline",
    title: "K8s GitOps CI/CD",
    category: "DevOps",
    badge: "GitOps",
    desc: "GitHub Actions CI pipeline pushing OCI images, ArgoCD sync to Kubernetes cluster.",
    code: `flowchart LR
  Dev[Developer] -->|Git Push| GitHub[GitHub Repository]
  GitHub -->|Trigger| GHA[GitHub Actions CI]
  GHA -->|Run Tests & Lint| Test[Matrix Test Suite]
  Test -->|Build Docker Image| Docker[Container Registry]
  Docker -->|Update Helm Values| GitOpsRepo[GitOps Config Repo]
  GitOpsRepo -->|Auto Sync| ArgoCD[ArgoCD Controller]
  ArgoCD -->|Deploy Manifests| K8s[Kubernetes Prod Cluster]`
  },
  {
    id: "transformer-nn",
    title: "Transformer Neural Network",
    category: "AI & ML",
    badge: "Deep Learning",
    desc: "Multi-Head Self-Attention, Feed Forward Network, LayerNorm, and Residual Connections.",
    code: `flowchart TD
  Input[Tokenized Input Embeddings] --> PosEnc[+ Positional Encoding]
  PosEnc --> MHA[Multi-Head Self-Attention]
  PosEnc --> Res1((+))
  MHA --> Res1
  Res1 --> LN1[Layer Normalization]
  LN1 --> FFN[Feed Forward Neural Net]
  LN1 --> Res2((+))
  FFN --> Res2
  Res2 --> LN2[Layer Normalization]
  LN2 --> Output[Linear + Softmax Probs]`
  },
  {
    id: "gitflow-release",
    title: "GitFlow Branching Model",
    category: "Workflow",
    badge: "VCS",
    desc: "Feature branches, Develop integration, Release candidate tagging, and Main production releases.",
    code: `gitGraph
  commit id: "Initial Commit"
  branch develop
  checkout develop
  commit id: "Init Setup"
  branch feature/auth
  checkout feature/auth
  commit id: "Add OAuth"
  commit id: "Add Tests"
  checkout develop
  merge feature/auth
  branch release/v1.0
  checkout release/v1.0
  commit id: "Bump v1.0.0"
  checkout main
  merge release/v1.0 tag: "v1.0.0"
  checkout develop
  merge release/v1.0`
  },
  {
    id: "system-design-mindmap",
    title: "System Design Framework",
    category: "Mindmap",
    badge: "Architecture",
    desc: "Comprehensive mindmap covering Scalability, Reliability, Data Stores, Caching, and Security.",
    code: `mindmap
  root((System Design))
    Scalability
      Horizontal Scaling
      Load Balancers
      CDN Caching
    Data Layer
      Relational SQL
      NoSQL Document
      Columnar OLAP
      Redis In-Memory
    Reliability
      Circuit Breaker
      Rate Limiting
      Dead Letter Queues
      Chaos Engineering
    Security
      mTLS Zero Trust
      OAuth2 PKCE
      RBAC Permissions
      Audit Logging`
  }
];

// ── Application State ──────────────────────────────────────────────────
const Studio = {
  elements: {},
  canvas: {
    scale: 1.0,
    panX: 0,
    panY: 0,
    isPanning: false,
    startX: 0,
    startY: 0,
  },
  config: {
    theme: "oled_pitch_black",
    cardBg: "void",
    padding: 40,
    quality: "8k",
    format: "png",
    filename: "mermaid-diagram.png",
  },
  video: {
    isOpen: false,
    isPlaying: false,
    isScrubbing: false,
    loop: true,
    duration: 8.0,
    currentTime: 0.0,
    fps: 60,
    speed: 1.0,
    holdEnd: 2.0,
    direction: "ken_burns",
    aspect: "16:9",
    width: 1920,
    height: 1080,
    animFrameId: null,
    svgImage: null,
    waypoints: null,
    bg: "void",
    bgColor: "#050508",
    bgColorB: "#2b1055",
    bgStyle: "gradient",
    lookZoom: 1.4,
    vignette: false,
    halo: false,
    showGrid: false,
    ease: "quint",
    customPath: [],
    customPathPlay: [],
    drawing: false,
    isDrawingStroke: false,
  },
  renderDebounceTimer: null,
  mermaidErrorObserver: null,
  _hasInitialFitted: false,
};

// ── Initialization ────────────────────────────────────────────────────
document.addEventListener("DOMContentLoaded", () => {
  cacheElements();
  initEditor();
  initCanvasPhysics();
  initLayoutToggles();
  initTemplateGallery();
  initExportActions();
  initVideoStudio();

  watchMermaidErrorInjections();

  const existingVal = Studio.elements.editorInput.value.trim();
  if (!existingVal || existingVal.length < 15 || !existingVal.includes("-->")) {
    Studio.elements.editorInput.value = (typeof BUILTIN_TEMPLATES !== "undefined" && BUILTIN_TEMPLATES.length > 0)
      ? BUILTIN_TEMPLATES[0].code
      : `flowchart TD\n  Client[Web & Mobile Clients] --> Gateway[API Gateway]\n  Gateway --> Auth[Auth & Session Service]\n  Gateway --> Core[Core Domain Services]\n  Core --> DB[(PostgreSQL Primary)]\n  Core --> Cache[(Redis Cache)]`;
  }
  updateGutter();
  setTimeout(renderDiagram, 50);
});

function isRogueMermaidError(el) {
  if (!el || el.nodeType !== 1) return false;
  if (Studio.elements.renderHost && Studio.elements.renderHost.contains(el)) return false;
  const id = el.id || "";
  if (id.includes("mermaid-error")) return true;
  if (el.classList && (el.classList.contains("error-icon") || el.classList.contains("error-text"))) return true;
  if (el.tagName === "SVG" && el.parentElement === document.body) {
    const text = (el.textContent || "").toLowerCase();
    if (text.includes("syntax error") || text.includes("error in text")) return true;
  }
  return false;
}

function purgeMermaidErrorSvgs() {
  Array.from(document.body.children).forEach((el) => {
    if (isRogueMermaidError(el)) el.remove();
  });
  document.querySelectorAll("[id*='mermaid-error'], body > svg.error-icon, body > .error-icon").forEach((el) => {
    if (isRogueMermaidError(el)) el.remove();
  });
}

function watchMermaidErrorInjections() {
  if (Studio.mermaidErrorObserver) return;
  Studio.mermaidErrorObserver = new MutationObserver((mutations) => {
    for (const mutation of mutations) {
      for (const node of mutation.addedNodes) {
        if (isRogueMermaidError(node)) node.remove();
      }
    }
  });
  Studio.mermaidErrorObserver.observe(document.body, { childList: true });
}

function waitForMermaid() {
  return new Promise((resolve) => {
    if (typeof mermaid !== "undefined") {
      resolve();
      return;
    }
    const started = Date.now();
    const timer = setInterval(() => {
      if (typeof mermaid !== "undefined" || Date.now() - started > 8000) {
        clearInterval(timer);
        resolve();
      }
    }, 20);
  });
}

function cacheElements() {
  Studio.elements = {
    workspace: document.getElementById("studio-workspace"),
    editorPane: document.getElementById("editor-pane"),
    previewPane: document.getElementById("preview-pane"),
    paneSplitter: document.getElementById("pane-splitter"),
    
    // Editor
    editorInput: document.getElementById("mermaid-input"),
    editorGutter: document.getElementById("editor-gutter"),
    diagramTypeBadge: document.getElementById("diagram-type-indicator"),
    diagnosticBanner: document.getElementById("diagnostic-banner"),
    diagnosticLine: document.getElementById("diagnostic-line"),
    diagnosticMsg: document.getElementById("diagnostic-msg"),
    jumpErrorBtn: document.getElementById("jump-error-btn"),
    
    // Canvas & Stage
    viewport: document.getElementById("canvas-viewport"),
    stage: document.getElementById("canvas-stage"),
    rayCanvas: document.getElementById("ray-canvas"),
    rayFrame: document.getElementById("ray-frame"),
    rayTitle: document.getElementById("ray-title"),
    renderHost: document.getElementById("mermaid-render-host"),
    gridPattern: document.getElementById("canvas-grid-pattern"),
    renderOverlay: document.getElementById("render-overlay"),
    emptyState: document.getElementById("empty-state"),
    
    // HUD & Controls
    zoomOutBtn: document.getElementById("zoom-out-btn"),
    zoomInBtn: document.getElementById("zoom-in-btn"),
    zoomLevelBtn: document.getElementById("zoom-level-indicator"),
    fitScreenBtn: document.getElementById("fit-screen-btn"),
    centerBtn: document.getElementById("center-diagram-btn"),
    toggleGridBtn: document.getElementById("toggle-grid-btn"),
    toggleMinimapBtn: document.getElementById("toggle-minimap-btn"),
    
    // Minimap
    minimap: document.getElementById("minimap-container"),
    minimapBody: document.getElementById("minimap-body"),
    minimapClose: document.getElementById("minimap-close-btn"),
    minimapContent: document.getElementById("minimap-content"),
    minimapIndicator: document.getElementById("minimap-viewport-indicator"),
    
    // Toolbar Inputs
    themeSelect: document.getElementById("theme-select"),
    cardThemeSelect: document.getElementById("card-theme-select"),
    qualitySelect: document.getElementById("quality-select"),
    formatSelect: document.getElementById("format-select"),
    filenameInput: document.getElementById("filename-input"),
    downloadBtn: document.getElementById("download-btn"),
    copyPngBtn: document.getElementById("copy-png-btn"),
    copySvgBtn: document.getElementById("copy-svg-btn"),
    
    // Status Bar
    statusIndicator: document.getElementById("status-indicator"),
    statusText: document.getElementById("status-text"),
    renderLatency: document.getElementById("render-latency"),
    diagramDim: document.getElementById("diagram-dim"),
    nodeCount: document.getElementById("node-count"),
    cursorPos: document.getElementById("cursor-pos"),
    charCount: document.getElementById("char-count"),
    zoomBadge: document.getElementById("zoom-status-badge"),
    
    // Modals
    openTemplatesBtn: document.getElementById("open-templates-btn"),
    templateModal: document.getElementById("template-modal"),
    closeTemplatesBtn: document.getElementById("close-templates-btn"),
    templateSearch: document.getElementById("template-search"),
    templateGrid: document.getElementById("template-grid"),
    
    openVideoStudioBtn: document.getElementById("open-video-studio-btn"),
    videoModal: document.getElementById("video-studio-modal"),
    closeVideoBtn: document.getElementById("vs-close-btn"),
    vsCanvas: document.getElementById("vs-preview-canvas"),
    vsPlayBtn: document.getElementById("vs-play-btn"),
    vsPlayIcon: document.getElementById("vs-play-icon"),
    vsReplayBtn: document.getElementById("vs-replay-btn"),
    vsScrubber: document.getElementById("vs-scrubber"),
    vsScrubberProgress: document.getElementById("vs-scrubber-progress"),
    vsHudTime: document.getElementById("vs-hud-time"),
    vsHudFrames: document.getElementById("vs-hud-frames"),
    vsStartRenderBtn: document.getElementById("vs-start-render-btn"),
    vsRenderCtaLabel: document.getElementById("vs-render-cta-label"),
    vsProgressCard: document.getElementById("vs-progress-card"),
    vsProgressFill: document.getElementById("vs-progress-bar-fill"),
    vsProgressPercent: document.getElementById("vs-progress-percentage"),
    vsProgressStatus: document.getElementById("vs-progress-status-text"),
    vsLoopToggle: document.getElementById("vs-loop-toggle"),
    vsGuidesToggle: document.getElementById("vs-guides-toggle"),
    vsSafeArea: document.getElementById("vs-safe-area-overlay"),
    vsMotionBadge: document.getElementById("vs-motion-badge-text"),
    vsSpecPill: document.getElementById("vs-spec-pill"),
    
    // Toast
    toast: document.getElementById("studio-toast"),
    toastMsg: document.getElementById("toast-message"),
  };
}

// ── Editor & Syntax Logic ─────────────────────────────────────────────
function initEditor() {
  const input = Studio.elements.editorInput;
  
  input.addEventListener("input", () => {
    updateGutter();
    updateCursorInfo();
    clearTimeout(Studio.renderDebounceTimer);
    Studio.renderDebounceTimer = setTimeout(renderDiagram, 200);
  });

  input.addEventListener("keyup", updateCursorInfo);
  input.addEventListener("click", updateCursorInfo);

  input.addEventListener("keydown", (e) => {
    if (e.key === "Tab") {
      e.preventDefault();
      const start = input.selectionStart;
      const end = input.selectionEnd;
      input.value = input.value.substring(0, start) + "  " + input.value.substring(end);
      input.selectionStart = input.selectionEnd = start + 2;
      updateGutter();
    }
  });

  document.getElementById("prettify-btn").addEventListener("click", () => {
    const raw = input.value;
    const lines = raw.split("\n").map(l => l.trimEnd());
    input.value = lines.join("\n");
    renderDiagram();
    showToast("Diagram formatted");
  });

  document.getElementById("clear-btn").addEventListener("click", () => {
    if (confirm("Clear Mermaid source editor?")) {
      input.value = "flowchart TD\n  A[Start] --> B[Finish]";
      renderDiagram();
    }
  });

  Studio.elements.jumpErrorBtn.addEventListener("click", () => {
    const lineStr = Studio.elements.diagnosticLine.textContent.replace(/\D/g, "");
    const lineNum = parseInt(lineStr, 10) || 1;
    jumpToLine(lineNum);
  });
}

function updateGutter() {
  const text = Studio.elements.editorInput.value;
  const lines = text.split("\n");
  const count = lines.length;
  
  let gutterHtml = "";
  for (let i = 1; i <= count; i++) {
    gutterHtml += `<div class="gutter-line" data-line="${i}">${i}</div>`;
  }
  Studio.elements.editorGutter.innerHTML = gutterHtml;
  Studio.elements.charCount.textContent = `${text.length.toLocaleString()} chars`;
}

function formatTimecode(seconds) {
  const safe = Math.max(0, Number(seconds) || 0);
  const mm = Math.floor(safe / 60);
  const ss = safe - mm * 60;
  return `${String(mm).padStart(2, "0")}:${ss.toFixed(2).padStart(5, "0")}`;
}

function updateCursorInfo() {
  const input = Studio.elements.editorInput;
  const pos = input.selectionStart;
  const text = input.value.substring(0, pos);
  const lines = text.split("\n");
  const line = lines.length;
  const col = lines[lines.length - 1].length + 1;
  Studio.elements.cursorPos.textContent = `Ln ${line}, Col ${col}`;

  const firstLine = input.value.trim().split("\n")[0].toLowerCase();
  let typeBadge = "mermaid";
  if (firstLine.includes("flowchart") || firstLine.includes("graph")) typeBadge = "flowchart";
  else if (firstLine.includes("sequencediagram")) typeBadge = "sequence";
  else if (firstLine.includes("classdiagram")) typeBadge = "class";
  else if (firstLine.includes("erdiagram")) typeBadge = "erd";
  else if (firstLine.includes("gantt")) typeBadge = "gantt";
  else if (firstLine.includes("gitgraph")) typeBadge = "git";
  else if (firstLine.includes("mindmap")) typeBadge = "mindmap";
  else if (firstLine.includes("pie")) typeBadge = "pie";
  Studio.elements.diagramTypeBadge.textContent = typeBadge;
}

function jumpToLine(lineNum) {
  const input = Studio.elements.editorInput;
  const lines = input.value.split("\n");
  let charIdx = 0;
  for (let i = 0; i < Math.min(lineNum - 1, lines.length); i++) {
    charIdx += lines[i].length + 1;
  }
  input.focus();
  input.setSelectionRange(charIdx, charIdx + (lines[lineNum - 1] || "").length);
}

// ── Pan & Zoom Physics Engine ─────────────────────────────────────────
function initCanvasPhysics() {
  const vp = Studio.elements.viewport;

  vp.addEventListener("wheel", (e) => {
    e.preventDefault();
    const zoomFactor = e.deltaY < 0 ? 1.12 : 0.88;
    zoomAt(e.clientX, e.clientY, zoomFactor);
  }, { passive: false });

  vp.addEventListener("mousedown", (e) => {
    if (e.target.closest(".canvas-hud-panel") || e.target.closest(".minimap-container")) return;
    if (e.button === 0 || e.button === 1 || e.spaceKey) {
      Studio.canvas.isPanning = true;
      Studio.canvas.startX = e.clientX - Studio.canvas.panX;
      Studio.canvas.startY = e.clientY - Studio.canvas.panY;
      vp.classList.add("panning");
    }
  });

  window.addEventListener("mousemove", (e) => {
    if (!Studio.canvas.isPanning) return;
    Studio.canvas.panX = e.clientX - Studio.canvas.startX;
    Studio.canvas.panY = e.clientY - Studio.canvas.startY;
    applyTransform();
  });

  window.addEventListener("mouseup", () => {
    Studio.canvas.isPanning = false;
    vp.classList.remove("panning");
  });

  // HUD Buttons
  Studio.elements.zoomInBtn.addEventListener("click", () => zoomCentered(1.2));
  Studio.elements.zoomOutBtn.addEventListener("click", () => zoomCentered(0.8));
  Studio.elements.zoomLevelBtn.addEventListener("click", resetZoom);
  Studio.elements.fitScreenBtn.addEventListener("click", fitToScreen);
  Studio.elements.centerBtn.addEventListener("click", centerDiagram);
  
  Studio.elements.toggleGridBtn.addEventListener("click", () => {
    Studio.elements.gridPattern.classList.toggle("hidden");
    Studio.elements.toggleGridBtn.classList.toggle("active");
  });

  Studio.elements.toggleMinimapBtn.addEventListener("click", () => {
    Studio.elements.minimap.classList.toggle("hidden");
    Studio.elements.toggleMinimapBtn.classList.toggle("active");
  });

  Studio.elements.minimapClose.addEventListener("click", () => {
    Studio.elements.minimap.classList.add("hidden");
    Studio.elements.toggleMinimapBtn.classList.remove("active");
  });

  let isMinimapDragging = false;
  const handleMinimapPan = (e) => {
    const mmBody = Studio.elements.minimapBody;
    const stage = Studio.elements.stage;
    const vp = Studio.elements.viewport;
    if (!mmBody || !stage || !vp) return;

    const mmRect = mmBody.getBoundingClientRect();
    if (!mmRect.width || !mmRect.height) return;

    const nx = Math.max(0, Math.min(1, (e.clientX - mmRect.left) / mmRect.width));
    const ny = Math.max(0, Math.min(1, (e.clientY - mmRect.top) / mmRect.height));
    const scale = Studio.canvas.scale || 1;

    Studio.canvas.panX = vp.clientWidth / 2 - nx * stage.offsetWidth * scale;
    Studio.canvas.panY = vp.clientHeight / 2 - ny * stage.offsetHeight * scale;
    applyTransform();
  };

  if (Studio.elements.minimapBody) {
    Studio.elements.minimapBody.addEventListener("mousedown", (e) => {
      e.preventDefault();
      e.stopPropagation();
      isMinimapDragging = true;
      if (Studio.elements.minimapIndicator) {
        Studio.elements.minimapIndicator.classList.add("dragging");
      }
      handleMinimapPan(e);
    });
  }

  window.addEventListener("mousemove", (e) => {
    if (isMinimapDragging) handleMinimapPan(e);
  });

  window.addEventListener("mouseup", () => {
    if (isMinimapDragging) {
      isMinimapDragging = false;
      if (Studio.elements.minimapIndicator) {
        Studio.elements.minimapIndicator.classList.remove("dragging");
      }
    }
  });

  window.addEventListener("resize", () => updateMinimapIndicator());
}

function zoomCentered(factor) {
  const rect = Studio.elements.viewport.getBoundingClientRect();
  zoomAt(rect.left + rect.width / 2, rect.top + rect.height / 2, factor);
}

function zoomAt(clientX, clientY, factor) {
  const rect = Studio.elements.viewport.getBoundingClientRect();
  const cx = clientX - rect.left;
  const cy = clientY - rect.top;

  const prevScale = Studio.canvas.scale;
  const nextScale = prevScale * factor;
  const bounded = Math.max(0.15, Math.min(nextScale, 5.0));

  Studio.canvas.panX = cx - (cx - Studio.canvas.panX) * (bounded / Studio.canvas.scale);
  Studio.canvas.panY = cy - (cy - Studio.canvas.panY) * (bounded / Studio.canvas.scale);
  Studio.canvas.scale = bounded;
  applyTransform();
}

function resetZoom() {
  Studio.canvas.scale = 1.0;
  centerDiagram();
}

function applyTransform() {
  Studio.elements.stage.style.transform = `translate(${Studio.canvas.panX}px, ${Studio.canvas.panY}px) scale(${Studio.canvas.scale})`;
  const percent = `${Math.round(Studio.canvas.scale * 100)}%`;
  Studio.elements.zoomLevelBtn.textContent = percent;
  Studio.elements.zoomBadge.textContent = percent;
  updateMinimapIndicator();
}

function centerDiagram() {
  const vp = Studio.elements.viewport;
  const frame = Studio.elements.rayFrame;
  const vpRect = vp.getBoundingClientRect();
  const frameRect = frame.getBoundingClientRect();

  if (vpRect.width > 0 && frameRect.width > 0) {
    Studio.canvas.panX = (vpRect.width - frameRect.width * (1 / Studio.canvas.scale) * Studio.canvas.scale) / 2;
    Studio.canvas.panY = (vpRect.height - frameRect.height * (1 / Studio.canvas.scale) * Studio.canvas.scale) / 2;
    applyTransform();
  }
}

function fitToScreen() {
  const vp = Studio.elements.viewport;
  const frame = Studio.elements.rayCanvas;
  const vpRect = vp.getBoundingClientRect();
  const frameRect = frame.getBoundingClientRect();

  const currentW = frameRect.width / Studio.canvas.scale;
  const currentH = frameRect.height / Studio.canvas.scale;

  if (currentW > 0 && currentH > 0) {
    const scaleX = (vpRect.width - 80) / currentW;
    const scaleY = (vpRect.height - 80) / currentH;
    Studio.canvas.scale = Math.min(Math.min(scaleX, scaleY), 1.6);
    Studio.canvas.panX = (vpRect.width - currentW * Studio.canvas.scale) / 2;
    Studio.canvas.panY = (vpRect.height - currentH * Studio.canvas.scale) / 2;
    applyTransform();
  }
}

// ── Mini-Map Synchronizer ─────────────────────────────────────────────
function updateMinimap() {
  const host = Studio.elements.renderHost;
  const svg = host.querySelector("svg");
  const container = Studio.elements.minimapContent;
  if (!svg || !container) {
    if (Studio.elements.minimap) Studio.elements.minimap.classList.add("empty");
    return;
  }
  Studio.elements.minimap.classList.remove("empty");

  const clone = svg.cloneNode(true);
  clone.removeAttribute("id");
  clone.removeAttribute("style");
  clone.setAttribute("preserveAspectRatio", "xMidYMid meet");
  clone.style.width = "100%";
  clone.style.height = "100%";
  clone.style.display = "block";
  clone.style.pointerEvents = "none";

  container.innerHTML = "";
  container.appendChild(clone);
  updateMinimapIndicator();
}

function updateMinimapIndicator() {
  const indicator = Studio.elements.minimapIndicator;
  const stage = Studio.elements.stage;
  const vp = Studio.elements.viewport;
  const mmBody = Studio.elements.minimapBody;
  if (!indicator || !stage || !vp || !mmBody) return;
  if (Studio.elements.minimap && Studio.elements.minimap.classList.contains("hidden")) return;

  const mmW = mmBody.clientWidth;
  const mmH = mmBody.clientHeight;
  const stageW = stage.offsetWidth;
  const stageH = stage.offsetHeight;
  if (!mmW || !mmH || !stageW || !stageH) return;

  const scale = Studio.canvas.scale || 1;
  const viewX = -Studio.canvas.panX / scale;
  const viewY = -Studio.canvas.panY / scale;
  const viewW = vp.clientWidth / scale;
  const viewH = vp.clientHeight / scale;

  const sx = mmW / stageW;
  const sy = mmH / stageH;

  const width = Math.max(14, Math.min(viewW * sx, mmW));
  const height = Math.max(10, Math.min(viewH * sy, mmH));
  const left = Math.max(0, Math.min(viewX * sx, mmW - width));
  const top = Math.max(0, Math.min(viewY * sy, mmH - height));

  indicator.style.width = `${width}px`;
  indicator.style.height = `${height}px`;
  indicator.style.left = `${left}px`;
  indicator.style.top = `${top}px`;
}

// ── Mermaid Diagram Rendering ─────────────────────────────────────────
async function renderDiagram() {
  const source = Studio.elements.editorInput.value.trim();
  const startTime = performance.now();

  if (!source) {
    Studio.elements.emptyState.classList.remove("hidden");
    if (Studio.elements.rayCanvas) Studio.elements.rayCanvas.style.display = "none";
    Studio.elements.renderHost.innerHTML = "";
    Studio.elements.downloadBtn.disabled = true;
    Studio.elements.diagnosticBanner.classList.add("hidden");
    return;
  }

  Studio.elements.emptyState.classList.add("hidden");
  if (Studio.elements.rayCanvas) Studio.elements.rayCanvas.style.display = "";
  Studio.elements.statusIndicator.className = "status-indicator-dot busy";
  Studio.elements.statusText.textContent = "Rendering";

  try {
    await waitForMermaid();
    if (typeof mermaid === "undefined") {
      Studio.elements.statusText.textContent = "Loading";
      setTimeout(renderDiagram, 120);
      return;
    }

    const themeKey = Studio.elements.themeSelect.value;
    const mermaidTheme = themeKey === "academic_light" ? "default" : "dark";

    mermaid.initialize({
      startOnLoad: false,
      securityLevel: "loose",
      suppressErrorRendering: true,
      theme: mermaidTheme,
      fontFamily: "Inter, system-ui, sans-serif",
      flowchart: { htmlLabels: false, useMaxWidth: false, curve: "basis" },
      sequence: { useMaxWidth: false, actorMargin: 48, messageMargin: 32 },
      er: { useMaxWidth: false },
      gantt: { useMaxWidth: false },
      journey: { useMaxWidth: false },
    });

    const uniqueId = `bp_${Date.now()}`;
    const { svg } = await mermaid.render(uniqueId, source);
    purgeMermaidErrorSvgs();

    Studio.elements.renderHost.innerHTML = svg;

    const renderedSvg = Studio.elements.renderHost.querySelector("svg");
    if (renderedSvg) {
      sharpenMermaidSvg(renderedSvg);
      let width = 0;
      let height = 0;
      try {
        const box = renderedSvg.getBBox();
        width = box.width;
        height = box.height;
      } catch {
        width = renderedSvg.getBoundingClientRect().width / (Studio.canvas.scale || 1);
        height = renderedSvg.getBoundingClientRect().height / (Studio.canvas.scale || 1);
      }
      const nodeCount = renderedSvg.querySelectorAll(".node, .subgraph, .actor, .actor-man").length;
      Studio.elements.diagramDim.textContent = `${Math.round(width)} × ${Math.round(height)} px`;
      Studio.elements.nodeCount.textContent = `${nodeCount} nodes`;
    }
    
    Studio.elements.diagnosticBanner.classList.add("hidden");
    Studio.elements.statusIndicator.className = "status-indicator-dot ok";
    Studio.elements.statusText.textContent = "Ready";
    Studio.elements.downloadBtn.disabled = false;

    const elapsed = Math.round(performance.now() - startTime);
    Studio.elements.renderLatency.textContent = `${elapsed}ms`;

    updateMinimap();
    if (!Studio._hasInitialFitted) {
      Studio._hasInitialFitted = true;
      setTimeout(fitToScreen, 60);
    }
  } catch (err) {
    purgeMermaidErrorSvgs();
    requestAnimationFrame(purgeMermaidErrorSvgs);

    const raw = String((err && err.message) || err);
    const isParse = /parse error|syntax error|lexical error|expecting|got 'unknown'/i.test(raw);

    Studio.elements.statusIndicator.className = "status-indicator-dot error";
    Studio.elements.statusText.textContent = "Error";

    if (!isParse) {
      Studio.elements.diagnosticBanner.classList.add("hidden");
      return;
    }

    let errStr = raw
      .replace(/^Error:\s*/i, "")
      .replace(/Parse error on line \d+:\s*/i, "")
      .replace(/Syntax error in text\s*/i, "")
      .replace(/\s+/g, " ")
      .trim();

    const lineMatch = raw.match(/line\s+(\d+)/i) || raw.match(/:(\d+):/);
    Studio.elements.diagnosticBanner.classList.remove("hidden");
    Studio.elements.diagnosticLine.textContent = lineMatch ? `Line ${lineMatch[1]}` : "Syntax";
    Studio.elements.diagnosticMsg.textContent = errStr || "Invalid diagram syntax";
  }
}

function sharpenMermaidSvg(svg) {
  let box;
  try {
    box = svg.getBBox();
  } catch {
    return;
  }
  if (!box.width || !box.height) return;

  const pad = 16;
  const vbX = box.x - pad;
  const vbY = box.y - pad;
  const vbW = box.width + pad * 2;
  const vbH = box.height + pad * 2;
  svg.setAttribute("viewBox", `${vbX} ${vbY} ${vbW} ${vbH}`);
  svg.setAttribute("width", String(Math.round(vbW)));
  svg.setAttribute("height", String(Math.round(vbH)));
  svg.setAttribute("preserveAspectRatio", "xMidYMid meet");
  svg.style.width = `${vbW}px`;
  svg.style.height = `${vbH}px`;
  svg.style.maxWidth = "none";
  svg.style.height = `${vbH}px`;
}

// ── Layout & Toolbar Handlers ─────────────────────────────────────────
function initLayoutToggles() {
  const buttons = document.querySelectorAll("[data-layout]");
  buttons.forEach(btn => {
    btn.addEventListener("click", () => {
      buttons.forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      const layout = btn.dataset.layout;
      Studio.elements.workspace.className = `studio-workspace layout-${layout}`;
      setTimeout(fitToScreen, 100);
    });
  });

  // Card Theme Selector
  Studio.elements.cardThemeSelect.addEventListener("change", (e) => {
    Studio.config.cardBg = e.target.value;
    updateCardStyles();
  });

  // Diagram Theme Selector
  Studio.elements.themeSelect.addEventListener("change", (e) => {
    Studio.config.theme = e.target.value;
    renderDiagram();
  });

  // Padding Selector
  document.querySelectorAll("#padding-controls .segment-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#padding-controls .segment-btn").forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      Studio.config.padding = parseInt(btn.dataset.padding, 10);
      updateCardStyles();
    });
  });
}

function updateCardStyles() {
  Studio.elements.rayCanvas.className = `ray-card-canvas theme-${Studio.config.cardBg} padding-${Studio.config.padding}`;
}

// ── Examples Gallery ──────────────────────────────────────────────────
const USER_EXAMPLES_KEY = "inkpress.user-examples";

function loadUserExamples() {
  try {
    const parsed = JSON.parse(localStorage.getItem(USER_EXAMPLES_KEY) || "[]");
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

function persistUserExamples(list) {
  localStorage.setItem(USER_EXAMPLES_KEY, JSON.stringify(list));
}

function allExamples() {
  return [...loadUserExamples(), ...BUILTIN_TEMPLATES];
}

function activeExampleFilter() {
  const active = document.querySelector("#category-filter-group .pill.active");
  return (active && active.dataset.cat) || "all";
}

function filteredExamples() {
  const q = (Studio.elements.templateSearch.value || "").trim().toLowerCase();
  const cat = activeExampleFilter();
  return allExamples().filter((item) => {
    if (cat === "Mine" && !item.user) return false;
    if (cat !== "all" && cat !== "Mine" && item.category !== cat) return false;
    if (!q) return true;
    return item.title.toLowerCase().includes(q)
      || (item.desc || "").toLowerCase().includes(q)
      || (item.category || "").toLowerCase().includes(q);
  });
}

function initTemplateGallery() {
  const modal = Studio.elements.templateModal;
  const search = Studio.elements.templateSearch;

  Studio.elements.openTemplatesBtn.addEventListener("click", () => {
    modal.classList.remove("hidden");
    renderTemplateCards(filteredExamples());
  });

  Studio.elements.closeTemplatesBtn.addEventListener("click", () => {
    modal.classList.add("hidden");
  });

  search.addEventListener("input", () => {
    renderTemplateCards(filteredExamples());
  });

  document.querySelectorAll("#category-filter-group .pill").forEach((pill) => {
    pill.addEventListener("click", () => {
      document.querySelectorAll("#category-filter-group .pill").forEach((p) => p.classList.remove("active"));
      pill.classList.add("active");
      renderTemplateCards(filteredExamples());
    });
  });

  const saveBtn = document.getElementById("save-example-btn");
  if (saveBtn) {
    saveBtn.addEventListener("click", saveCurrentExample);
  }

  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !modal.classList.contains("hidden")) {
      modal.classList.add("hidden");
    }
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "e") {
      e.preventDefault();
      modal.classList.toggle("hidden");
      if (!modal.classList.contains("hidden")) renderTemplateCards(filteredExamples());
    }
  });
}

function saveCurrentExample() {
  const code = Studio.elements.editorInput.value.trim();
  if (!code) {
    showToast("Write a diagram first");
    return;
  }
  const title = window.prompt("Example name", "Untitled");
  if (title === null) return;
  const list = loadUserExamples();
  list.unshift({
    id: `user-${Date.now()}`,
    title: (title.trim() || "Untitled").slice(0, 80),
    category: "Mine",
    user: true,
    code,
  });
  persistUserExamples(list);
  const mine = document.querySelector('#category-filter-group .pill[data-cat="Mine"]');
  if (mine) {
    document.querySelectorAll("#category-filter-group .pill").forEach((p) => p.classList.remove("active"));
    mine.classList.add("active");
  }
  renderTemplateCards(filteredExamples());
  showToast("Example saved");
}

function renderTemplateCards(templates) {
  const grid = Studio.elements.templateGrid;
  if (!templates.length) {
    grid.innerHTML = `<div class="examples-empty">No examples yet</div>`;
    return;
  }
  grid.innerHTML = templates.map((t) => `
    <div class="template-card${t.user ? " is-user" : ""}" data-example-id="${t.id}">
      <div class="template-card-title">${escapeHtml(t.title)}</div>
      <div class="template-card-meta">
        <span>${escapeHtml(t.category || "Example")}</span>
        ${t.user ? `<button type="button" class="example-delete" data-delete-id="${t.id}" title="Delete">✕</button>` : ""}
      </div>
    </div>
  `).join("");

  grid.querySelectorAll(".template-card").forEach((card) => {
    card.addEventListener("click", (e) => {
      if (e.target.closest(".example-delete")) return;
      insertTemplate(card.dataset.exampleId);
    });
  });
  grid.querySelectorAll(".example-delete").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      deleteUserExample(btn.dataset.deleteId);
    });
  });
}

function deleteUserExample(id) {
  persistUserExamples(loadUserExamples().filter((item) => item.id !== id));
  renderTemplateCards(filteredExamples());
}

function escapeHtml(value) {
  return String(value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

window.insertTemplate = function(templateId) {
  const found = allExamples().find((t) => t.id === templateId);
  if (found) {
    Studio.elements.editorInput.value = found.code;
    Studio.elements.templateModal.classList.add("hidden");
    updateGutter();
    renderDiagram();
    showToast(`Loaded ${found.title}`);
  }
};

// ── Export Actions (Instant Client-Side & High-DPI Fast Path) ─────────
function initExportActions() {
  Studio.elements.downloadBtn.addEventListener("click", executeExport);

  Studio.elements.copyPngBtn.addEventListener("click", async () => {
    try {
      const host = Studio.elements.renderHost;
      const svg = host.querySelector("svg");
      if (!svg) {
        showToast("No diagram rendered to copy");
        return;
      }

      const svgData = new XMLSerializer().serializeToString(svg);
      const img = new Image();
      img.onload = () => {
        const canvas = document.createElement("canvas");
        canvas.width = img.width * 2;
        canvas.height = img.height * 2;
        const ctx = canvas.getContext("2d");
        ctx.scale(2, 2);
        ctx.drawImage(img, 0, 0);
        canvas.toBlob(async (blob) => {
          if (blob) {
            try {
              await navigator.clipboard.write([new ClipboardItem({ "image/png": blob })]);
              showToast("PNG copied to clipboard!");
            } catch (err) {
              showToast("Clipboard copy failed: " + err.message);
            }
          }
        });
      };
      img.src = "data:image/svg+xml;base64," + btoa(unescape(encodeURIComponent(svgData)));
    } catch (e) {
      showToast("Clipboard copy failed: " + e.message);
    }
  });

  Studio.elements.copySvgBtn.addEventListener("click", () => {
    const host = Studio.elements.renderHost;
    const svg = host.querySelector("svg");
    if (svg) {
      const markup = new XMLSerializer().serializeToString(svg);
      navigator.clipboard.writeText(markup);
      showToast("SVG XML copied to clipboard!");
    }
  });
}

async function executeExport() {
  const host = Studio.elements.renderHost;
  const svg = host.querySelector("svg");
  const source = Studio.elements.editorInput.value.trim();

  if (!svg || !source) {
    showToast("Please write a valid diagram first.");
    return;
  }

  const btn = Studio.elements.downloadBtn;
  const originalText = btn.innerHTML;
  btn.innerHTML = '<span class="studio-spinner"></span> Exporting';
  btn.disabled = true;

  const fmt = Studio.elements.formatSelect.value;
  const quality = Studio.elements.qualitySelect.value;
  const filenameInput = Studio.elements.filenameInput.value.trim();
  const filename = filenameInput || `mermaid-diagram.${fmt}`;

  try {
    // 1. Instant Client Vector SVG Export
    if (fmt === "svg") {
      const clone = svg.cloneNode(true);
      clone.setAttribute("xmlns", "http://www.w3.org/2000/svg");
      clone.setAttribute("xmlns:xlink", "http://www.w3.org/1999/xlink");
      const svgMarkup = new XMLSerializer().serializeToString(clone);
      const blob = new Blob([svgMarkup], { type: "image/svg+xml;charset=utf-8" });
      triggerBlobDownload(blob, filename);
      showToast(`Exported ${filename}`);
      return;
    }

    // 2. High-DPI Instant Canvas Export (PNG / WebP / JPG)
    if (fmt === "png" || fmt === "webp" || fmt === "jpeg" || fmt === "jpg") {
      const svgData = new XMLSerializer().serializeToString(svg);
      const img = new Image();
      
      await new Promise((resolve, reject) => {
        img.onload = () => resolve();
        img.onerror = () => reject(new Error("Failed to rasterize SVG"));
        img.src = "data:image/svg+xml;base64," + btoa(unescape(encodeURIComponent(svgData)));
      });

      let scaleFactor = 2; // 2K Retina default
      if (quality === "16k") scaleFactor = 8;
      else if (quality === "8k") scaleFactor = 4;
      else if (quality === "4k") scaleFactor = 3;
      else if (quality === "raw") scaleFactor = 1;

      const pad = Studio.config.padding || 0;
      const contentW = img.width || 800;
      const contentH = img.height || 600;

      const canvas = document.createElement("canvas");
      canvas.width = (contentW + pad * 2) * scaleFactor;
      canvas.height = (contentH + pad * 2) * scaleFactor;

      const ctx = canvas.getContext("2d");
      ctx.scale(scaleFactor, scaleFactor);

      // Draw background if not transparent
      const cardBg = Studio.config.cardBg;
      if (cardBg === "void") {
        ctx.fillStyle = "#050505";
        ctx.fillRect(0, 0, contentW + pad * 2, contentH + pad * 2);
      } else if (cardBg === "paper") {
        ctx.fillStyle = "#ffffff";
        ctx.fillRect(0, 0, contentW + pad * 2, contentH + pad * 2);
      } else if (cardBg === "slate") {
        const grad = ctx.createLinearGradient(0, 0, contentW, contentH);
        grad.addColorStop(0, "#1e293b");
        grad.addColorStop(1, "#0f172a");
        ctx.fillStyle = grad;
        ctx.fillRect(0, 0, contentW + pad * 2, contentH + pad * 2);
      } else if (cardBg !== "transparent") {
        ctx.fillStyle = "#0a0a0c";
        ctx.fillRect(0, 0, contentW + pad * 2, contentH + pad * 2);
      }

      ctx.drawImage(img, pad, pad, contentW, contentH);

      const mimeType = fmt === "webp" ? "image/webp" : fmt === "jpeg" || fmt === "jpg" ? "image/jpeg" : "image/png";
      canvas.toBlob((blob) => {
        if (blob) {
          triggerBlobDownload(blob, filename);
          showToast(`Exported ${filename}`);
        } else {
          throw new Error("Blob conversion failed");
        }
      }, mimeType, 0.95);
      return;
    }

    // 3. Fallback to Server API for Vector PDF
    const res = await fetch("/api/mermaid2img", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        diagram: source,
        format: fmt,
        quality: quality,
        theme: Studio.elements.themeSelect.value,
        filename: filename,
        padding: Studio.config.padding,
      }),
    });

    const data = await res.json();
    if (!res.ok || !data.success) {
      throw new Error(data.error || "Export failed on server.");
    }

    window.location.href = data.download_url;
    showToast(`Downloaded ${data.filename}`);
  } catch (err) {
    showToast("Export error: " + err.message);
  } finally {
    btn.innerHTML = originalText;
    btn.disabled = false;
  }
}

function triggerBlobDownload(blob, filename) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}

// ── Video Studio ──────────────────────────────────────────────────────
function initVideoStudio() {
  const modal = Studio.elements.videoModal;
  const openBtn = Studio.elements.openVideoStudioBtn;
  const closeBtn = Studio.elements.closeVideoBtn;
  const playBtn = Studio.elements.vsPlayBtn;
  const replayBtn = Studio.elements.vsReplayBtn;
  const scrubber = Studio.elements.vsScrubber;

  openBtn.addEventListener("click", () => {
    modal.classList.add("active");
    Studio.video.isOpen = true;
    prepareVideoSession();
  });

  closeBtn.addEventListener("click", closeVideoStudio);

  playBtn.addEventListener("click", toggleVideoPlayback);
  replayBtn.addEventListener("click", replayVideo);

  document.getElementById("vs-step-back-btn").addEventListener("click", () => stepVideo(-1));
  document.getElementById("vs-step-fwd-btn").addEventListener("click", () => stepVideo(1));

  scrubber.addEventListener("pointerdown", () => {
    Studio.video.isScrubbing = true;
    if (Studio.video.isPlaying) stopVideoPlayback();
  });
  scrubber.addEventListener("input", (e) => {
    const progress = Number(e.target.value) / 1000;
    Studio.video.currentTime = progress * Studio.video.duration;
    renderVideoFrame(progress);
  });
  window.addEventListener("pointerup", () => {
    Studio.video.isScrubbing = false;
  });

  document.querySelectorAll(".vs-insp-tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      document.querySelectorAll(".vs-insp-tab").forEach((t) => {
        t.classList.remove("active");
        t.setAttribute("aria-selected", "false");
      });
      document.querySelectorAll(".vs-tab-panel").forEach((p) => p.classList.remove("active"));
      tab.classList.add("active");
      tab.setAttribute("aria-selected", "true");
      const targetPanel = document.getElementById(`vs-panel-${tab.dataset.tab}`);
      if (targetPanel) targetPanel.classList.add("active");
    });
  });

  document.querySelectorAll(".vs-motion-card").forEach((card) => {
    card.addEventListener("click", () => {
      document.querySelectorAll(".vs-motion-card").forEach((c) => c.classList.remove("active"));
      card.classList.add("active");
      const input = card.querySelector("input");
      if (!input) return;
      Studio.video.direction = input.value;
      const label = card.querySelector(".vs-card-label");
      if (Studio.elements.vsMotionBadge && label) {
        Studio.elements.vsMotionBadge.textContent = label.textContent.trim();
      }
      syncCustomDrawMode(input.value === "custom" && Studio.video.customPath.length < 2);
      seekVideo(Studio.video.currentTime);
    });
  });

  initCustomPathDrawing();

  const drawBtn = document.getElementById("vs-draw-path-btn");
  const clearBtn = document.getElementById("vs-clear-path-btn");
  if (drawBtn) {
    drawBtn.addEventListener("click", () => {
      Studio.video.direction = "custom";
      syncCustomDrawMode(true);
      seekVideo(0);
    });
  }
  if (clearBtn) {
    clearBtn.addEventListener("click", () => {
      Studio.video.customPath = [];
      Studio.video.customPathPlay = [];
      syncCustomDrawMode(true);
      drawCustomPathOverlay();
      seekVideo(0);
    });
  }

  document.querySelectorAll(".vs-bg-swatch[data-bg]").forEach((swatch) => {
    swatch.addEventListener("click", () => {
      setVideoBackground(swatch.dataset.bg);
    });
  });

  document.querySelectorAll("#vs-bg-color, #vs-bg-color-inline, #vs-bg-color-motion").forEach((bgColor) => {
    bgColor.addEventListener("input", (e) => {
      setVideoBackground("custom", e.target.value);
    });
  });

  const colorA = document.getElementById("vs-bg-color-a");
  const colorB = document.getElementById("vs-bg-color-b");
  if (colorA) {
    colorA.addEventListener("input", (e) => {
      Studio.video.bgColor = e.target.value;
      setVideoBackground("blend");
    });
  }
  if (colorB) {
    colorB.addEventListener("input", (e) => {
      Studio.video.bgColorB = e.target.value;
      setVideoBackground("blend");
    });
  }
  document.querySelectorAll("[data-bg-style]").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("[data-bg-style]").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      Studio.video.bgStyle = btn.dataset.bgStyle;
      if (Studio.video.bg === "custom" || Studio.video.bg === "blend") setVideoBackground("blend");
      else if (Studio.video.svgImage) seekVideo(Studio.video.currentTime);
    });
  });

  const zoomSlider = document.getElementById("vs-zoom-slider");
  if (zoomSlider) {
    zoomSlider.addEventListener("input", (e) => {
      Studio.video.lookZoom = parseFloat(e.target.value);
      const label = document.getElementById("vs-zoom-val");
      if (label) label.textContent = `${Studio.video.lookZoom.toFixed(2)}x`;
      if (Studio.video.svgImage) seekVideo(Studio.video.currentTime);
    });
  }
  document.querySelectorAll("[data-fx]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const key = btn.dataset.fx;
      if (key === "vignette") Studio.video.vignette = !Studio.video.vignette;
      if (key === "halo") Studio.video.halo = !Studio.video.halo;
      if (key === "grid") {
        Studio.video.showGrid = !Studio.video.showGrid;
        const grid = document.getElementById("vs-grid-overlay");
        if (grid) grid.classList.toggle("hidden", !Studio.video.showGrid);
      }
      btn.classList.toggle("active", key === "vignette" ? Studio.video.vignette : key === "halo" ? Studio.video.halo : Studio.video.showGrid);
      if (Studio.video.svgImage) seekVideo(Studio.video.currentTime);
    });
  });
  document.querySelectorAll("[data-ease]").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("[data-ease]").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      Studio.video.ease = btn.dataset.ease;
      if (Studio.video.svgImage) seekVideo(Studio.video.currentTime);
    });
  });

  document.querySelectorAll(".vs-aspect-card").forEach((card) => {
    card.addEventListener("click", () => {
      document.querySelectorAll(".vs-aspect-card").forEach((c) => c.classList.remove("active"));
      card.classList.add("active");
      const input = card.querySelector("input");
      if (!input) return;
      Studio.video.aspect = input.value;
      Studio.video.width = parseInt(input.dataset.width, 10);
      Studio.video.height = parseInt(input.dataset.height, 10);
      Studio.elements.vsCanvas.width = Studio.video.width;
      Studio.elements.vsCanvas.height = Studio.video.height;
      const container = document.getElementById("vs-player-container");
      if (container) {
        container.className = `vs-player-container aspect-${Studio.video.aspect.replace(":", "-")}${Studio.video.drawing ? " drawing" : ""}`;
        container.dataset.bg = Studio.video.bg === "custom" ? "custom" : Studio.video.bg;
        if (Studio.video.bg === "custom") container.style.background = Studio.video.bgColor;
      }
      updateSpecPill();
      seekVideo(Studio.video.currentTime);
    });
  });

  const durSlider = document.getElementById("vs-duration-slider");
  if (durSlider) {
    durSlider.addEventListener("input", (e) => {
      Studio.video.duration = parseFloat(e.target.value);
      document.getElementById("vs-duration-val").textContent = `${Studio.video.duration.toFixed(1)}s`;
      if (Studio.video.currentTime > Studio.video.duration) {
        Studio.video.currentTime = Studio.video.duration;
      }
      seekVideo(Studio.video.currentTime);
    });
  }

  document.querySelectorAll(".vs-pill-btn[data-speed]").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".vs-pill-btn[data-speed]").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      Studio.video.speed = parseFloat(btn.dataset.speed);
    });
  });

  const holdSelect = document.getElementById("vs-hold-end");
  if (holdSelect) {
    Studio.video.holdEnd = parseFloat(holdSelect.value) || 2;
    holdSelect.addEventListener("change", (e) => {
      Studio.video.holdEnd = parseFloat(e.target.value) || 2;
      seekVideo(Studio.video.currentTime);
    });
  }

  if (Studio.elements.vsGuidesToggle && Studio.elements.vsSafeArea) {
    Studio.elements.vsGuidesToggle.addEventListener("click", () => {
      Studio.elements.vsSafeArea.classList.toggle("hidden");
      Studio.elements.vsGuidesToggle.classList.toggle(
        "active",
        !Studio.elements.vsSafeArea.classList.contains("hidden")
      );
    });
  }

  if (Studio.elements.vsLoopToggle) {
    Studio.elements.vsLoopToggle.addEventListener("click", () => {
      Studio.video.loop = !Studio.video.loop;
      Studio.elements.vsLoopToggle.classList.toggle("active", Studio.video.loop);
    });
  }

  document.getElementById("vs-reset-camera-btn").addEventListener("click", () => {
    stopVideoPlayback();
    seekVideo(0);
  });

  Studio.elements.vsStartRenderBtn.addEventListener("click", executeVideoExport);

  window.addEventListener("keydown", (e) => {
    if (!Studio.video.isOpen) return;
    if (e.target && (e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA" || e.target.tagName === "SELECT")) {
      return;
    }
    if (e.key === "Escape") {
      closeVideoStudio();
    } else if (e.code === "Space") {
      e.preventDefault();
      toggleVideoPlayback();
    } else if (e.key === "ArrowLeft") {
      e.preventDefault();
      stepVideo(e.shiftKey ? -10 : -1);
    } else if (e.key === "ArrowRight") {
      e.preventDefault();
      stepVideo(e.shiftKey ? 10 : 1);
    } else if (e.key === "Home") {
      e.preventDefault();
      seekVideo(0);
    } else if (e.key === "End") {
      e.preventDefault();
      seekVideo(Studio.video.duration);
    } else if (e.key.toLowerCase() === "l") {
      Studio.elements.vsLoopToggle && Studio.elements.vsLoopToggle.click();
    } else if (e.key.toLowerCase() === "g") {
      Studio.elements.vsGuidesToggle && Studio.elements.vsGuidesToggle.click();
    } else if (e.key.toLowerCase() === "r") {
      stopVideoPlayback();
      seekVideo(0);
    }
  });
}

function closeVideoStudio() {
  Studio.elements.videoModal.classList.remove("active");
  Studio.video.isOpen = false;
  stopVideoPlayback();
}

function updateSpecPill() {
  const format = (document.getElementById("vs-export-format") || {}).value || "mp4";
  if (Studio.elements.vsSpecPill) {
    Studio.elements.vsSpecPill.textContent =
      `${Studio.video.width}×${Studio.video.height} · ${Studio.video.fps} fps · ${format.toUpperCase()}`;
  }
}

function videoProgress() {
  return Studio.video.duration > 0 ? Studio.video.currentTime / Studio.video.duration : 0;
}

function seekVideo(time) {
  Studio.video.currentTime = Ease.clamp(time, 0, Studio.video.duration);
  renderVideoFrame(videoProgress());
}

function stepVideo(frames) {
  if (Studio.video.isPlaying) stopVideoPlayback();
  seekVideo(Studio.video.currentTime + frames / Studio.video.fps);
}

function replayVideo() {
  Studio.video.currentTime = 0;
  renderVideoFrame(0);
  if (!Studio.video.isPlaying) toggleVideoPlayback();
}

function prepareVideoSession() {
  const host = Studio.elements.renderHost;
  const svg = host.querySelector("svg");
  if (!svg) {
    showToast("Render a diagram first");
    return;
  }

  Studio.video.waypoints = collectCameraWaypoints(svg);
  updateSpecPill();

  const svgData = new XMLSerializer().serializeToString(svg);
  const img = new Image();
  img.onload = () => {
    Studio.video.svgImage = img;
    seekVideo(Studio.video.currentTime || 0);
  };
  img.src = "data:image/svg+xml;base64," + btoa(unescape(encodeURIComponent(svgData)));
}

function collectCameraWaypoints(svg) {
  const nodes = Array.from(svg.querySelectorAll(".node"));
  let box;
  try {
    box = svg.getBBox();
  } catch {
    return null;
  }
  if (!box || !box.width || !box.height) return null;

  const points = nodes.map((node) => {
    let b;
    try {
      b = node.getBBox();
    } catch {
      return null;
    }
    return {
      nx: (b.x + b.width / 2 - box.x) / box.width,
      ny: (b.y + b.height / 2 - box.y) / box.height,
      label: (node.textContent || "").replace(/\s+/g, " ").trim(),
    };
  }).filter(Boolean);

  if (!points.length) return null;

  const origin = points.find((p) => /gateway|client|edge|origin|start|waf|kong|web/i.test(p.label)) || points[0];
  const domain = points.find((p) => p !== origin && /service|domain|order|user|auth|core|engine/i.test(p.label))
    || points[Math.floor(points.length * 0.45)];
  const ordered = [...points].sort((a, b) => a.ny - b.ny || a.nx - b.nx);

  return { origin, domain, nodes: ordered };
}

function toggleVideoPlayback() {
  if (Studio.video.isPlaying) {
    stopVideoPlayback();
    return;
  }

  if (Studio.video.currentTime >= Studio.video.duration - 0.0001) {
    Studio.video.currentTime = 0;
  }

  Studio.video.isPlaying = true;
  Studio.elements.vsPlayIcon.textContent = "❚❚";

  let lastTimestamp = performance.now();
  const tick = (now) => {
    if (!Studio.video.isPlaying) return;
    const delta = Math.min(0.05, (now - lastTimestamp) / 1000);
    lastTimestamp = now;

    Studio.video.currentTime += delta * Studio.video.speed;
    if (Studio.video.currentTime >= Studio.video.duration) {
      if (Studio.video.loop) {
        Studio.video.currentTime = 0;
      } else {
        Studio.video.currentTime = Studio.video.duration;
        renderVideoFrame(1);
        stopVideoPlayback();
        return;
      }
    }

    renderVideoFrame(videoProgress());
    Studio.video.animFrameId = requestAnimationFrame(tick);
  };
  Studio.video.animFrameId = requestAnimationFrame(tick);
}

function stopVideoPlayback() {
  Studio.video.isPlaying = false;
  if (Studio.elements.vsPlayIcon) Studio.elements.vsPlayIcon.textContent = "▶";
  if (Studio.video.animFrameId) {
    cancelAnimationFrame(Studio.video.animFrameId);
    Studio.video.animFrameId = null;
  }
}

// ── Easing & Camera Mathematics ──────────────────────────────────────
const Ease = {
  easeInOutCubic: (t) => t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2,
  easeInOutQuint: (t) => t < 0.5 ? 16 * Math.pow(t, 5) : 1 - Math.pow(-2 * t + 2, 5) / 2,
  easeOutCubic: (t) => 1 - Math.pow(1 - t, 3),
  lerp: (a, b, t) => a + (b - a) * t,
  clamp: (v, min, max) => Math.min(Math.max(v, min), max),
  qbez: (a, b, c, t) => {
    const u = 1 - t;
    return u * u * a + 2 * u * t * b + t * t * c;
  },
};

function travelProgress(progress) {
  const holdFrac = Ease.clamp(Studio.video.holdEnd / Math.max(Studio.video.duration, 0.001), 0.08, 0.32);
  const introFrac = 0.07;
  return Ease.clamp((progress - introFrac) / (1 - introFrac - holdFrac), 0, 1);
}

function focusOffset(nx, ny, imgW, imgH) {
  return {
    x: -((nx - 0.5) * imgW),
    y: -((ny - 0.5) * imgH),
  };
}

function setVideoBackground(name, customHex) {
  Studio.video.bg = name;
  if ((name === "custom" || name === "blend") && customHex) {
    Studio.video.bgColor = customHex;
  }

  document.querySelectorAll(".vs-bg-swatch[data-bg]").forEach((el) => {
    el.classList.toggle("active", el.dataset.bg === name);
  });
  document.querySelectorAll(".vs-bg-custom").forEach((el) => {
    el.classList.toggle("active", name === "custom" || name === "blend");
  });

  const player = document.getElementById("vs-player-container");
  if (player) {
    player.dataset.bg = name;
    player.style.background = previewBackgroundCss();
  }

  if (Studio.video.svgImage) seekVideo(Studio.video.currentTime);
}

function previewBackgroundCss() {
  if (Studio.video.bg === "aurora") return "#0c0c0c";
  const pair = currentBgPair();
  if (Studio.video.bgStyle === "solid") return pair[0];
  return `linear-gradient(135deg, ${pair[0]}, ${pair[1]})`;
}

function hexLuma(hex) {
  const raw = String(hex || "#000000").replace("#", "");
  if (raw.length < 6) return 0;
  const r = parseInt(raw.slice(0, 2), 16);
  const g = parseInt(raw.slice(2, 4), 16);
  const b = parseInt(raw.slice(4, 6), 16);
  return (r * 299 + g * 587 + b * 114) / 1000;
}

function isLightVideoBackground() {
  if (Studio.video.bg === "paper") return true;
  if (Studio.video.bg === "custom" || Studio.video.bg === "blend") {
    return hexLuma(Studio.video.bgColor) > 168 || hexLuma(Studio.video.bgColorB) > 168;
  }
  return false;
}

const VIDEO_BG_PRESETS = {
  void: ["#050508", "#050508"],
  slate: ["#1e293b", "#0f172a"],
  sunset: ["#2b1055", "#7597de"],
  ember: ["#3b0d0c", "#c2410c"],
  forest: ["#052e16", "#14532d"],
  paper: ["#f8fafc", "#e2e8f0"],
};

function currentBgPair() {
  if (Studio.video.bg === "custom" || Studio.video.bg === "blend") {
    return [Studio.video.bgColor || "#050508", Studio.video.bgColorB || "#2b1055"];
  }
  return VIDEO_BG_PRESETS[Studio.video.bg] || VIDEO_BG_PRESETS.void;
}

function fillCanvasPair(ctx, w, h, a, b) {
  if (Studio.video.bgStyle === "solid" || a === b) {
    ctx.fillStyle = a;
    ctx.fillRect(0, 0, w, h);
    return;
  }
  const grad = ctx.createLinearGradient(0, 0, w, h);
  grad.addColorStop(0, a);
  grad.addColorStop(1, b);
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, w, h);
}

function paintVideoBackground(ctx, w, h) {
  if (Studio.video.bg === "aurora") {
    ctx.fillStyle = "#0c0c0c";
    ctx.fillRect(0, 0, w, h);
    const a = ctx.createRadialGradient(w * 0.12, h * 0.18, 0, w * 0.12, h * 0.18, w * 0.55);
    a.addColorStop(0, "rgba(255, 51, 0, 0.22)");
    a.addColorStop(1, "rgba(255, 51, 0, 0)");
    ctx.fillStyle = a;
    ctx.fillRect(0, 0, w, h);
    const b = ctx.createRadialGradient(w * 0.88, h * 0.82, 0, w * 0.88, h * 0.82, w * 0.5);
    b.addColorStop(0, "rgba(0, 112, 243, 0.2)");
    b.addColorStop(1, "rgba(0, 112, 243, 0)");
    ctx.fillStyle = b;
    ctx.fillRect(0, 0, w, h);
    return;
  }
  const [c0, c1] = currentBgPair();
  fillCanvasPair(ctx, w, h, c0, c1);
}

function selectCustomMotion() {
  Studio.video.direction = "custom";
  document.querySelectorAll(".vs-motion-card").forEach((card) => {
    const input = card.querySelector("input");
    const on = input && input.value === "custom";
    card.classList.toggle("active", on);
    if (input) input.checked = on;
  });
  if (Studio.elements.vsMotionBadge) Studio.elements.vsMotionBadge.textContent = "Custom path";
  syncCustomDrawMode(true);
}

function initCustomPathDrawing() {
  const overlay = document.getElementById("vs-draw-overlay");
  if (!overlay) return;

  const addPoint = (e) => {
    const point = clientToDiagramNorm(e.clientX, e.clientY);
    if (!point) return;
    const path = Studio.video.customPath;
    const last = path[path.length - 1];
    if (last && Math.hypot(point.nx - last.nx, point.ny - last.ny) < 0.0018) return;
    path.push(point);
    drawCustomPathOverlay();
  };

  overlay.addEventListener("pointerdown", (e) => {
    if (Studio.video.direction !== "custom") selectCustomMotion();
    e.preventDefault();
    overlay.setPointerCapture(e.pointerId);
    if (Studio.video.isPlaying) stopVideoPlayback();
    Studio.video.isDrawingStroke = true;
    Studio.video.drawing = true;
    Studio.video.currentTime = 0;
    Studio.video.customPath = [];
    Studio.video.customPathPlay = [];
    const player = document.getElementById("vs-player-container");
    if (player) player.classList.add("drawing", "custom-path");
    renderVideoFrame(0);
    addPoint(e);
  });

  overlay.addEventListener("pointermove", (e) => {
    if (!Studio.video.isDrawingStroke) return;
    addPoint(e);
  });

  const finishStroke = () => {
    if (!Studio.video.isDrawingStroke) return;
    Studio.video.isDrawingStroke = false;
    Studio.video.customPathPlay = buildPlayPath(Studio.video.customPath);
    Studio.video.drawing = false;
    const hint = document.getElementById("vs-draw-hint");
    if (hint) hint.classList.add("hidden");
    Studio.video.currentTime = 0;
    renderVideoFrame(0);
    drawCustomPathOverlay();
  };

  overlay.addEventListener("pointerup", finishStroke);
  overlay.addEventListener("pointercancel", finishStroke);
}

function syncCustomDrawMode(enableDraw) {
  const tools = document.getElementById("vs-custom-tools");
  const hint = document.getElementById("vs-draw-hint");
  const player = document.getElementById("vs-player-container");
  const isCustom = Studio.video.direction === "custom";

  if (tools) tools.classList.toggle("hidden", !isCustom);
  Studio.video.drawing = Boolean(isCustom && enableDraw);
  if (player) {
    player.classList.toggle("drawing", Studio.video.drawing);
    player.classList.toggle("custom-path", isCustom);
  }
  if (hint) {
    hint.classList.toggle("hidden", !isCustom);
    hint.textContent = "Draw on the diagram";
  }
  drawCustomPathOverlay();
}

function getVideoLayout() {
  const canvas = Studio.elements.vsCanvas;
  const img = Studio.video.svgImage;
  if (!canvas || !img) return null;
  const w = canvas.width;
  const h = canvas.height;
  const imgW = img.width || 800;
  const imgH = img.height || 600;
  const baseScale = Math.min((w * 0.78) / imgW, (h * 0.78) / imgH);
  return { canvas, w, h, imgW, imgH, baseScale };
}

function mapClientToCanvasPx(clientX, clientY) {
  const overlay = document.getElementById("vs-draw-overlay") || Studio.elements.vsCanvas;
  const layout = getVideoLayout();
  if (!overlay || !layout) return null;
  const rect = overlay.getBoundingClientRect();
  const scale = Math.min(rect.width / layout.w, rect.height / layout.h);
  const dispW = layout.w * scale;
  const dispH = layout.h * scale;
  const left = rect.left + (rect.width - dispW) / 2;
  const top = rect.top + (rect.height - dispH) / 2;
  return {
    x: ((clientX - left) / dispW) * layout.w,
    y: ((clientY - top) / dispH) * layout.h,
  };
}

function activeCamera(progress, imgW, imgH) {
  if (Studio.video.drawing || Studio.video.isDrawingStroke) {
    return { camZoom: 1, camPanX: 0, camPanY: 0 };
  }
  return computeCamera(progress, imgW, imgH);
}

function clientToDiagramNorm(clientX, clientY) {
  const layout = getVideoLayout();
  const px = mapClientToCanvasPx(clientX, clientY);
  if (!layout || !px) return null;
  const cam = activeCamera(videoProgress(), layout.imgW, layout.imgH);
  const scale = layout.baseScale * cam.camZoom;
  const nx = ((px.x - layout.w / 2) / scale - cam.camPanX) / layout.imgW + 0.5;
  const ny = ((px.y - layout.h / 2) / scale - cam.camPanY) / layout.imgH + 0.5;
  return { nx: Ease.clamp(nx, -0.05, 1.05), ny: Ease.clamp(ny, -0.05, 1.05) };
}

function diagramNormToCanvas(nx, ny) {
  const layout = getVideoLayout();
  if (!layout) return null;
  const cam = activeCamera(videoProgress(), layout.imgW, layout.imgH);
  const scale = layout.baseScale * cam.camZoom;
  return {
    x: layout.w / 2 + ((nx - 0.5) * layout.imgW + cam.camPanX) * scale,
    y: layout.h / 2 + ((ny - 0.5) * layout.imgH + cam.camPanY) * scale,
  };
}

function chaikinSmooth(points, iterations) {
  let pts = points.slice();
  for (let n = 0; n < iterations; n++) {
    if (pts.length < 2) break;
    const next = [pts[0]];
    for (let i = 0; i < pts.length - 1; i++) {
      const a = pts[i];
      const b = pts[i + 1];
      next.push({ nx: a.nx * 0.75 + b.nx * 0.25, ny: a.ny * 0.75 + b.ny * 0.25 });
      next.push({ nx: a.nx * 0.25 + b.nx * 0.75, ny: a.ny * 0.25 + b.ny * 0.75 });
    }
    next.push(pts[pts.length - 1]);
    pts = next;
  }
  return pts;
}

function catmullRom(p0, p1, p2, p3, t) {
  const t2 = t * t;
  const t3 = t2 * t;
  return {
    nx: 0.5 * ((2 * p1.nx) + (-p0.nx + p2.nx) * t + (2 * p0.nx - 5 * p1.nx + 4 * p2.nx - p3.nx) * t2 + (-p0.nx + 3 * p1.nx - 3 * p2.nx + p3.nx) * t3),
    ny: 0.5 * ((2 * p1.ny) + (-p0.ny + p2.ny) * t + (2 * p0.ny - 5 * p1.ny + 4 * p2.ny - p3.ny) * t2 + (-p0.ny + 3 * p1.ny - 3 * p2.ny + p3.ny) * t3),
  };
}

function buildPlayPath(raw) {
  if (!raw || raw.length < 2) return raw ? raw.slice() : [];
  const smoothed = chaikinSmooth(raw, 2);
  const dense = [];
  for (let i = 0; i < smoothed.length - 1; i++) {
    const p0 = smoothed[Math.max(0, i - 1)];
    const p1 = smoothed[i];
    const p2 = smoothed[i + 1];
    const p3 = smoothed[Math.min(smoothed.length - 1, i + 2)];
    for (let s = 0; s < 8; s++) dense.push(catmullRom(p0, p1, p2, p3, s / 8));
  }
  dense.push(smoothed[smoothed.length - 1]);
  return resamplePath(dense, 180);
}

function applyPathEase(u) {
  if (Studio.video.ease === "linear") return u;
  if (Studio.video.ease === "cubic") return Ease.easeInOutCubic(u);
  return Ease.easeInOutQuint(u);
}

function resamplePath(points, count) {
  if (!points || points.length < 2) return points ? points.slice() : [];
  const segs = [0];
  for (let i = 1; i < points.length; i++) {
    segs.push(segs[i - 1] + Math.hypot(points[i].nx - points[i - 1].nx, points[i].ny - points[i - 1].ny));
  }
  const total = segs[segs.length - 1];
  if (total <= 0) return [points[0]];

  const out = [];
  let cursor = 0;
  for (let i = 0; i < count; i++) {
    const target = (i / (count - 1)) * total;
    while (cursor < segs.length - 2 && segs[cursor + 1] < target) cursor++;
    const span = segs[cursor + 1] - segs[cursor] || 1;
    const t = (target - segs[cursor]) / span;
    out.push({
      nx: Ease.lerp(points[cursor].nx, points[cursor + 1].nx, t),
      ny: Ease.lerp(points[cursor].ny, points[cursor + 1].ny, t),
    });
  }
  return out;
}

function drawCustomPathOverlay() {
  const overlay = document.getElementById("vs-draw-overlay");
  if (!overlay) return;
  const ctx = overlay.getContext("2d");
  if (!ctx) return;

  const canvas = Studio.elements.vsCanvas;
  if (canvas) {
    overlay.width = canvas.width;
    overlay.height = canvas.height;
  }
  ctx.clearRect(0, 0, overlay.width, overlay.height);

  const path = Studio.video.customPath;
  if (!path.length || Studio.video.direction !== "custom") return;

  const pts = path.map((p) => diagramNormToCanvas(p.nx, p.ny)).filter(Boolean);
  if (pts.length < 1) return;

  ctx.lineJoin = "round";
  ctx.lineCap = "round";
  ctx.strokeStyle = "rgba(255, 51, 0, 0.9)";
  ctx.lineWidth = Math.max(3, overlay.width / 420);
  ctx.beginPath();
  ctx.moveTo(pts[0].x, pts[0].y);
  for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i].x, pts[i].y);
  ctx.stroke();

  const drawDot = (pt, fill) => {
    ctx.beginPath();
    ctx.fillStyle = fill;
    ctx.arc(pt.x, pt.y, Math.max(5, overlay.width / 280), 0, Math.PI * 2);
    ctx.fill();
  };
  drawDot(pts[0], "#22c55e");
  drawDot(pts[pts.length - 1], "#ff3300");

  if (!Studio.video.drawing && Studio.video.customPathPlay.length > 1) {
    const t = travelProgress(videoProgress());
    const play = Studio.video.customPathPlay;
    const idx = Math.round(t * (play.length - 1));
    const head = diagramNormToCanvas(play[idx].nx, play[idx].ny);
    if (head) drawDot(head, "#ffffff");
  }
}

function computeCamera(progress, imgW, imgH) {
  const dir = Studio.video.direction;
  const t = applyPathEase(travelProgress(progress));
  const pullback = Ease.easeInOutCubic(progress);
  const z = Studio.video.lookZoom || 1.4;
  const wp = Studio.video.waypoints;
  const origin = wp && wp.origin ? wp.origin : { nx: 0.22, ny: 0.18 };
  const domain = wp && wp.domain ? wp.domain : { nx: 0.52, ny: 0.48 };
  const mid = focusOffset(domain.nx, domain.ny, imgW, imgH);

  let camZoom = 1;
  let camPanX = 0;
  let camPanY = 0;

  if (dir === "ken_burns") {
    camZoom = Ease.lerp(1.0, z, Math.sin(progress * Math.PI) * 0.55);
    camPanX = Ease.qbez(0, mid.x * 0.22, 0, t);
    camPanY = Ease.qbez(0, mid.y * 0.18, 0, t);
  } else if (dir === "pan_lr") {
    camZoom = Ease.lerp(1.0, z, 1 - Math.abs(progress - 0.5) * 2 * 0.35);
    camPanX = Ease.lerp(imgW * 0.16, -imgW * 0.16, t);
  } else if (dir === "pan_rl") {
    camZoom = Ease.lerp(1.0, z, 1 - Math.abs(progress - 0.5) * 2 * 0.35);
    camPanX = Ease.lerp(-imgW * 0.16, imgW * 0.16, t);
  } else if (dir === "pan_tb") {
    camZoom = Ease.lerp(1.0, z, 1 - Math.abs(progress - 0.5) * 2 * 0.35);
    camPanY = Ease.lerp(imgH * 0.16, -imgH * 0.16, t);
  } else if (dir === "pan_bt") {
    camZoom = Ease.lerp(1.0, z, 1 - Math.abs(progress - 0.5) * 2 * 0.35);
    camPanY = Ease.lerp(-imgH * 0.16, imgH * 0.16, t);
  } else if (dir === "node_walkthrough") {
    const nodes = (wp && wp.nodes && wp.nodes.length) ? wp.nodes : [origin, domain, { nx: 0.5, ny: 0.5 }];
    const maxIndex = Math.max(nodes.length - 1, 1);
    const raw = t * maxIndex;
    const i0 = Math.floor(raw);
    const i1 = Math.min(i0 + 1, nodes.length - 1);
    const local = Ease.easeInOutCubic(raw - i0);
    const a = nodes[i0];
    const b = nodes[i1];
    const focus = focusOffset(
      Ease.lerp(a.nx, b.nx, local),
      Ease.lerp(a.ny, b.ny, local),
      imgW,
      imgH
    );
    const settle = Ease.clamp((progress - 0.78) / 0.22, 0, 1);
    camZoom = Ease.lerp(z, 1.0, Ease.easeInOutCubic(settle));
    camPanX = Ease.lerp(focus.x, 0, Ease.easeInOutCubic(settle));
    camPanY = Ease.lerp(focus.y, 0, Ease.easeInOutCubic(settle));
  } else if (dir === "custom") {
    const following = Studio.video.isPlaying || Studio.video.isScrubbing;
    const pts = Studio.video.customPathPlay.length > 1 ? Studio.video.customPathPlay : Studio.video.customPath;
    if (!following || Studio.video.drawing || Studio.video.isDrawingStroke || pts.length < 2) {
      camZoom = 1;
      camPanX = 0;
      camPanY = 0;
    } else {
      const raw = t * (pts.length - 1);
      const i0 = Math.floor(raw);
      const i1 = Math.min(i0 + 1, pts.length - 1);
      const local = raw - i0;
      const focus = focusOffset(
        Ease.lerp(pts[i0].nx, pts[i1].nx, local),
        Ease.lerp(pts[i0].ny, pts[i1].ny, local),
        imgW,
        imgH
      );
      camZoom = z;
      camPanX = focus.x;
      camPanY = focus.y;
    }
  }

  return { camZoom, camPanX, camPanY };
}

function renderVideoFrame(progress) {
  const canvas = Studio.elements.vsCanvas;
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  const img = Studio.video.svgImage;
  if (!ctx || !img) return;

  const w = canvas.width;
  const h = canvas.height;
  const imgW = img.width || 800;
  const imgH = img.height || 600;
  const layout = getVideoLayout();
  const baseScale = layout ? layout.baseScale : Math.min((w * 0.78) / imgW, (h * 0.78) / imgH);
  const { camZoom, camPanX, camPanY } = computeCamera(progress, imgW, imgH);

  paintVideoBackground(ctx, w, h);

  const light = isLightVideoBackground();
  if (Studio.video.halo && !light) {
    const halo = ctx.createRadialGradient(w / 2, h / 2, 24, w / 2, h / 2, Math.max(w, h) * 0.42);
    halo.addColorStop(0, "rgba(255, 255, 255, 0.05)");
    halo.addColorStop(1, "rgba(255, 255, 255, 0)");
    ctx.fillStyle = halo;
    ctx.fillRect(0, 0, w, h);
  }

  ctx.save();
  ctx.translate(w / 2, h / 2);
  ctx.scale(baseScale * camZoom, baseScale * camZoom);
  ctx.translate(camPanX, camPanY);
  ctx.shadowColor = light ? "rgba(15, 23, 42, 0.16)" : "rgba(0, 0, 0, 0.45)";
  ctx.shadowBlur = 24;
  ctx.shadowOffsetY = 10;
  ctx.drawImage(img, -imgW / 2, -imgH / 2, imgW, imgH);
  ctx.restore();

  if (Studio.video.vignette) {
    const vignette = ctx.createRadialGradient(w / 2, h / 2, Math.min(w, h) * 0.38, w / 2, h / 2, Math.max(w, h) * 0.78);
    vignette.addColorStop(0, "rgba(0,0,0,0)");
    vignette.addColorStop(1, light ? "rgba(0,0,0,0.12)" : "rgba(0,0,0,0.28)");
    ctx.fillStyle = vignette;
    ctx.fillRect(0, 0, w, h);
  }

  if (Studio.elements.vsScrubber && !Studio.video.isScrubbing) {
    Studio.elements.vsScrubber.value = String(Math.round(progress * 1000));
  }
  if (Studio.elements.vsScrubberProgress) {
    Studio.elements.vsScrubberProgress.style.width = `${progress * 100}%`;
  }
  updateVideoHUD();
  drawCustomPathOverlay();
}

function updateVideoHUD() {
  const cur = Studio.video.currentTime;
  const total = Studio.video.duration;
  const frame = Math.round(cur * Studio.video.fps);
  const totalFrames = Math.max(1, Math.round(total * Studio.video.fps));
  if (Studio.elements.vsHudTime) {
    Studio.elements.vsHudTime.textContent = `${formatTimecode(cur)} / ${formatTimecode(total)}`;
  }
  if (Studio.elements.vsHudFrames) {
    Studio.elements.vsHudFrames.textContent = `Frame ${frame} / ${totalFrames} @ ${Studio.video.fps}fps`;
  }
}

async function executeVideoExport() {
  const source = Studio.elements.editorInput.value.trim();
  if (!source) return;

  const btn = Studio.elements.vsStartRenderBtn;
  const progressCard = Studio.elements.vsProgressCard;
  const fill = Studio.elements.vsProgressFill;
  const percentText = Studio.elements.vsProgressPercent;

  btn.disabled = true;
  progressCard.style.display = "flex";
  fill.style.width = "10%";
  percentText.textContent = "10%";

  const format = document.getElementById("vs-export-format").value;
  const quality = document.getElementById("vs-resolution-quality").value;
  const filename = document.getElementById("vs-filename-input").value.trim() || `mermaid-diagram-video.${format}`;

  // Client-Side Canvas MediaRecorder Fast-Path
  if (typeof MediaRecorder !== "undefined" && (format === "webm" || format === "mp4")) {
    try {
      const canvas = Studio.elements.vsCanvas;
      const stream = canvas.captureStream(Studio.video.fps);
      const mime = MediaRecorder.isTypeSupported("video/webm;codecs=vp9")
        ? "video/webm;codecs=vp9"
        : "video/webm";

      const recorder = new MediaRecorder(stream, { mimeType: mime });
      const chunks = [];

      recorder.ondataavailable = (e) => {
        if (e.data && e.data.size > 0) chunks.push(e.data);
      };

      recorder.onstop = () => {
        const blob = new Blob(chunks, { type: mime });
        triggerBlobDownload(blob, filename.replace(/\.mp4$/, ".webm"));
        showToast("Video exported successfully!");
        btn.disabled = false;
        progressCard.style.display = "none";
      };

      recorder.start();

      // Render frames through the timeline
      const totalFrames = Math.round(Studio.video.duration * Studio.video.fps);
      for (let f = 0; f <= totalFrames; f++) {
        const progress = f / totalFrames;
        Studio.video.currentTime = progress * Studio.video.duration;
        renderVideoFrame(progress);
        fill.style.width = `${Math.round(progress * 100)}%`;
        percentText.textContent = `${Math.round(progress * 100)}%`;
        await new Promise((r) => setTimeout(r, 1000 / Studio.video.fps));
      }

      recorder.stop();
      return;
    } catch (e) {
      console.warn("Client-side video recording fallback to server:", e);
    }
  }

  // Server-side Playwright + FFmpeg Pipeline
  const payload = {
    diagram: source,
    direction: Studio.video.direction,
    speed: Studio.video.speed,
    duration: Studio.video.duration,
    aspect: Studio.video.aspect,
    format: format,
    quality: quality,
    fps: Studio.video.fps,
    filename: filename,
    hold_seconds: Studio.video.holdEnd,
    background: Studio.video.bg === "custom" ? Studio.video.bgColor : Studio.video.bg,
    async: true,
  };

  try {
    const res = await fetch("/api/mermaid2video", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok || !data.job_id) {
      throw new Error(data.error || "Video render failed.");
    }

    const jobId = data.job_id;
    const interval = setInterval(async () => {
      const pollRes = await fetch(`/api/mermaid2video/status/${jobId}`);
      const statusData = await pollRes.json();

      fill.style.width = `${statusData.progress}%`;
      percentText.textContent = `${statusData.progress}%`;

      if (statusData.status === "completed") {
        clearInterval(interval);
        window.location.href = statusData.download_url;
        showToast("Video render complete! Download started.");
        btn.disabled = false;
        progressCard.style.display = "none";
      } else if (statusData.status === "failed") {
        clearInterval(interval);
        showToast("Render failed: " + statusData.error);
        btn.disabled = false;
        progressCard.style.display = "none";
      }
    }, 1000);
  } catch (err) {
    showToast("Error: " + err.message);
    btn.disabled = false;
    progressCard.style.display = "none";
  }
}

// ── Helpers ───────────────────────────────────────────────────────────
function showToast(msg) {
  const toast = Studio.elements.toast;
  Studio.elements.toastMsg.textContent = msg;
  toast.classList.remove("hidden");
  setTimeout(() => toast.classList.add("hidden"), 3500);
}
