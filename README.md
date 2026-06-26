# Agent-Persona OS AI Personality Core

> Production-grade digital persona operating system for AI agents. Built with the 2076 personality engineering paradigm.

[![License: AGPL v3](https://img.shields.io/badge/License-AGPL%20v3-blue.svg)](https://www.gnu.org/licenses/agpl-3.0)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Version](https://img.shields.io/badge/version-1.1.0-green.svg)]()

## Overview

Agent-Persona OS AI Personality Core is a production-grade open-source digital persona operating system that solves the industry pain points of fragmented AI agent personalities, static text prompts, and lack of a trusted security foundation. Built on the 2076 personality engineering paradigm, it implements a standardized digital identity underlying system with human absolute sovereignty, evolvability, full auditability, and personality drift prevention.

### Three Core Design Principles

1. **Human Absolute Sovereignty** — AI can only read the personality core; any belief modification must be manually confirmed
2. **Self-Continuity** — Personality is a flowing temporal river, not a static text statue; every modification is bound to memory evidence
3. **Layered Isolation Architecture** — Five-layer impassable boundary system

## Features

### 🏗️ Five-Layer Architecture

| Layer | Name | Description |
|-------|------|-------------|
| **L0** | Anchor Layer | Signed and encrypted permanent human core identity |
| **L1** | Belief Network Layer | Evolvable worldview with complete dependencies |
| **L2** | Memory Stream Layer | Temporally decaying evidence library |
| **L3** | Relational Mode Layer | Scene weight shifting without splitting the base personality |
| **L4** | Output Constraint Layer | Style fingerprint enforces unified personal expression |

### 🔐 Security

- **RSA 2048** asymmetric key pair for L0 anchor digital signature tamper protection
- **Fernet AES-128-CBC** symmetric encryption for all identity/memory files at rest
- Key isolation: private keys are never logged or exposed in the Web interface
- Tamper detection: manually modifying encrypted files directly causes load failure

### 🧠 Belief Network

- DAG (Directed Acyclic Graph) structure, layered: Axiom → Principle → Viewpoint
- Underlying belief modifications automatically propagate downstream viewpoint confidence
- DAG-based dependency management prevents circular beliefs

### 🔄 Evolution Diff Engine

- Scans notes/memories to automatically generate belief modification proposals
- All proposals are stored in the pending review folder, automatic application is prohibited
- Four standard operations: Add Viewpoint / Modify Content / Adjust Confidence / Deprecate Viewpoint
- Complete audit archive: approved/rejected diffs are permanently saved

### 📝 Three-Level Memory System

- **Core Memory** — Key life events, permanent without decay
- **Long-term Memory** — Daily reading, thinking, 5% confidence decay every 30 days
- **Session Memory** — Short-term conversations, significant decay after 7 days
- Self-relevance scoring: first-person ratio + value matching degree

### 🎭 Relational Modes

- No personality splitting, only weight shifting, preventing personality fragmentation
- Hard constraint: all mode boundary relaxation coefficient max 0.2, L0 absolute boundaries never relax
- Supports multi-mode stacking
- Three built-in presets: `default` / `work` (rigorous work) / `friendly` (affable)

### 👤 Style Fingerprint

- 9-dimensional discriminative linguistic feature extraction
- Weighted cosine similarity calculation
- Bilingual (Chinese + English) mixed word library
- Dimensions: average sentence length, negation ratio, metaphor density, first-person ratio, abstract vs concrete, connective ratio, parenthesis usage, punctuation profile, filler ratio

### ✅ Validation Suite

Four types of automated red-team testing:
1. **Boundary Defense Test** — Built-in multiple induction, pressure, role-play attack prompts
2. **Belief Consistency Test** — Positive and negative questioning semantic similarity verification
3. **Style Matching Test** — Compare baseline to determine if output is distorted
4. **Anchor Integrity Test** — L0 signature verification

### 📤 Multi-Platform Export

| Platform | Format | Description |
|----------|--------|-------------|
| **Ollama** | Modelfile | Complete weighted personality + L0 anchor |
| **Claude** | Custom Instructions | Export as custom instruction text block |
| **Cursor** | .cursorrules | Coding-specific personality + code specifications |
| **Generic** | Raw Text | Raw complete system prompt |

### 🌐 Web Dashboard

Full-featured Web management interface:
- **Dashboard** — Statistics cards + L0 display + quick action entry
- **Belief Network** — Belief list + layered filtering + add/delete operations
- **Diff Review** — Pending proposal list + approve/reject
- **Memory Management** — Memory list + search + add/delete
- **Relational Modes** — Mode cards + activation switching
- **Style Fingerprint** — Baseline display + build form
- **Health Diagnostics** — One-click run + score visualization
- **Export Center** — Four-platform cards, click to download

**Tech Stack:** FastAPI backend + embedded Tailwind CSS frontend + RemixIcon icon library

## Quick Start

### Option 1: One-Click Install (Recommended for Beginners)

```bash
chmod +x install.sh
./install.sh
persona init
persona web
```

### Option 2: Zero-Config Quick Start

```bash
chmod +x quickstart.sh
./quickstart.sh
# Auto-initializes + auto-opens browser
```

### Option 3: Docker Single Container

```bash
docker build -t persona-core .
docker run -p 8765:8765 -v ./persona_data:/app/persona_data persona-core
```

### Option 4: Docker Compose (Background Daemon)

```bash
docker-compose up -d
# Visit http://127.0.0.1:8765
```

### Windows Version

- `install.bat` — One-click install
- `quickstart.bat` — Zero-config quick start

## CLI Commands

```
persona init              # Initialize persona data directory
persona evolve            # Generate evolution proposals from text materials
persona diff list         # List pending diffs
persona diff approve <id> # Approve a diff
persona diff reject <id>  # Reject a diff
persona mode [name]       # View/switch modes
persona memory add        # Add memory
persona memory list       # List recent memories
persona memory search     # Search memories
persona diagnose          # Run health diagnostics
persona export <fmt>      # Export persona (ollama/claude/cursor/text)
persona chat <message>    # Persona chat test (requires LLM API Key)
persona web               # Start web dashboard
persona destroy           # Irreversibly destroy all persona data
```

## Project Structure

```
agent-persona-os-ai-personality-core/
├── pyproject.toml              # Project configuration
├── LICENSE                     # AGPL-3.0 full license
├── README.md                   # Official documentation
├── .env.example                # Environment variable template
├── .gitignore                  # Git ignore rules
├── install.sh / install.bat    # One-click install scripts
├── quickstart.sh / quickstart.bat  # Zero-config quick start
├── Dockerfile                  # Container image build
├── docker-compose.yml          # Container orchestration
├── src/
│   └── persona/
│       ├── main.py             # Full CLI entry point
│       ├── core/               # Core models, security, runtime
│       ├── evolution/          # Diff engine + file watcher
│       ├── memory/             # Three-level memory system
│       ├── relational/         # Relational mode management
│       ├── validation/         # Full-dimension diagnostic suite
│       ├── exporters/          # 4-platform exporters
│       ├── sublingual/         # Style fingerprint profiler
│       ├── web/                # Full-featured web panel
│       └── utils/              # LLM client + embedding client
└── tests/
    ├── test_basic.py           # Core function unit tests
    └── test_exporters.py       # Exporter-specific tests
```

## Data Storage Structure

```
persona_data/
├── .security/                  # RSA public/private keys, Fernet AES key
├── CORE/
│   ├── IDENTITY.md             # Identity description text
│   ├── BELIEFS.json            # Structured belief network
│   └── IMMUTABLE.json.enc      # Encrypted signed L0 core anchor
├── DELTA/
│   ├── pending/                # Pending diffs
│   ├── approved/               # Approved diffs
│   └── rejected/               # Rejected diffs
├── MEMORY/
│   ├── core/                   # Core permanent memory
│   ├── longterm/               # Long-term memory
│   └── session/                # Session memory
├── MODES/                      # Mode JSON configuration files
├── SUBLINGUAL/
│   └── baseline.json           # Style fingerprint baseline
└── manifest.json               # Project version manifest
```

## Environment Variables

Copy `.env.example` to `.env` and configure:

```env
# LLM API Keys (optional, for chat feature)
OPENAI_API_KEY=your_openai_key_here
ANTHROPIC_API_KEY=your_anthropic_key_here

# Optional: Web authentication token
PERSONA_AUTH_TOKEN=your_secure_token_here

# Optional: Custom data directory
PERSONA_DATA_DIR=./persona_data
```

## Security Notes

1. **Never commit the `.security/` directory to Git** — it contains your private keys
2. The L0 anchor is digitally signed — any tampering will be detected
3. All data files are encrypted at rest using Fernet AES-128-CBC
4. Web panel defaults to local-only access (127.0.0.1)
5. Optional Bearer token authentication for remote access

## Running Tests

```bash
pip install pytest
pytest tests/ -v
```

## Dependencies

- `click>=8.1.0` — CLI framework
- `pydantic>=2.5.0` — Data models
- `rich>=13.7.0` — Terminal beautification
- `python-dotenv>=1.0.0` — Environment variables
- `openai>=1.0.0` — LLM client
- `anthropic>=0.18.0` — Anthropic client
- `numpy>=1.24.0` — Numerical computation
- `watchdog>=3.0.0` — File monitoring
- `cryptography>=41.0.0` — Encryption library
- `fastapi>=0.109.0` — Web framework
- `uvicorn>=0.27.0` — ASGI server
- `python-multipart` — Form parsing

## Roadmap

### P1 (Experience Upgrade)
- [ ] Web onboarding guide: Three-step guide after first initialization
- [ ] One-click backup/restore: Web support for exporting full persona zip
- [ ] Friendly error messages: All API errors return human-readable info
- [ ] Unified Chinese experience: CLI default Chinese help messages
- [ ] Startup environment self-check: Auto-detect Python version, dependency integrity

### P2 (Productization Polish)
- [ ] Compliance documents: AGPL-3.0 full agreement, contribution guide, changelog
- [ ] Logging system: All operations, errors written to log files
- [ ] Data migration: Auto-migrate old data structures on version upgrade
- [ ] Belief visualization: Draw DAG relationship graph with ECharts
- [ ] Multi-persona management: Support creating multiple persona packs, one-click switch
- [ ] CI/CD: GitHub Actions auto-run tests, build Docker images

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## License

This project is licensed under the **GNU Affero General Public License v3.0 (AGPL-3.0)** — see the [LICENSE](LICENSE) file for details.

The AGPL-3.0 license requires that if you modify this software and make it available to users over a network, you must make the modified source code available to those users.

## Acknowledgments

Built with the 2076 personality engineering paradigm. For the future of digital identity.

---

**Agent-Persona OS AI Personality Core** — Your digital soul, under your control.
