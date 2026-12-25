import Link from "next/link";
import {
  Activity,
  ArrowRight,
  Bot,
  Check,
  CheckCircle2,
  ChevronDown,
  Globe,
  Lock,
  SearchCheck,
  ShieldCheck,
  Sparkles,
  TrendingUp,
} from "lucide-react";

const FEATURES = [
  {
    icon: Bot,
    badge: "Automation",
    title: "Authorized Browser Testing",
    desc: "Isolated Playwright and async HTTP checks against verified domains with SSRF protection, device viewports, and transparent test-traffic tagging.",
  },
  {
    icon: Activity,
    badge: "Intelligence",
    title: "Traffic Authenticity Engine",
    desc: "IsolationForest anomaly detection with probabilistic labels, confidence scores, quality scoring, and plain-English explanations.",
  },
  {
    icon: SearchCheck,
    badge: "SEO",
    title: "Live SEO Auditing",
    desc: "Inspect titles, meta descriptions, headings, image alt text, broken links, robots.txt, sitemap.xml, and top extracted keywords.",
  },
  {
    icon: Sparkles,
    badge: "AI",
    title: "AI Growth Assistant",
    desc: "Connect local Ollama models or any OpenAI-compatible cloud provider, plus a deterministic metrics analyst grounded in real DB data.",
  },
  {
    icon: TrendingUp,
    badge: "Analytics",
    title: "Clean Growth Analytics",
    desc: "Daily trends, organic/referral channels, devices, landing pages, conversion funnels, and one-click CSV exports with zero fake numbers.",
  },
  {
    icon: ShieldCheck,
    badge: "Security",
    title: "Enterprise-Ready Controls",
    desc: "bcrypt password hashing, rotating JWT refresh tokens, RBAC roles, sliding-window rate limiting, and immutable audit logs.",
  },
];

const PLANS = [
  {
    name: "Self-Hosted Starter",
    price: "Free",
    note: "Open local deployment",
    limits: [
      "Up to your local DB capacity",
      "Isolated async HTTP & Playwright worker",
      "SQLite or PostgreSQL + Alembic migrations",
      "Local deterministic AI metrics analyst",
    ],
    cta: "Start Free",
    href: "/register",
    highlight: false,
  },
  {
    name: "AI-Connected Pro",
    price: "BYO Model",
    note: "Connect Ollama or Cloud API",
    limits: [
      "Everything in Self-Hosted Starter",
      "Local Ollama LLM integration",
      "Optional OpenAI-compatible cloud adapter",
      "Real-time WebSocket alert notifications",
    ],
    cta: "Configure Workspace",
    href: "/register",
    highlight: true,
  },
  {
    name: "Docker Enterprise",
    price: "Custom Infra",
    note: "Production Compose stack",
    limits: [
      "PostgreSQL 16 + Redis 7 services",
      "Strict production secret validation",
      "Admin RBAC & security audit log console",
      "CI/CD workflow via GitHub Actions",
    ],
    cta: "View Dashboard",
    href: "/login",
    highlight: false,
  },
];

