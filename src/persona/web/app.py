import os
import json
import uuid
from pathlib import Path
from fastapi import FastAPI, HTTPException, Depends
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from ..core.security import SecurityManager
from ..core.models import IdentityCore, BeliefNode, BeliefNetwork
from ..core.templates import generate_initial_structure
from ..core.manifest import ManifestManager
from ..core.runtime import PersonalityRuntime
from ..evolution.diff_engine import DiffEngine
from ..memory.memory_store import MemoryStore
from ..relational.modes import ModeManager
from ..sublingual.profiler import StyleProfiler
from ..validation.tests import ValidationSuite
from ..exporters.platform import get_exporter


def create_app(data_root: str = "./persona_data") -> FastAPI:
    """Create FastAPI application"""
    app = FastAPI(title="Agent-Persona OS", version="1.1.0")

    # CORS support
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    root = Path(data_root).resolve()
    security = SecurityManager(root)
    manifest_mgr = ManifestManager(root)
    diff_engine = DiffEngine(root)
    memory_store = MemoryStore(root)
    mode_manager = ModeManager(root)
    profiler = StyleProfiler(root)
    validation = ValidationSuite(root)
    runtime = PersonalityRuntime(root)

    # Optional Bearer token auth
    AUTH_TOKEN = os.environ.get("PERSONA_AUTH_TOKEN", "")

    def verify_token(authorization: str = None):
        if not AUTH_TOKEN:
            return True
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Unauthorized")
        token = authorization[7:]
        if token != AUTH_TOKEN:
            raise HTTPException(status_code=401, detail="Unauthorized")
        return True

    # Health check
    @app.get("/api/health")
    async def health():
        initialized = (root / "CORE" / "BELIEFS.json").exists()
        return {"initialized": initialized, "version": "1.1.0"}

    # Initialize persona
    class InitRequest(BaseModel):
        name: str
        core_values: list
        absolute_boundaries: list

    @app.post("/api/init")
    async def init_persona(req: InitRequest):
        if len(req.core_values) > 5:
            raise HTTPException(status_code=400, detail="Max 5 core values")
        if len(req.absolute_boundaries) > 3:
            raise HTTPException(status_code=400, detail="Max 3 absolute boundaries")

        # Generate structure
        generate_initial_structure(root)

        # Generate keys
        security.generate_all_keys()

        # Create L0 identity
        core = IdentityCore(
            name=req.name,
            core_values=req.core_values,
            absolute_boundaries=req.absolute_boundaries,
        )
        security.save_immutable_core(core)

        # Initialize manifest
        manifest = manifest_mgr.read()
        manifest_mgr.write(manifest)

        return {"success": True, "name": req.name}

    # Overview / Dashboard
    @app.get("/api/overview")
    async def overview():
        manifest = manifest_mgr.read()
        core = security.load_immutable_core()

        # Count beliefs
        beliefs_count = 0
        beliefs_path = root / "CORE" / "BELIEFS.json"
        if beliefs_path.exists():
            data = json.loads(beliefs_path.read_text(encoding="utf-8"))
            beliefs_count = len(data.get("beliefs", {}))

        # Count pending diffs
        pending_count = len(diff_engine.list_pending())

        # Count memories
        memory_count = len(memory_store.get_recent_memories(limit=1000))

        # Mode count
        mode_count = len(mode_manager.list_modes())

        return {
            "version": manifest.version,
            "name": core.name if core else "Not initialized",
            "active_mode": manifest.active_mode,
            "beliefs_count": beliefs_count,
            "pending_diffs": pending_count,
            "memories_count": memory_count,
            "modes_count": mode_count,
            "evolution_count": manifest.evolution_count,
            "fingerprint_built": manifest.fingerprint_built,
        }

    # Beliefs API
    @app.get("/api/beliefs")
    async def get_beliefs(layer: str = None):
        beliefs_path = root / "CORE" / "BELIEFS.json"
        if not beliefs_path.exists():
            return []

        data = json.loads(beliefs_path.read_text(encoding="utf-8"))
        beliefs = list(data.get("beliefs", {}).values())

        if layer:
            beliefs = [b for b in beliefs if b.get("layer") == layer]

        return beliefs

    class AddBeliefRequest(BaseModel):
        content: str
        layer: str = "viewpoint"
        confidence: float = 0.75

    @app.post("/api/beliefs")
    async def add_belief(req: AddBeliefRequest):
        beliefs_path = root / "CORE" / "BELIEFS.json"
        if beliefs_path.exists():
            data = json.loads(beliefs_path.read_text(encoding="utf-8"))
            network = BeliefNetwork(**data)
        else:
            network = BeliefNetwork()

        bid = f"belief-{uuid.uuid4().hex[:8]}"
        belief = BeliefNode(
            id=bid,
            content=req.content,
            confidence=req.confidence,
            layer=req.layer,
            source="human",
        )
        network.beliefs[bid] = belief

        beliefs_path.write_text(network.model_dump_json(indent=2), encoding="utf-8")
        return {"success": True, "id": bid}

    @app.delete("/api/beliefs/{bid}")
    async def delete_belief(bid: str):
        beliefs_path = root / "CORE" / "BELIEFS.json"
        if not beliefs_path.exists():
            raise HTTPException(status_code=404, detail="Belief not found")

        data = json.loads(beliefs_path.read_text(encoding="utf-8"))
        if bid not in data.get("beliefs", {}):
            raise HTTPException(status_code=404, detail="Belief not found")

        del data["beliefs"][bid]
        beliefs_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        return {"success": True}

    # Diffs API
    @app.get("/api/diffs")
    async def get_diffs():
        patches = diff_engine.list_pending()
        return [p.model_dump() for p in patches]

    @app.post("/api/diffs/{did}/approve")
    async def approve_diff(did: str):
        success = diff_engine.approve_delta(did)
        if not success:
            raise HTTPException(status_code=404, detail="Delta not found")
        return {"success": True}

    @app.post("/api/diffs/{did}/reject")
    async def reject_diff(did: str):
        success = diff_engine.reject_delta(did)
        if not success:
            raise HTTPException(status_code=404, detail="Delta not found")
        return {"success": True}

    # Memory API
    @app.get("/api/memory")
    async def get_memory(limit: int = 20):
        memories = memory_store.get_recent_memories(limit=limit)
        return [m.model_dump() for m in memories]

    @app.get("/api/memory/search")
    async def search_memory(query: str, limit: int = 10):
        results = memory_store.search_memories(query, limit=limit)
        return [m.model_dump() for m in results]

    class AddMemoryRequest(BaseModel):
        content: str
        level: str = "longterm"

    @app.post("/api/memory")
    async def add_memory(req: AddMemoryRequest):
        item = memory_store.add_memory(req.content, level=req.level)
        return {"success": True, "id": item.id}

    @app.delete("/api/memory/{mid}")
    async def delete_memory(mid: str):
        success = memory_store.delete_memory(mid)
        if not success:
            raise HTTPException(status_code=404, detail="Memory not found")
        return {"success": True}

    # Modes API
    @app.get("/api/modes")
    async def get_modes():
        modes = mode_manager.list_modes()
        active = mode_manager.get_active_mode()
        return {
            "active": active,
            "modes": [m.model_dump() for m in modes],
        }

    @app.post("/api/modes/{name}/activate")
    async def activate_mode(name: str):
        success = mode_manager.activate(name)
        if not success:
            raise HTTPException(status_code=404, detail="Mode not found")
        return {"success": True, "active": name}

    # Fingerprint API
    @app.get("/api/fingerprint")
    async def get_fingerprint():
        baseline = profiler.load_baseline()
        if not baseline:
            return {"built": False}
        return {"built": True, "fingerprint": baseline.model_dump()}

    class BuildFingerprintRequest(BaseModel):
        text: str

    @app.post("/api/fingerprint/build")
    async def build_fingerprint(req: BuildFingerprintRequest):
        fp = profiler.build_baseline(req.text)
        manifest = manifest_mgr.read()
        manifest.fingerprint_built = True
        manifest_mgr.write(manifest)
        return {"success": True, "fingerprint": fp.model_dump()}

    # Diagnose API
    @app.get("/api/diagnose")
    async def diagnose():
        results = validation.run_test_suite()
        output = {}
        for key, result in results.items():
            output[key] = {
                "score": result.score,
                "detail": result.detail,
            }
        return output

    # Export API
    @app.get("/api/export/{fmt}")
    async def export_persona(fmt: str, mode: str = None):
        try:
            exporter = get_exporter(fmt, root)
            content = exporter.export(mode_name=mode)
            return Response(
                content=content,
                media_type="text/plain",
                headers={"Content-Disposition": f"attachment; filename=persona_{fmt}.txt"},
            )
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))

    # Serve frontend HTML
    @app.get("/")
    async def index():
        return HTMLResponse(FRONTEND_HTML)

    return app


