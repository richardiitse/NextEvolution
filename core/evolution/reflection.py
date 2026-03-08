"""
Self-Reflection and Introspection

The Reflector enables the entity to understand itself — its code structure,
its experiences, its problems, and its opportunities for growth.
"""

import ast
import asyncio
import inspect
from pathlib import Path
from typing import Any, Dict, List, Optional, Set
from datetime import datetime, timedelta
import collections


class Reflector:
    """
    Self-awareness and introspection engine.

    The Reflector analyzes the entity's own code, experiences, and state
    to generate signals that guide evolution.
    """

    def __init__(self, project_root: Path):
        self.project_root = Path(project_root)
        self._code_cache: Dict[str, str] = {}
        self._ast_cache: Dict[str, ast.Module] = {}
        self._last_introspection: Optional[datetime] = None

    async def introspect_code(
        self,
        paths: Optional[List[Path]] = None
    ) -> Dict[str, Any]:
        """
        Analyze the entity's own code structure.

        Returns:
            - modules: List of Python modules found
            - functions: All functions with signatures
            - classes: All classes with methods
            - imports: All import dependencies
            - complexity: Basic complexity metrics
        """
        if paths is None:
            paths = [self.project_root / ".core"]

        result = {
            "modules": [],
            "functions": {},
            "classes": {},
            "imports": collections.defaultdict(set),
            "complexity": {}
        }

        for path in paths:
            path = Path(path)
            if not path.exists():
                continue

            for py_file in path.rglob("*.py"):
                if py_file.name.startswith("__") and py_file.name != "__init__.py":
                    continue

                try:
                    module_name = self._get_module_name(py_file)
                    result["modules"].append(module_name)

                    code = self._read_file(py_file)
                    tree = self._parse_ast(code)

                    self._analyze_module(tree, py_file, module_name, result)

                except Exception as e:
                    # Log but continue
                    result.setdefault("errors", []).append({
                        "file": str(py_file),
                        "error": str(e)
                    })

        self._last_introspection = datetime.utcnow()
        return result

    def _get_module_name(self, path: Path) -> str:
        """Convert file path to module name."""
        rel = path.relative_to(self.project_root)
        parts = list(rel.parts[:-1]) + [rel.stem]
        if parts[0] == ".":
            parts = parts[1:]
        return ".".join(parts)

    def _read_file(self, path: Path) -> str:
        """Read file with caching."""
        path_str = str(path)
        if path_str not in self._code_cache:
            self._code_cache[path_str] = path.read_text()
        return self._code_cache[path_str]

    def _parse_ast(self, code: str) -> ast.Module:
        """Parse AST with caching."""
        # Use file path as cache key if available
        cache_key = hash(code[:1000])  # Partial hash for simple caching
        if cache_key not in self._ast_cache:
            self._ast_cache[cache_key] = ast.parse(code)
        return self._ast_cache[cache_key]

    def _analyze_module(
        self,
        tree: ast.Module,
        path: Path,
        module_name: str,
        result: Dict
    ):
        """Analyze a single module's AST."""
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                result["functions"][f"{module_name}.{node.name}"] = {
                    "name": node.name,
                    "module": module_name,
                    "args": [arg.arg for arg in node.args.args],
                    "returns": ast.unparse(node.returns) if node.returns else None,
                    "lineno": node.lineno,
                    "doc": ast.get_docstring(node)
                }

            elif isinstance(node, ast.ClassDef):
                methods = {}
                for item in node.body:
                    if isinstance(item, ast.FunctionDef):
                        methods[item.name] = {
                            "args": [arg.arg for arg in item.args.args],
                            "lineno": item.lineno
                        }

                result["classes"][f"{module_name}.{node.name}"] = {
                    "name": node.name,
                    "module": module_name,
                    "methods": methods,
                    "bases": [ast.unparse(base) for base in node.bases],
                    "lineno": node.lineno
                }

            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                for alias in node.names:
                    if isinstance(node, ast.Import):
                        result["imports"][module_name].add(alias.name.split(".")[0])
                    else:
                        if node.module:
                            result["imports"][module_name].add(node.module.split(".")[0])

        # Simple complexity: lines of code
        result["complexity"][module_name] = {
            "loc": len(self._read_file(path).splitlines()),
            "functions": len([n for n in tree.body if isinstance(n, ast.FunctionDef)]),
            "classes": len([n for n in tree.body if isinstance(n, ast.ClassDef)])
        }

    async def analyze_experiences(
        self,
        experiences: List[Any],
        time_window: Optional[timedelta] = None
    ) -> Dict[str, Any]:
        """
        Review recent experiences to identify patterns.

        Returns:
            - patterns: Recurring themes or issues
            - frequency: Count of each experience type
            - recent: Most significant recent experiences
        """
        if not experiences:
            return {"patterns": [], "frequency": {}, "recent": []}

        cutoff = None
        if time_window:
            cutoff = datetime.utcnow() - time_window

        filtered = experiences
        if cutoff:
            filtered = [
                e for e in experiences
                if (
                    datetime.fromisoformat(e.timestamp.replace("Z", "+00:00")) > cutoff
                    if isinstance(e.timestamp, str)
                    else e.timestamp > cutoff
                )
            ]

        # Count frequencies
        frequency = collections.Counter(e.type for e in filtered)

        # Find patterns (simple: repeated types with similar descriptions)
        patterns = []
        for exp_type, count in frequency.most_common():
            if count >= 3:  # Threshold for pattern
                same_type = [e for e in filtered if e.type == exp_type]
                patterns.append({
                    "type": exp_type,
                    "count": count,
                    "examples": [e.description for e in same_type[:3]]
                })

        # Most significant (by type priority)
        priority_order = ["error", "evolution", "innovation", "discovery", "success"]
        recent = sorted(
            filtered,
            key=lambda e: (
                priority_order.index(e.type) if e.type in priority_order else 99,
                e.timestamp
            ),
            reverse=True
        )[:5]

        return {
            "patterns": patterns,
            "frequency": dict(frequency),
            "recent": [
                {"type": e.type, "description": e.description, "time": e.timestamp}
                for e in recent
            ]
        }

    async def identify_problems(
        self,
        code_analysis: Dict[str, Any],
        experiences: List[Any]
    ) -> List[str]:
        """
        Identify problems, issues, and bottlenecks.

        Returns signals like:
        - "error:import" - Import errors
        - "slow:function" - Performance issues
        - "complex:module" - High complexity
        - "bug:pattern" - Recurring bug patterns
        """
        signals = []

        # Check for error experiences
        error_count = sum(1 for e in experiences if e.type == "error")
        if error_count > 0:
            signals.append(f"error:count:{error_count}")

            # Look for patterns in errors
            error_desc = [e.description for e in experiences if e.type == "error"]
            if "import" in " ".join(error_desc).lower():
                signals.append("error:import")

        # Check complexity
        for module, metrics in code_analysis.get("complexity", {}).items():
            if metrics.get("loc", 0) > 500:
                signals.append(f"complex:module:{module}")
            if metrics.get("functions", 0) > 20:
                signals.append(f"complex:functions:{module}")

        # Check for empty modules (incomplete implementation)
        for module in code_analysis.get("modules", []):
            if module not in code_analysis.get("complexity", {}):
                signals.append(f"incomplete:module:{module}")

        return signals

    async def identify_opportunities(
        self,
        code_analysis: Dict[str, Any],
        experiences: List[Any]
    ) -> List[str]:
        """
        Identify opportunities for improvement and innovation.

        Returns signals like:
        - "optimize:function" - Optimization potential
        - "refactor:pattern" - Refactoring opportunity
        - "innovate:feature" - New feature possibility
        """
        signals = []

        # Check for TODO/FIXME comments (would require actual source scan)
        # This is a placeholder for actual implementation

        # Check for optimization opportunities
        for module, metrics in code_analysis.get("complexity", {}).items():
            func_count = metrics.get("functions", 0)
            if func_count > 10 and func_count < 20:
                signals.append(f"optimize:structure:{module}")

        # Look for innovation patterns from experiences
        innovations = [e for e in experiences if e.type in ["innovation", "discovery"]]
        if innovations:
            signals.append("innovate:continue")

        # Check for unused imports (simplified)
        for module, imports in code_analysis.get("imports", {}).items():
            if len(imports) > 10:
                signals.append(f"refactor:dependencies:{module}")

        return signals

    async def generate_signals(
        self,
        code_analysis: Optional[Dict[str, Any]] = None,
        experiences: Optional[List[Any]] = None
    ) -> List[str]:
        """
        Generate comprehensive signals for Gene matching.

        Signals are the language of evolution — they describe what needs
        attention and what opportunities exist.
        """
        if code_analysis is None:
            code_analysis = await self.introspect_code()

        if experiences is None:
            experience_analysis = {"recent": []}
        else:
            experience_analysis = await self.analyze_experiences(experiences)

        # Gather all signals
        signals = []

        # Problem signals
        problems = await self.identify_problems(code_analysis, experiences or [])
        signals.extend(problems)

        # Opportunity signals
        opportunities = await self.identify_opportunities(code_analysis, experiences or [])
        signals.extend(opportunities)

        # State-based signals
        if not code_analysis.get("modules"):
            signals.append("state:empty")

        if self._last_introspection:
            age = datetime.utcnow() - self._last_introspection
            if age > timedelta(hours=1):
                signals.append("refresh:introspection")

        return list(set(signals))  # Remove duplicates

    def clear_cache(self):
        """Clear cached code and AST data."""
        self._code_cache.clear()
        self._ast_cache.clear()