const FAQS = [
  {
    q: "Does JARVIS WebGrowth AI generate fake traffic or ad clicks?",
    a: "No. Every automated test request is transparently tagged with JARVIS-WebGrowth-TestBot/1.0 and stored with is_test_traffic=True so it is strictly excluded from genuine visitor KPIs and conversion metrics.",
  },
  {
    q: "Can I run the AI Growth Assistant without a paid cloud API key?",
    a: "Yes. You can connect a local Ollama instance or use the built-in local metrics analyst, which grounds every SEO and growth recommendation in your live database records.",
  },
  {
    q: "How do you prevent automated tests from hitting unauthorized or internal hosts?",
    a: "Websites must be verified or explicitly authorized for testing before jobs can be created or executed. All target URLs pass SSRF validation blocking localhost, private, loopback, link-local, and metadata IPs.",
  },
  {
    q: "Does it support dark mode and mobile screens?",
    a: "Yes. The entire app uses semantic CSS design tokens for light and dark themes, with a responsive navigation drawer and touch-friendly controls across desktop, tablet, and mobile viewports.",
  },
];

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-[var(--color-background)] text-[var(--color-foreground)]">
      {/* A. Navigation Bar */}
      <header className="sticky top-0 z-30 border-b border-[var(--color-border)] bg-[var(--color-surface)]/90 backdrop-blur-md">
        <div className="max-w-6xl mx-auto px-6 h-16 flex items-center justify-between gap-4">
          <Link href="/" className="flex items-center gap-2.5 shrink-0">
            <div className="w-8 h-8 rounded-lg bg-[#2563EB] text-white flex items-center justify-center font-bold text-sm">
              J
            </div>
            <span className="font-bold text-sm tracking-tight">JARVIS WebGrowth AI</span>
          </Link>

          <nav aria-label="Marketing navigation" className="hidden md:flex items-center gap-6 text-[13px] font-medium text-[var(--color-foreground-muted)]">
            <a href="#product" className="hover:text-[var(--color-foreground)] transition-colors">Product</a>
            <a href="#features" className="hover:text-[var(--color-foreground)] transition-colors">Features</a>
            <a href="#ai" className="hover:text-[var(--color-foreground)] transition-colors">AI Intelligence</a>
            <a href="#pricing" className="hover:text-[var(--color-foreground)] transition-colors">Pricing</a>
            <a href="#faq" className="hover:text-[var(--color-foreground)] transition-colors">Documentation</a>
          </nav>

          <div className="flex items-center gap-2.5 shrink-0">
            <Link href="/login" className="px-3.5 py-2 text-xs font-semibold text-[var(--color-foreground)] hover:text-[var(--color-primary)] transition-colors">
              Login
            </Link>
            <Link href="/register" className="jw-btn-primary px-4 py-2 text-xs inline-flex items-center gap-1.5">
              Get Started <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>
        </div>
      </header>

      {/* B. Hero Section */}
      <section id="product" className="jw-hero-grid border-b border-[var(--color-border)]">
        <div className="max-w-6xl mx-auto px-6 py-16 lg:py-24 grid lg:grid-cols-12 gap-12 items-center">
          <div className="lg:col-span-6 jw-reveal">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-medium bg-[#EFF6FF] text-[#1D4ED8] dark:bg-blue-950/70 dark:text-blue-200 border border-blue-200 dark:border-blue-800 mb-6">
              <ShieldCheck className="w-3.5 h-3.5" />
              Enterprise-Grade Integrity &amp; Analytics
            </div>
            <h1 className="text-4xl sm:text-5xl font-bold tracking-tight leading-[1.08] text-[var(--color-foreground)]">
              Turn Website Data Into Intelligent Growth.
            </h1>
            <p className="mt-5 text-base lg:text-lg text-[var(--color-foreground-muted)] leading-relaxed">
              An AI-powered platform for website automation, traffic intelligence, SEO insights and genuine audience growth.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link href="/register" className="jw-btn-primary px-6 py-2.5 text-sm inline-flex items-center gap-2">
                Start Free <ArrowRight className="w-4 h-4" />
              </Link>
              <a href="#features" className="jw-btn-secondary px-6 py-2.5 text-sm inline-flex items-center gap-2">
                Explore Features
              </a>
            </div>
          </div>

          {/* Interactive Dashboard Preview Card */}
          <div className="lg:col-span-6 jw-reveal">
            <div className="jw-card p-5 shadow-lg">
              <div className="flex items-center justify-between pb-3 mb-4 border-b border-[var(--color-border)]">
                <div className="flex items-center gap-2">
                  <span className="w-2.5 h-2.5 rounded-full bg-emerald-500" />
                  <span className="text-xs font-semibold">JARVIS Overview Preview</span>
                </div>
                <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-[var(--color-surface-muted)] text-[var(--color-foreground-muted)]">
                  Illustrative Preview
                </span>
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 mb-4">
                {[
                  { label: "Genuine", val: "is_test: false", color: "text-[#2563EB]" },
                  { label: "Test Bot", val: "Isolated", color: "text-[#D97706]" },
                  { label: "SEO Engine", val: "Live HTML", color: "text-emerald-600" },
                  { label: "AI Mode", val: "Ollama/Local", color: "text-[var(--color-foreground)]" },
                ].map((item) => (
                  <div key={item.label} className="p-2.5 rounded-lg bg-[var(--color-background)] border border-[var(--color-border)]">
                    <div className="text-[10px] uppercase tracking-wider text-[var(--color-foreground-muted)] font-semibold">
                      {item.label}
                    </div>
                    <div className={`text-xs font-bold mt-1 font-mono ${item.color}`}>{item.val}</div>
                  </div>
                ))}
              </div>

              <div className="rounded-lg bg-[var(--color-background)] border border-[var(--color-border)] p-4">
                <div className="flex items-center justify-between text-[11px] font-medium mb-3">
                  <span>Signal Separation (Sample Layout)</span>
                  <div className="flex items-center gap-3 text-[10px] text-[var(--color-foreground-muted)]">
                    <span className="inline-flex items-center gap-1"><span className="w-2 h-2 rounded-xs bg-[#2563EB]" /> Genuine</span>
                    <span className="inline-flex items-center gap-1"><span className="w-2 h-2 rounded-xs bg-[#D97706]" /> Test Traffic</span>
                  </div>
                </div>
                <div className="flex items-end justify-between gap-2 h-28 px-1">
                  {[
                    [44, 16], [56, 20], [50, 12], [68, 18], [74, 14], [86, 22], [80, 16], [92, 18],
                  ].map(([human, bot], idx) => (
                    <div key={idx} className="flex-1 flex items-end justify-center gap-1 h-full">
                      <div className="w-full max-w-[14px] rounded-t-sm bg-[#2563EB]" style={{ height: `${human}%` }} />
                      <div className="w-full max-w-[8px] rounded-t-sm bg-[#D97706]/85" style={{ height: `${bot}%` }} />
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* C. Trust & Capability Strip */}
      <section className="border-b border-[var(--color-border)] bg-[var(--color-surface)]">
        <div className="max-w-6xl mx-auto px-6 py-6 grid grid-cols-2 md:grid-cols-4 gap-4 text-xs font-medium text-[var(--color-foreground-muted)]">
          {[
            [Bot, "Website Testing"],
            [Activity, "AI Traffic Intelligence"],
            [SearchCheck, "SEO Optimization"],
            [TrendingUp, "Growth Analytics"],
          ].map(([Icon, label]) => {
            const Cmp = Icon as typeof Bot;
            return (
              <div key={label as string} className="flex items-center justify-center gap-2 py-1">
                <Cmp className="w-4 h-4 text-[#2563EB]" />
                <span>{label as string}</span>
              </div>
            );
          })}
        </div>
      </section>

      {/* D. Features Section */}
      <main className="max-w-6xl mx-auto px-6">
        <section id="features" className="py-16 lg:py-20">
          <div className="max-w-2xl mb-10">
            <span className="text-xs font-semibold uppercase tracking-wider text-[#2563EB]">Features</span>
            <h2 className="text-2xl lg:text-3xl font-bold tracking-tight mt-2">
              Built for engineering precision and ethical growth
            </h2>
          </div>

          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
            {FEATURES.map((f) => {
              const Icon = f.icon;
              return (
                <div key={f.title} className="jw-card jw-card-interactive p-6">
                  <div className="flex items-center justify-between mb-4">
                    <div className="w-10 h-10 rounded-lg bg-[#EFF6FF] dark:bg-blue-950/70 text-[#2563EB] dark:text-blue-300 border border-blue-100 dark:border-blue-900 flex items-center justify-center">
                      <Icon className="w-5 h-5" />
                    </div>
                    <span className="text-[11px] font-medium px-2 py-0.5 rounded-full bg-[var(--color-surface-muted)] text-[var(--color-foreground-muted)]">
                      {f.badge}
                    </span>
                  </div>
                  <h3 className="text-base font-semibold tracking-tight">{f.title}</h3>
                  <p className="text-sm text-[var(--color-foreground-muted)] mt-2 leading-relaxed">{f.desc}</p>
                </div>
              );
            })}
          </div>
        </section>

        {/* F. How It Works */}
        <section className="py-14 border-t border-[var(--color-border)]">
          <div className="text-center max-w-xl mx-auto mb-10">
            <span className="text-xs font-semibold uppercase tracking-wider text-[#2563EB]">How It Works</span>
            <h2 className="text-2xl lg:text-3xl font-bold tracking-tight mt-2">Three focused steps</h2>
          </div>
          <div className="grid md:grid-cols-3 gap-5">
            {[
              { num: "01", icon: Globe, title: "Connect & Verify", desc: "Register your website, verify ownership via meta tag or .well-known file, and authorize testing." },
              { num: "02", icon: Lock, title: "Automate & Audit", desc: "Run SSRF-guarded browser checks and live SEO audits while isolating every test event." },
              { num: "03", icon: TrendingUp, title: "Scale Genuine Growth", desc: "Use explainable traffic classifications, conversion funnels, and AI plans to grow real visitors." },
            ].map((s) => {
              const Icon = s.icon;
              return (
                <div key={s.num} className="jw-card p-6">
                  <div className="flex items-center justify-between mb-4">
                    <span className="text-xs font-mono font-semibold text-[#2563EB] bg-[#EFF6FF] dark:bg-blue-950/70 px-2.5 py-1 rounded-md">
                      STEP {s.num}
                    </span>
                    <Icon className="w-4 h-4 text-[var(--color-foreground-muted)]" />
                  </div>
                  <h3 className="text-base font-semibold">{s.title}</h3>
                  <p className="text-sm text-[var(--color-foreground-muted)] mt-2 leading-relaxed">{s.desc}</p>
                </div>
              );
            })}
          </div>
        </section>

        {/* G. AI Capabilities */}
        <section id="ai" className="py-14 border-t border-[var(--color-border)]">
          <div className="jw-command-banner p-8 lg:p-10 grid lg:grid-cols-12 gap-8 items-center">
            <div className="lg:col-span-7">
              <div className="inline-flex items-center gap-1.5 text-xs font-semibold text-blue-200 mb-3">
                <Sparkles className="w-4 h-4" /> AI Growth Assistant
              </div>
              <h2 className="text-2xl lg:text-3xl font-bold tracking-tight">
                Real insights grounded in your actual website metrics
              </h2>
              <p className="text-sm text-blue-100/85 mt-3 leading-relaxed max-w-xl">
                Switch seamlessly between a local Ollama model, an OpenAI-compatible cloud provider, or the deterministic metrics engine. Every recommendation references live database counts — never hallucinated numbers.
              </p>
            </div>
            <div className="lg:col-span-5 flex flex-col gap-2.5 text-xs">
              {[
                "SEO issue prioritization & keyword ideas",
                "Explainable bot & anomaly summaries",
                "30-day genuine growth marketing plans",
                "Full conversation history & copy-ready reports",
              ].map((line) => (
                <div key={line} className="px-4 py-2.5 rounded-lg bg-white/10 border border-white/15 flex items-center gap-2.5">
                  <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
                  <span>{line}</span>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* H. Pricing Section (Honest self-hosted plans & limits) */}
        <section id="pricing" className="py-16 border-t border-[var(--color-border)]">
          <div className="text-center max-w-xl mx-auto mb-10">
            <span className="text-xs font-semibold uppercase tracking-wider text-[#2563EB]">Deployment Plans</span>
            <h2 className="text-2xl lg:text-3xl font-bold tracking-tight mt-2">Transparent self-hosted editions</h2>
            <p className="text-sm text-[var(--color-foreground-muted)] mt-2">
              Run locally for free or deploy with your own infrastructure and AI keys.
            </p>
          </div>
          <div className="grid md:grid-cols-3 gap-5">
            {PLANS.map((p) => (
              <div
                key={p.name}
                className={`jw-card p-6 flex flex-col ${p.highlight ? "border-[#2563EB] ring-1 ring-[#2563EB]/20" : ""}`}
              >
                <div className="text-xs font-semibold text-[#2563EB] uppercase tracking-wider">{p.name}</div>
                <div className="text-3xl font-bold tracking-tight mt-2">{p.price}</div>
                <div className="text-xs text-[var(--color-foreground-muted)] mt-1 mb-5">{p.note}</div>
                <ul className="space-y-2.5 text-xs flex-1 mb-6">
                  {p.limits.map((lim) => (
                    <li key={lim} className="flex items-start gap-2">
                      <Check className="w-4 h-4 text-emerald-600 shrink-0" />
                      <span>{lim}</span>
                    </li>
                  ))}
                </ul>
                <Link
                  href={p.href}
                  className={p.highlight ? "jw-btn-primary py-2.5 text-xs text-center" : "jw-btn-secondary py-2.5 text-xs text-center"}
                >
                  {p.cta}
                </Link>
              </div>
            ))}
          </div>
        </section>

        {/* I. FAQ */}
        <section id="faq" className="py-16 border-t border-[var(--color-border)] max-w-3xl mx-auto">
          <div className="text-center mb-10">
            <span className="text-xs font-semibold uppercase tracking-wider text-[#2563EB]">FAQ &amp; Documentation</span>
            <h2 className="text-2xl font-bold tracking-tight mt-2">Frequently asked questions</h2>
          </div>
          <div className="space-y-3">
            {FAQS.map((item) => (
              <details key={item.q} className="jw-card p-5 group">
                <summary className="text-sm font-semibold cursor-pointer list-none flex items-center justify-between gap-3">
                  <span>{item.q}</span>
                  <ChevronDown className="w-4 h-4 text-[var(--color-foreground-muted)] transition-transform group-open:rotate-180 shrink-0" />
                </summary>
                <p className="text-xs text-[var(--color-foreground-muted)] mt-3 leading-relaxed">{item.a}</p>
              </details>
            ))}
          </div>
        </section>
      </main>

      {/* J. Footer */}
      <footer className="border-t border-[var(--color-border)] bg-[var(--color-surface)] py-8 mt-8">
        <div className="max-w-6xl mx-auto px-6 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-[var(--color-foreground-muted)]">
          <div className="flex items-center gap-2">
            <span className="w-6 h-6 rounded-md bg-[#2563EB] text-white flex items-center justify-center font-bold text-[11px]">J</span>
            <span>JARVIS WebGrowth AI · Authorized testing &amp; genuine growth.</span>
          </div>
          <div className="flex items-center gap-5">
            <a href="#features" className="hover:text-[var(--color-primary)]">Features</a>
            <a href="#pricing" className="hover:text-[var(--color-primary)]">Pricing</a>
            <Link href="/login" className="hover:text-[var(--color-primary)]">Login</Link>
            <Link href="/register" className="hover:text-[var(--color-primary)]">Get Started</Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