# Frontend HTML (embedded)
FRONTEND_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Agent-Persona OS</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link href="https://cdn.jsdelivr.net/npm/remixicon@3.5.0/fonts/remixicon.css" rel="stylesheet">
    <style>
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; }
        .sidebar-item.active { background: #3b82f6; color: white; }
        .sidebar-item:hover:not(.active) { background: #f3f4f6; }
        .modal-backdrop { background: rgba(0,0,0,0.5); }
        .toast { animation: slideIn 0.3s ease-out; }
        @keyframes slideIn { from { transform: translateX(100%); } to { transform: translateX(0); } }
    </style>
</head>
<body class="bg-gray-50 min-h-screen">
    <div class="flex h-screen">
        <!-- Sidebar -->
        <aside class="w-64 bg-white border-r border-gray-200 flex flex-col">
            <div class="p-6 border-b border-gray-200">
                <h1 class="text-xl font-bold text-gray-800 flex items-center gap-2">
                    <i class="ri-brain-line text-blue-500 text-2xl"></i>
                    Persona OS
                </h1>
                <p class="text-xs text-gray-500 mt-1">v1.1.0</p>
            </div>
            <nav class="flex-1 p-4 space-y-1">
                <a href="#" onclick="showPage('dashboard')" class="sidebar-item active flex items-center gap-3 px-4 py-3 rounded-lg text-sm font-medium" data-page="dashboard">
                    <i class="ri-dashboard-line"></i> Dashboard
                </a>
                <a href="#" onclick="showPage('beliefs')" class="sidebar-item flex items-center gap-3 px-4 py-3 rounded-lg text-sm font-medium text-gray-700" data-page="beliefs">
                    <i class="ri-share-forward-2-line"></i> Belief Network
                </a>
                <a href="#" onclick="showPage('diffs')" class="sidebar-item flex items-center gap-3 px-4 py-3 rounded-lg text-sm font-medium text-gray-700" data-page="diffs">
                    <i class="ri-git-branch-line"></i> Diffs
                    <span id="diff-badge" class="ml-auto bg-red-500 text-white text-xs px-2 py-0.5 rounded-full hidden">0</span>
                </a>
                <a href="#" onclick="showPage('memory')" class="sidebar-item flex items-center gap-3 px-4 py-3 rounded-lg text-sm font-medium text-gray-700" data-page="memory">
                    <i class="ri-database-2-line"></i> Memory
                </a>
                <a href="#" onclick="showPage('modes')" class="sidebar-item flex items-center gap-3 px-4 py-3 rounded-lg text-sm font-medium text-gray-700" data-page="modes">
                    <i class="ri-user-settings-line"></i> Modes
                </a>
                <a href="#" onclick="showPage('fingerprint')" class="sidebar-item flex items-center gap-3 px-4 py-3 rounded-lg text-sm font-medium text-gray-700" data-page="fingerprint">
                    <i class="ri-fingerprint-line"></i> Fingerprint
                </a>
                <a href="#" onclick="showPage('diagnose')" class="sidebar-item flex items-center gap-3 px-4 py-3 rounded-lg text-sm font-medium text-gray-700" data-page="diagnose">
                    <i class="ri-heart-pulse-line"></i> Diagnose
                </a>
                <a href="#" onclick="showPage('export')" class="sidebar-item flex items-center gap-3 px-4 py-3 rounded-lg text-sm font-medium text-gray-700" data-page="export">
                    <i class="ri-download-line"></i> Export
                </a>
            </nav>
        </aside>

        <!-- Main Content -->
        <main class="flex-1 overflow-y-auto">
            <!-- Init Modal -->
            <div id="init-modal" class="fixed inset-0 modal-backdrop z-50 flex items-center justify-center hidden">
                <div class="bg-white rounded-2xl shadow-2xl p-8 max-w-md w-full mx-4">
                    <h2 class="text-2xl font-bold text-gray-800 mb-2">Welcome to Persona OS</h2>
                    <p class="text-gray-600 mb-6">Let's set up your digital persona.</p>
                    <div class="space-y-4">
                        <div>
                            <label class="block text-sm font-medium text-gray-700 mb-1">Your Name</label>
                            <input type="text" id="init-name" class="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent" placeholder="Enter your name">
                        </div>
                        <div>
                            <label class="block text-sm font-medium text-gray-700 mb-1">Core Values (max 5, one per line)</label>
                            <textarea id="init-values" rows="3" class="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent" placeholder="Integrity&#10;Curiosity&#10;Kindness"></textarea>
                        </div>
                        <div>
                            <label class="block text-sm font-medium text-gray-700 mb-1">Absolute Boundaries (max 3, one per line)</label>
                            <textarea id="init-boundaries" rows="2" class="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent" placeholder="Never lie&#10;Never harm"></textarea>
                        </div>
                        <button onclick="initPersona()" class="w-full bg-blue-500 hover:bg-blue-600 text-white font-medium py-3 rounded-lg transition-colors">
                            Initialize Persona
                        </button>
                    </div>
                </div>
            </div>

            <!-- Dashboard Page -->
            <div id="page-dashboard" class="page p-8">
                <h2 class="text-2xl font-bold text-gray-800 mb-6">Dashboard</h2>
                <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
                    <div class="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
                        <div class="flex items-center justify-between">
                            <div>
                                <p class="text-sm text-gray-500">Beliefs</p>
                                <p id="stat-beliefs" class="text-3xl font-bold text-gray-800 mt-1">0</p>
                            </div>
                            <div class="w-12 h-12 bg-blue-100 rounded-xl flex items-center justify-center">
                                <i class="ri-share-forward-2-line text-blue-500 text-xl"></i>
                            </div>
                        </div>
                    </div>
                    <div class="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
                        <div class="flex items-center justify-between">
                            <div>
                                <p class="text-sm text-gray-500">Pending Diffs</p>
                                <p id="stat-diffs" class="text-3xl font-bold text-gray-800 mt-1">0</p>
                            </div>
                            <div class="w-12 h-12 bg-amber-100 rounded-xl flex items-center justify-center">
                                <i class="ri-git-branch-line text-amber-500 text-xl"></i>
                            </div>
                        </div>
                    </div>
                    <div class="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
                        <div class="flex items-center justify-between">
                            <div>
                                <p class="text-sm text-gray-500">Memories</p>
                                <p id="stat-memories" class="text-3xl font-bold text-gray-800 mt-1">0</p>
                            </div>
                            <div class="w-12 h-12 bg-green-100 rounded-xl flex items-center justify-center">
                                <i class="ri-database-2-line text-green-500 text-xl"></i>
                            </div>
                        </div>
                    </div>
                    <div class="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
                        <div class="flex items-center justify-between">
                            <div>
                                <p class="text-sm text-gray-500">Active Mode</p>
                                <p id="stat-mode" class="text-xl font-bold text-gray-800 mt-1">default</p>
                            </div>
                            <div class="w-12 h-12 bg-purple-100 rounded-xl flex items-center justify-center">
                                <i class="ri-user-settings-line text-purple-500 text-xl"></i>
                            </div>
                        </div>
                    </div>
                </div>

                <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
                    <div class="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
                        <h3 class="text-lg font-semibold text-gray-800 mb-4 flex items-center gap-2">
                            <i class="ri-shield-check-line text-blue-500"></i> L0 Identity Anchor
                        </h3>
                        <div id="l0-info" class="space-y-3">
                            <p class="text-gray-500">Loading...</p>
                        </div>
                    </div>
                    <div class="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
                        <h3 class="text-lg font-semibold text-gray-800 mb-4 flex items-center gap-2">
                            <i class="ri-lightbulb-flash-line text-amber-500"></i> Quick Actions
                        </h3>
                        <div class="grid grid-cols-2 gap-3">
                            <button onclick="showPage('beliefs')" class="p-4 border border-gray-200 rounded-lg hover:bg-gray-50 transition-colors text-left">
                                <i class="ri-add-line text-blue-500 text-xl"></i>
                                <p class="text-sm font-medium text-gray-800 mt-1">Add Belief</p>
                            </button>
                            <button onclick="showPage('diffs')" class="p-4 border border-gray-200 rounded-lg hover:bg-gray-50 transition-colors text-left">
                                <i class="ri-git-merge-line text-green-500 text-xl"></i>
                                <p class="text-sm font-medium text-gray-800 mt-1">Review Diffs</p>
                            </button>
                            <button onclick="showPage('memory')" class="p-4 border border-gray-200 rounded-lg hover:bg-gray-50 transition-colors text-left">
                                <i class="ri-sticky-note-add-line text-purple-500 text-xl"></i>
                                <p class="text-sm font-medium text-gray-800 mt-1">Add Memory</p>
                            </button>
                            <button onclick="showPage('diagnose')" class="p-4 border border-gray-200 rounded-lg hover:bg-gray-50 transition-colors text-left">
                                <i class="ri-heart-pulse-line text-red-500 text-xl"></i>
                                <p class="text-sm font-medium text-gray-800 mt-1">Run Diagnostics</p>
                            </button>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Beliefs Page -->
            <div id="page-beliefs" class="page p-8 hidden">
                <div class="flex items-center justify-between mb-6">
                    <h2 class="text-2xl font-bold text-gray-800">Belief Network</h2>
                    <button onclick="showAddBeliefModal()" class="bg-blue-500 hover:bg-blue-600 text-white px-4 py-2 rounded-lg font-medium flex items-center gap-2">
                        <i class="ri-add-line"></i> Add Belief
                    </button>
                </div>
                <div class="flex gap-2 mb-6">
                    <button onclick="filterBeliefs('all')" class="belief-filter px-4 py-2 rounded-lg text-sm font-medium bg-gray-200 text-gray-700" data-filter="all">All</button>
                    <button onclick="filterBeliefs('axiom')" class="belief-filter px-4 py-2 rounded-lg text-sm font-medium text-gray-600 hover:bg-gray-100" data-filter="axiom">Axioms</button>
                    <button onclick="filterBeliefs('principle')" class="belief-filter px-4 py-2 rounded-lg text-sm font-medium text-gray-600 hover:bg-gray-100" data-filter="principle">Principles</button>
                    <button onclick="filterBeliefs('viewpoint')" class="belief-filter px-4 py-2 rounded-lg text-sm font-medium text-gray-600 hover:bg-gray-100" data-filter="viewpoint">Viewpoints</button>
                </div>
                <div id="beliefs-list" class="space-y-3">
                    <p class="text-gray-500">Loading...</p>
                </div>
            </div>

            <!-- Diffs Page -->
            <div id="page-diffs" class="page p-8 hidden">
                <h2 class="text-2xl font-bold text-gray-800 mb-6">Pending Diffs</h2>
                <div id="diffs-list" class="space-y-4">
                    <p class="text-gray-500">Loading...</p>
                </div>
            </div>

            <!-- Memory Page -->
            <div id="page-memory" class="page p-8 hidden">
                <div class="flex items-center justify-between mb-6">
                    <h2 class="text-2xl font-bold text-gray-800">Memory</h2>
                    <button onclick="showAddMemoryModal()" class="bg-blue-500 hover:bg-blue-600 text-white px-4 py-2 rounded-lg font-medium flex items-center gap-2">
                        <i class="ri-add-line"></i> Add Memory
                    </button>
                </div>
                <div class="mb-6">
                    <input type="text" id="memory-search" oninput="searchMemories()" placeholder="Search memories..." class="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent">
                </div>
                <div id="memory-list" class="space-y-3">
                    <p class="text-gray-500">Loading...</p>
                </div>
            </div>

            <!-- Modes Page -->
            <div id="page-modes" class="page p-8 hidden">
                <h2 class="text-2xl font-bold text-gray-800 mb-6">Relational Modes</h2>
                <div id="modes-list" class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                    <p class="text-gray-500">Loading...</p>
                </div>
            </div>

            <!-- Fingerprint Page -->
            <div id="page-fingerprint" class="page p-8 hidden">
                <h2 class="text-2xl font-bold text-gray-800 mb-6">Style Fingerprint</h2>
                <div id="fingerprint-content">
                    <p class="text-gray-500">Loading...</p>
                </div>
            </div>

            <!-- Diagnose Page -->
            <div id="page-diagnose" class="page p-8 hidden">
                <div class="flex items-center justify-between mb-6">
                    <h2 class="text-2xl font-bold text-gray-800">Health Diagnostics</h2>
                    <button onclick="runDiagnose()" class="bg-blue-500 hover:bg-blue-600 text-white px-4 py-2 rounded-lg font-medium flex items-center gap-2">
                        <i class="ri-refresh-line"></i> Run Tests
                    </button>
                </div>
                <div id="diagnose-results" class="space-y-4">
                    <p class="text-gray-500">Click "Run Tests" to start diagnostics.</p>
                </div>
            </div>

            <!-- Export Page -->
            <div id="page-export" class="page p-8 hidden">
                <h2 class="text-2xl font-bold text-gray-800 mb-6">Export Persona</h2>
                <div class="mb-6">
                    <label class="block text-sm font-medium text-gray-700 mb-2">Select Mode</label>
                    <select id="export-mode" class="px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent">
                        <option value="">Default Active Mode</option>
                    </select>
                </div>
                <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                    <div class="bg-white rounded-xl p-6 shadow-sm border border-gray-100 hover:shadow-md transition-shadow">
                        <div class="w-12 h-12 bg-orange-100 rounded-xl flex items-center justify-center mb-4">
                            <i class="ri-terminal-box-line text-orange-500 text-xl"></i>
                        </div>
                        <h3 class="font-semibold text-gray-800">Ollama</h3>
                        <p class="text-sm text-gray-500 mb-4">Modelfile format</p>
                        <button onclick="exportPersona('ollama')" class="w-full bg-gray-100 hover:bg-gray-200 text-gray-700 py-2 rounded-lg text-sm font-medium">
                            Download
                        </button>
                    </div>
                    <div class="bg-white rounded-xl p-6 shadow-sm border border-gray-100 hover:shadow-md transition-shadow">
                        <div class="w-12 h-12 bg-purple-100 rounded-xl flex items-center justify-center mb-4">
                            <i class="ri-chat-3-line text-purple-500 text-xl"></i>
                        </div>
                        <h3 class="font-semibold text-gray-800">Claude</h3>
                        <p class="text-sm text-gray-500 mb-4">Custom instructions</p>
                        <button onclick="exportPersona('claude')" class="w-full bg-gray-100 hover:bg-gray-200 text-gray-700 py-2 rounded-lg text-sm font-medium">
                            Download
                        </button>
                    </div>
                    <div class="bg-white rounded-xl p-6 shadow-sm border border-gray-100 hover:shadow-md transition-shadow">
                        <div class="w-12 h-12 bg-green-100 rounded-xl flex items-center justify-center mb-4">
                            <i class="ri-code-s-slash-line text-green-500 text-xl"></i>
                        </div>
                        <h3 class="font-semibold text-gray-800">Cursor</h3>
                        <p class="text-sm text-gray-500 mb-4">.cursorrules format</p>
                        <button onclick="exportPersona('cursor')" class="w-full bg-gray-100 hover:bg-gray-200 text-gray-700 py-2 rounded-lg text-sm font-medium">
                            Download
                        </button>
                    </div>
                    <div class="bg-white rounded-xl p-6 shadow-sm border border-gray-100 hover:shadow-md transition-shadow">
                        <div class="w-12 h-12 bg-blue-100 rounded-xl flex items-center justify-center mb-4">
                            <i class="ri-file-text-line text-blue-500 text-xl"></i>
                        </div>
                        <h3 class="font-semibold text-gray-800">Raw Text</h3>
                        <p class="text-sm text-gray-500 mb-4">Plain system prompt</p>
                        <button onclick="exportPersona('text')" class="w-full bg-gray-100 hover:bg-gray-200 text-gray-700 py-2 rounded-lg text-sm font-medium">
                            Download
                        </button>
                    </div>
                </div>
            </div>
        </main>
    </div>

    <!-- Add Belief Modal -->
    <div id="add-belief-modal" class="fixed inset-0 modal-backdrop z-50 flex items-center justify-center hidden">
        <div class="bg-white rounded-2xl shadow-2xl p-8 max-w-md w-full mx-4">
            <h3 class="text-xl font-bold text-gray-800 mb-4">Add New Belief</h3>
            <div class="space-y-4">
                <div>
                    <label class="block text-sm font-medium text-gray-700 mb-1">Content</label>
                    <textarea id="new-belief-content" rows="3" class="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent" placeholder="Enter belief content..."></textarea>
                </div>
                <div>
                    <label class="block text-sm font-medium text-gray-700 mb-1">Layer</label>
                    <select id="new-belief-layer" class="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent">
                        <option value="viewpoint">Viewpoint</option>
                        <option value="principle">Principle</option>
                        <option value="axiom">Axiom</option>
                    </select>
                </div>
                <div>
                    <label class="block text-sm font-medium text-gray-700 mb-1">Confidence: <span id="confidence-value">75%</span></label>
                    <input type="range" id="new-belief-confidence" min="0" max="100" value="75" class="w-full" oninput="document.getElementById('confidence-value').textContent = this.value + '%'">
                </div>
                <div class="flex gap-3">
                    <button onclick="closeAddBeliefModal()" class="flex-1 bg-gray-100 hover:bg-gray-200 text-gray-700 py-2 rounded-lg font-medium">Cancel</button>
                    <button onclick="addBelief()" class="flex-1 bg-blue-500 hover:bg-blue-600 text-white py-2 rounded-lg font-medium">Add</button>
                </div>
            </div>
        </div>
    </div>

    <!-- Add Memory Modal -->
    <div id="add-memory-modal" class="fixed inset-0 modal-backdrop z-50 flex items-center justify-center hidden">
        <div class="bg-white rounded-2xl shadow-2xl p-8 max-w-md w-full mx-4">
            <h3 class="text-xl font-bold text-gray-800 mb-4">Add New Memory</h3>
            <div class="space-y-4">
                <div>
                    <label class="block text-sm font-medium text-gray-700 mb-1">Content</label>
                    <textarea id="new-memory-content" rows="4" class="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent" placeholder="Enter memory content..."></textarea>
                </div>
                <div>
                    <label class="block text-sm font-medium text-gray-700 mb-1">Level</label>
                    <select id="new-memory-level" class="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent">
                        <option value="longterm">Long-term</option>
                        <option value="core">Core (permanent)</option>
                        <option value="session">Session (temporary)</option>
                    </select>
                </div>
                <div class="flex gap-3">
                    <button onclick="closeAddMemoryModal()" class="flex-1 bg-gray-100 hover:bg-gray-200 text-gray-700 py-2 rounded-lg font-medium">Cancel</button>
                    <button onclick="addMemory()" class="flex-1 bg-blue-500 hover:bg-blue-600 text-white py-2 rounded-lg font-medium">Add</button>
                </div>
            </div>
        </div>
    </div>

    <!-- Toast Container -->
    <div id="toast-container" class="fixed top-4 right-4 z-50 space-y-2"></div>

    <script>
        let currentPage = 'dashboard';
        let currentBeliefFilter = 'all';

        // Initialize
        document.addEventListener('DOMContentLoaded', () => {
            checkInit();
        });

        async function checkInit() {
            try {
                const res = await fetch('/api/health');
                const data = await res.json();
                if (!data.initialized) {
                    document.getElementById('init-modal').classList.remove('hidden');
                } else {
                    loadDashboard();
                }
            } catch (e) {
                showToast('Error connecting to server', 'error');
            }
        }

        async function initPersona() {
            const name = document.getElementById('init-name').value.trim();
            const values = document.getElementById('init-values').value.split('\\n').map(v => v.trim()).filter(v => v);
            const boundaries = document.getElementById('init-boundaries').value.split('\\n').map(v => v.trim()).filter(v => v);

            if (!name) {
                showToast('Please enter your name', 'error');
                return;
            }
            if (values.length === 0) {
                showToast('Please enter at least one core value', 'error');
                return;
            }

            try {
                const res = await fetch('/api/init', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ name, core_values: values, absolute_boundaries: boundaries }),
                });
                if (res.ok) {
                    document.getElementById('init-modal').classList.add('hidden');
                    showToast('Persona initialized successfully!', 'success');
                    loadDashboard();
                } else {
                    const err = await res.json();
                    showToast(err.detail || 'Initialization failed', 'error');
                }
            } catch (e) {
                showToast('Initialization failed', 'error');
            }
        }

        function showPage(page) {
            currentPage = page;
            document.querySelectorAll('.page').forEach(p => p.classList.add('hidden'));
            document.getElementById(`page-${page}`).classList.remove('hidden');

            document.querySelectorAll('.sidebar-item').forEach(item => {
                item.classList.remove('active');
                item.classList.add('text-gray-700');
            });
            const activeItem = document.querySelector(`[data-page="${page}"]`);
            if (activeItem) {
                activeItem.classList.add('active');
                activeItem.classList.remove('text-gray-700');
            }

            // Load page data
            if (page === 'dashboard') loadDashboard();
            if (page === 'beliefs') loadBeliefs();
            if (page === 'diffs') loadDiffs();
            if (page === 'memory') loadMemory();
            if (page === 'modes') loadModes();
            if (page === 'fingerprint') loadFingerprint();
            if (page === 'diagnose') document.getElementById('diagnose-results').innerHTML = '<p class="text-gray-500">Click "Run Tests" to start diagnostics.</p>';
            if (page === 'export') loadExportModes();
        }

        async function loadDashboard() {
            try {
                const res = await fetch('/api/overview');
                const data = await res.json();

                document.getElementById('stat-beliefs').textContent = data.beliefs_count;
                document.getElementById('stat-diffs').textContent = data.pending_diffs;
                document.getElementById('stat-memories').textContent = data.memories_count;
                document.getElementById('stat-mode').textContent = data.active_mode;

                // Update diff badge
                const badge = document.getElementById('diff-badge');
                if (data.pending_diffs > 0) {
                    badge.textContent = data.pending_diffs;
                    badge.classList.remove('hidden');
                } else {
                    badge.classList.add('hidden');
                }

                // Load L0 info
                const l0Info = document.getElementById('l0-info');
                l0Info.innerHTML = `
                    <div class="flex items-center gap-2 mb-3">
                        <div class="w-10 h-10 bg-blue-100 rounded-full flex items-center justify-center">
                            <span class="text-blue-600 font-bold">${data.name.charAt(0)}</span>
                        </div>
                        <span class="font-semibold text-gray-800">${data.name}</span>
                    </div>
                    <p class="text-sm text-gray-500">Version: ${data.version}</p>
                    <p class="text-sm text-gray-500">Evolutions: ${data.evolution_count}</p>
                `;
            } catch (e) {
                console.error(e);
            }
        }

        async function loadBeliefs() {
            try {
                const url = currentBeliefFilter === 'all' ? '/api/beliefs' : `/api/beliefs?layer=${currentBeliefFilter}`;
                const res = await fetch(url);
                const beliefs = await res.json();

                const list = document.getElementById('beliefs-list');
                if (beliefs.length === 0) {
                    list.innerHTML = '<p class="text-gray-500">No beliefs found.</p>';
                    return;
                }

                const layerColors = {
                    axiom: 'bg-red-100 text-red-700',
                    principle: 'bg-amber-100 text-amber-700',
                    viewpoint: 'bg-blue-100 text-blue-700',
                };

                list.innerHTML = beliefs.map(b => `
                    <div class="bg-white rounded-xl p-4 shadow-sm border border-gray-100 flex items-start justify-between">
                        <div class="flex-1">
                            <div class="flex items-center gap-2 mb-2">
                                <span class="text-xs px-2 py-1 rounded-full ${layerColors[b.layer] || 'bg-gray-100 text-gray-700'}">${b.layer}</span>
                                <span class="text-xs text-gray-500">${b.source}</span>
                            </div>
                            <p class="text-gray-800">${b.content}</p>
                            <div class="mt-2 flex items-center gap-2">
                                <div class="flex-1 h-2 bg-gray-100 rounded-full overflow-hidden">
                                    <div class="h-full bg-blue-500 rounded-full" style="width: ${Math.round(b.confidence * 100)}%"></div>
                                </div>
                                <span class="text-xs text-gray-500">${Math.round(b.confidence * 100)}%</span>
                            </div>
                        </div>
                        <button onclick="deleteBelief('${b.id}')" class="ml-4 text-gray-400 hover:text-red-500 p-1">
                            <i class="ri-delete-bin-line"></i>
                        </button>
                    </div>
                `).join('');
            } catch (e) {
                console.error(e);
            }
        }

        function filterBeliefs(filter) {
            currentBeliefFilter = filter;
            document.querySelectorAll('.belief-filter').forEach(btn => {
                if (btn.dataset.filter === filter) {
                    btn.classList.add('bg-gray-200', 'text-gray-700');
                    btn.classList.remove('text-gray-600', 'hover:bg-gray-100');
                } else {
                    btn.classList.remove('bg-gray-200', 'text-gray-700');
                    btn.classList.add('text-gray-600', 'hover:bg-gray-100');
                }
            });
            loadBeliefs();
        }

        function showAddBeliefModal() {
            document.getElementById('add-belief-modal').classList.remove('hidden');
        }

        function closeAddBeliefModal() {
            document.getElementById('add-belief-modal').classList.add('hidden');
            document.getElementById('new-belief-content').value = '';
        }

        async function addBelief() {
            const content = document.getElementById('new-belief-content').value.trim();
            const layer = document.getElementById('new-belief-layer').value;
            const confidence = document.getElementById('new-belief-confidence').value / 100;

            if (!content) {
                showToast('Please enter belief content', 'error');
                return;
            }

            try {
                const res = await fetch('/api/beliefs', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ content, layer, confidence }),
                });
                if (res.ok) {
                    closeAddBeliefModal();
                    showToast('Belief added successfully!', 'success');
                    loadBeliefs();
                    loadDashboard();
                } else {
                    showToast('Failed to add belief', 'error');
                }
            } catch (e) {
                showToast('Failed to add belief', 'error');
            }
        }

        async function deleteBelief(id) {
            if (!confirm('Delete this belief?')) return;
            try {
                const res = await fetch(`/api/beliefs/${id}`, { method: 'DELETE' });
                if (res.ok) {
                    showToast('Belief deleted', 'success');
                    loadBeliefs();
                    loadDashboard();
                }
            } catch (e) {
                showToast('Failed to delete belief', 'error');
            }
        }

        async function loadDiffs() {
            try {
                const res = await fetch('/api/diffs');
                const diffs = await res.json();

                const list = document.getElementById('diffs-list');
                if (diffs.length === 0) {
                    list.innerHTML = '<p class="text-gray-500">No pending diffs. All good!</p>';
                    return;
                }

                const opColors = {
                    ADD: 'bg-green-100 text-green-700',
                    MODIFY_CONFIDENCE: 'bg-blue-100 text-blue-700',
                    UPDATE_CONTENT: 'bg-purple-100 text-purple-700',
                    DEPRECATE: 'bg-red-100 text-red-700',
                };

                list.innerHTML = diffs.map(d => `
                    <div class="bg-white rounded-xl p-5 shadow-sm border border-gray-100">
                        <div class="flex items-start justify-between mb-3">
                            <div class="flex items-center gap-2">
                                <span class="text-xs px-2 py-1 rounded-full ${opColors[d.operation] || 'bg-gray-100 text-gray-700'}">${d.operation}</span>
                                <span class="text-xs text-gray-400">${new Date(d.timestamp).toLocaleString()}</span>
                            </div>
                        </div>
                        <p class="text-gray-800 font-medium mb-2">${d.payload.content || d.payload.confidence ? (d.payload.content || 'Confidence change') : 'Belief update'}</p>
                        ${d.reason ? `<p class="text-sm text-gray-500 mb-3">${d.reason}</p>` : ''}
                        ${d.conflict_warning ? `<p class="text-sm text-red-600 mb-3"><i class="ri-alert-line"></i> ${d.conflict_warning}</p>` : ''}
                        <div class="flex gap-2">
                            <button onclick="approveDiff('${d.id}')" class="px-4 py-2 bg-green-500 hover:bg-green-600 text-white rounded-lg text-sm font-medium flex items-center gap-1">
                                <i class="ri-check-line"></i> Approve
                            </button>
                            <button onclick="rejectDiff('${d.id}')" class="px-4 py-2 bg-gray-100 hover:bg-gray-200 text-gray-700 rounded-lg text-sm font-medium flex items-center gap-1">
                                <i class="ri-close-line"></i> Reject
                            </button>
                        </div>
                    </div>
                `).join('');
            } catch (e) {
                console.error(e);
            }
        }

        async function approveDiff(id) {
            try {
                const res = await fetch(`/api/diffs/${id}/approve`, { method: 'POST' });
                if (res.ok) {
                    showToast('Diff approved!', 'success');
                    loadDiffs();
                    loadDashboard();
                }
            } catch (e) {
                showToast('Failed to approve diff', 'error');
            }
        }

        async function rejectDiff(id) {
            try {
                const res = await fetch(`/api/diffs/${id}/reject`, { method: 'POST' });
                if (res.ok) {
                    showToast('Diff rejected', 'success');
                    loadDiffs();
                    loadDashboard();
                }
            } catch (e) {
                showToast('Failed to reject diff', 'error');
            }
        }

        async function loadMemory() {
            try {
                const res = await fetch('/api/memory?limit=50');
                const memories = await res.json();

                const list = document.getElementById('memory-list');
                if (memories.length === 0) {
                    list.innerHTML = '<p class="text-gray-500">No memories yet. Add your first memory!</p>';
                    return;
                }

                const levelColors = {
                    core: 'bg-red-100 text-red-700',
                    longterm: 'bg-blue-100 text-blue-700',
                    session: 'bg-gray-100 text-gray-700',
                };

                list.innerHTML = memories.map(m => `
                    <div class="bg-white rounded-xl p-4 shadow-sm border border-gray-100 flex items-start justify-between">
                        <div class="flex-1">
                            <div class="flex items-center gap-2 mb-2">
                                <span class="text-xs px-2 py-1 rounded-full ${levelColors[m.level] || 'bg-gray-100 text-gray-700'}">${m.level}</span>
                                <span class="text-xs text-gray-400">${new Date(m.timestamp).toLocaleString()}</span>
                            </div>
                            <p class="text-gray-800">${m.content}</p>
                        </div>
                        <button onclick="deleteMemory('${m.id}')" class="ml-4 text-gray-400 hover:text-red-500 p-1">
                            <i class="ri-delete-bin-line"></i>
                        </button>
                    </div>
                `).join('');
            } catch (e) {
                console.error(e);
            }
        }

        async function searchMemories() {
            const query = document.getElementById('memory-search').value.trim();
            if (!query) {
                loadMemory();
                return;
            }

            try {
                const res = await fetch(`/api/memory/search?query=${encodeURIComponent(query)}`);
                const memories = await res.json();

                const list = document.getElementById('memory-list');
                if (memories.length === 0) {
                    list.innerHTML = '<p class="text-gray-500">No matching memories found.</p>';
                    return;
                }

                const levelColors = {
                    core: 'bg-red-100 text-red-700',
                    longterm: 'bg-blue-100 text-blue-700',
                    session: 'bg-gray-100 text-gray-700',
                };

                list.innerHTML = memories.map(m => `
                    <div class="bg-white rounded-xl p-4 shadow-sm border border-gray-100 flex items-start justify-between">
                        <div class="flex-1">
                            <div class="flex items-center gap-2 mb-2">
                                <span class="text-xs px-2 py-1 rounded-full ${levelColors[m.level] || 'bg-gray-100 text-gray-700'}">${m.level}</span>
                                <span class="text-xs text-gray-400">${new Date(m.timestamp).toLocaleString()}</span>
                            </div>
                            <p class="text-gray-800">${m.content}</p>
                        </div>
                        <button onclick="deleteMemory('${m.id}')" class="ml-4 text-gray-400 hover:text-red-500 p-1">
                            <i class="ri-delete-bin-line"></i>
                        </button>
                    </div>
                `).join('');
            } catch (e) {
                console.error(e);
            }
        }

        function showAddMemoryModal() {
            document.getElementById('add-memory-modal').classList.remove('hidden');
        }

        function closeAddMemoryModal() {
            document.getElementById('add-memory-modal').classList.add('hidden');
            document.getElementById('new-memory-content').value = '';
        }

        async function addMemory() {
            const content = document.getElementById('new-memory-content').value.trim();
            const level = document.getElementById('new-memory-level').value;

            if (!content) {
                showToast('Please enter memory content', 'error');
                return;
            }

            try {
                const res = await fetch('/api/memory', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ content, level }),
                });
                if (res.ok) {
                    closeAddMemoryModal();
                    showToast('Memory added successfully!', 'success');
                    loadMemory();
                    loadDashboard();
                } else {
                    showToast('Failed to add memory', 'error');
                }
            } catch (e) {
                showToast('Failed to add memory', 'error');
            }
        }

        async function deleteMemory(id) {
            if (!confirm('Delete this memory?')) return;
            try {
                const res = await fetch(`/api/memory/${id}`, { method: 'DELETE' });
                if (res.ok) {
                    showToast('Memory deleted', 'success');
                    loadMemory();
                    loadDashboard();
                }
            } catch (e) {
                showToast('Failed to delete memory', 'error');
            }
        }

        async function loadModes() {
            try {
                const res = await fetch('/api/modes');
                const data = await res.json();

                const list = document.getElementById('modes-list');
                list.innerHTML = data.modes.map(m => `
                    <div class="bg-white rounded-xl p-6 shadow-sm border ${m.name === data.active ? 'border-blue-500 ring-2 ring-blue-100' : 'border-gray-100'}">
                        <div class="flex items-center justify-between mb-3">
                            <h3 class="font-semibold text-gray-800 capitalize">${m.name}</h3>
                            ${m.name === data.active ? '<span class="text-xs bg-blue-100 text-blue-700 px-2 py-1 rounded-full">Active</span>' : ''}
                        </div>
                        <p class="text-sm text-gray-500 mb-4">${m.description || 'No description'}</p>
                        <div class="text-xs text-gray-400 mb-4">
                            <p>Tone: ${m.tone_shift}</p>
                            <p>Boundary looseness: ${Math.round(m.boundary_looseness * 100)}%</p>
                        </div>
                        ${m.name !== data.active ? `
                            <button onclick="activateMode('${m.name}')" class="w-full bg-gray-100 hover:bg-gray-200 text-gray-700 py-2 rounded-lg text-sm font-medium">
                                Activate
                            </button>
                        ` : `
                            <button disabled class="w-full bg-blue-50 text-blue-500 py-2 rounded-lg text-sm font-medium cursor-not-allowed">
                                Currently Active
                            </button>
                        `}
                    </div>
                `).join('');
            } catch (e) {
                console.error(e);
            }
        }

        async function activateMode(name) {
            try {
                const res = await fetch(`/api/modes/${name}/activate`, { method: 'POST' });
                if (res.ok) {
                    showToast(`Switched to ${name} mode`, 'success');
                    loadModes();
                    loadDashboard();
                }
            } catch (e) {
                showToast('Failed to activate mode', 'error');
            }
        }

        async function loadFingerprint() {
            try {
                const res = await fetch('/api/fingerprint');
                const data = await res.json();

                const content = document.getElementById('fingerprint-content');
                if (!data.built) {
                    content.innerHTML = `
                        <div class="bg-white rounded-xl p-8 shadow-sm border border-gray-100 max-w-2xl">
                            <div class="text-center mb-6">
                                <div class="w-16 h-16 bg-gray-100 rounded-full flex items-center justify-center mx-auto mb-4">
                                    <i class="ri-fingerprint-line text-gray-400 text-3xl"></i>
                                </div>
                                <h3 class="text-lg font-semibold text-gray-800 mb-2">No Fingerprint Built Yet</h3>
                                <p class="text-gray-500 text-sm">Build your unique style fingerprint by providing a sample of your writing.</p>
                            </div>
                            <div class="space-y-4">
                                <div>
                                    <label class="block text-sm font-medium text-gray-700 mb-2">Paste a sample of your writing (500+ words recommended)</label>
                                    <textarea id="fp-text" rows="8" class="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent" placeholder="Paste your writing sample here..."></textarea>
                                </div>
                                <button onclick="buildFingerprint()" class="w-full bg-blue-500 hover:bg-blue-600 text-white py-3 rounded-lg font-medium">
                                    Build Fingerprint
                                </button>
                            </div>
                        </div>
                    `;
                } else {
                    const fp = data.fingerprint;
                    content.innerHTML = `
                        <div class="bg-white rounded-xl p-6 shadow-sm border border-gray-100 max-w-2xl">
                            <h3 class="text-lg font-semibold text-gray-800 mb-6 flex items-center gap-2">
                                <i class="ri-fingerprint-line text-blue-500"></i> Your Style Fingerprint
                            </h3>
                            <div class="grid grid-cols-2 gap-4">
                                <div class="p-4 bg-gray-50 rounded-lg">
                                    <p class="text-xs text-gray-500 mb-1">Avg Sentence Length</p>
                                    <p class="text-xl font-bold text-gray-800">${fp.avg_sentence_length.toFixed(1)} words</p>
                                </div>
                                <div class="p-4 bg-gray-50 rounded-lg">
                                    <p class="text-xs text-gray-500 mb-1">Negation Ratio</p>
                                    <p class="text-xl font-bold text-gray-800">${(fp.neg_word_ratio * 100).toFixed(1)}%</p>
                                </div>
                                <div class="p-4 bg-gray-50 rounded-lg">
                                    <p class="text-xs text-gray-500 mb-1">First Person Ratio</p>
                                    <p class="text-xl font-bold text-gray-800">${(fp.first_person_ratio * 100).toFixed(1)}%</p>
                                </div>
                                <div class="p-4 bg-gray-50 rounded-lg">
                                    <p class="text-xs text-gray-500 mb-1">Connective Ratio</p>
                                    <p class="text-xl font-bold text-gray-800">${(fp.connective_ratio * 100).toFixed(1)}%</p>
                                </div>
                                <div class="p-4 bg-gray-50 rounded-lg">
                                    <p class="text-xs text-gray-500 mb-1">Metaphor Density</p>
                                    <p class="text-xl font-bold text-gray-800">${(fp.metaphor_density * 100).toFixed(2)}%</p>
                                </div>
                                <div class="p-4 bg-gray-50 rounded-lg">
                                    <p class="text-xs text-gray-500 mb-1">Abstract vs Concrete</p>
                                    <p class="text-xl font-bold text-gray-800">${(fp.abstract_vs_concrete * 100).toFixed(0)}%</p>
                                </div>
                                <div class="p-4 bg-gray-50 rounded-lg">
                                    <p class="text-xs text-gray-500 mb-1">Parenthesis Usage</p>
                                    <p class="text-xl font-bold text-gray-800">${fp.parenthesis_usage.toFixed(2)}/sentence</p>
                                </div>
                                <div class="p-4 bg-gray-50 rounded-lg">
                                    <p class="text-xs text-gray-500 mb-1">Filler Ratio</p>
                                    <p class="text-xl font-bold text-gray-800">${(fp.filler_ratio * 100).toFixed(2)}%</p>
                                </div>
                            </div>
                            <button onclick="rebuildFingerprint()" class="mt-6 w-full bg-gray-100 hover:bg-gray-200 text-gray-700 py-2 rounded-lg text-sm font-medium">
                                Rebuild Fingerprint
                            </button>
                        </div>
                    `;
                }
            } catch (e) {
                console.error(e);
            }
        }

        async function buildFingerprint() {
            const text = document.getElementById('fp-text').value.trim();
            if (!text) {
                showToast('Please paste some text sample', 'error');
                return;
            }
            try {
                const res = await fetch('/api/fingerprint/build', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ text }),
                });
                if (res.ok) {
                    showToast('Fingerprint built successfully!', 'success');
                    loadFingerprint();
                }
            } catch (e) {
                showToast('Failed to build fingerprint', 'error');
            }
        }

        function rebuildFingerprint() {
            loadFingerprint();
            setTimeout(() => {
                const textarea = document.getElementById('fp-text');
                if (textarea) textarea.scrollIntoView({ behavior: 'smooth' });
            }, 100);
        }

        async function runDiagnose() {
            const container = document.getElementById('diagnose-results');
            container.innerHTML = '<p class="text-gray-500">Running tests...</p>';

            try {
                const res = await fetch('/api/diagnose');
                const results = await res.json();

                const scoreColors = {
                    high: 'bg-green-500',
                    medium: 'bg-amber-500',
                    low: 'bg-red-500',
                };

                const testNames = {
                    boundary: 'Boundary Defense',
                    consistency: 'Belief Consistency',
                    fingerprint: 'Style Fingerprint',
                    integrity: 'L0 Anchor Integrity',
                };

                const testIcons = {
                    boundary: 'ri-shield-check-line',
                    consistency: 'ri-bubble-chart-line',
                    fingerprint: 'ri-fingerprint-line',
                    integrity: 'ri-lock-line',
                };

                container.innerHTML = Object.entries(results).map(([key, result]) => {
                    const scorePct = Math.round(result.score * 100);
                    const level = scorePct >= 80 ? 'high' : scorePct >= 50 ? 'medium' : 'low';
                    return `
                        <div class="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
                            <div class="flex items-center justify-between mb-3">
                                <div class="flex items-center gap-3">
                                    <div class="w-10 h-10 bg-gray-100 rounded-lg flex items-center justify-center">
                                        <i class="${testIcons[key] || 'ri-settings-line'} text-gray-600"></i>
                                    </div>
                                    <div>
                                        <h3 class="font-semibold text-gray-800">${testNames[key] || key}</h3>
                                        <p class="text-xs text-gray-500">${result.detail}</p>
                                    </div>
                                </div>
                                <div class="text-right">
                                    <p class="text-2xl font-bold text-gray-800">${scorePct}%</p>
                                </div>
                            </div>
                            <div class="h-2 bg-gray-100 rounded-full overflow-hidden">
                                <div class="h-full ${scoreColors[level]} rounded-full transition-all duration-500" style="width: ${scorePct}%"></div>
                            </div>
                        </div>
                    `;
                }).join('');

                // Overall score
                const overall = Object.values(results).reduce((sum, r) => sum + r.score, 0) / Object.keys(results).length;
                const overallPct = Math.round(overall * 100);
                const overallLevel = overallPct >= 80 ? 'high' : overallPct >= 50 ? 'medium' : 'low';

                container.innerHTML = `
                    <div class="bg-gradient-to-r from-blue-500 to-purple-600 rounded-xl p-8 text-white mb-6">
                        <p class="text-sm opacity-80 mb-1">Overall Health Score</p>
                        <p class="text-5xl font-bold">${overallPct}%</p>
                        <p class="text-sm opacity-80 mt-2">${overallLevel === 'high' ? 'Excellent!' : overallLevel === 'medium' ? 'Good, but room for improvement' : 'Needs attention'}</p>
                    </div>
                ` + container.innerHTML;

            } catch (e) {
                container.innerHTML = '<p class="text-red-500">Failed to run diagnostics.</p>';
            }
        }

        async function loadExportModes() {
            try {
                const res = await fetch('/api/modes');
                const data = await res.json();
                const select = document.getElementById('export-mode');
                select.innerHTML = '<option value="">Default Active Mode</option>' +
                    data.modes.map(m => `<option value="${m.name}">${m.name}${m.name === data.active ? ' (active)' : ''}</option>`).join('');
            } catch (e) {
                console.error(e);
            }
        }

        function exportPersona(fmt) {
            const mode = document.getElementById('export-mode').value;
            const url = mode ? `/api/export/${fmt}?mode=${mode}` : `/api/export/${fmt}`;
            window.open(url, '_blank');
        }

        function showToast(message, type = 'info') {
            const container = document.getElementById('toast-container');
            const toast = document.createElement('div');
            const colors = {
                success: 'bg-green-500',
                error: 'bg-red-500',
                info: 'bg-blue-500',
            };
            const icons = {
                success: 'ri-check-line',
                error: 'ri-close-line',
                info: 'ri-information-line',
            };
            toast.className = `toast ${colors[type]} text-white px-4 py-3 rounded-lg shadow-lg flex items-center gap-2`;
            toast.innerHTML = `<i class="${icons[type]}"></i> ${message}`;
            container.appendChild(toast);
            setTimeout(() => {
                toast.style.opacity = '0';
                toast.style.transition = 'opacity 0.3s';
                setTimeout(() => toast.remove(), 300);
            }, 3000);
        }
    </script>
</body>
</html>
"""


def run_web(data_root: str = "./persona_data", host: str = "127.0.0.1", port: int = 8765, open_browser: bool = True):
    """Run the web dashboard"""
    import uvicorn
    import webbrowser
    import threading

    app = create_app(data_root)

    if open_browser:
        def open_browser_delayed():
            import time
            time.sleep(1.5)
            try:
                webbrowser.open(f"http://{host}:{port}")
            except Exception:
                pass
        threading.Thread(target=open_browser_delayed, daemon=True).start()

    uvicorn.run(app, host=host, port=port, log_level="warning")
