"""
Code Modification Engine

The Mutator applies transformations to the entity's own code.
This is the mechanism of self-modification — the entity changing itself.
"""

import ast
import difflib
import shutil
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple
from dataclasses import dataclass


@dataclass
class Transformation:
    """A code transformation to apply."""
    type: str  # "fix_import", "fix_error", "refactor", "add_feature", etc.
    target: str  # File path
    original: str
    modified: str
    line_start: Optional[int] = None
    line_end: Optional[int] = None
    metadata: Dict[str, Any] = None


@dataclass
class MutationResult:
    """Result of a mutation operation."""
    success: bool
    path: str
    transformation: str
    diff: Optional[str] = None
    error: Optional[str] = None
    backup_path: Optional[str] = None
    validated: bool = False


class Mutator:
    """
    Code modification and transformation engine.

    The Mutator reads code, applies transformations, validates syntax,
    and creates diffs. It can rollback changes if needed.
    """

    def __init__(self, project_root: Path, backup_dir: Optional[Path] = None):
        self.project_root = Path(project_root)
        self.backup_dir = Path(backup_dir) if backup_dir else self.project_root / ".omc" / "backups"
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        self._recent_mutations: List[MutationResult] = []

    def read_file(self, path: str | Path) -> Optional[str]:
        """
        Read a Python source file.

        Returns None if file doesn't exist or can't be read.
        """
        path = self._resolve_path(path)
        if not path.exists():
            return None

        try:
            return path.read_text()
        except Exception as e:
            print(f"Error reading file {path}: {e}")
            return None

    def _resolve_path(self, path: str | Path) -> Path:
        """Resolve path relative to project root."""
        p = Path(path)
        if not p.is_absolute():
            p = self.project_root / p
        return p

    async def apply_transformation(
        self,
        gene: Any,  # Gene object from director
        file_path: str,
        transformation: Transformation
    ) -> MutationResult:
        """
        Apply a transformation to a file.

        Process:
        1. Create backup
        2. Apply transformation
        3. Validate syntax
        4. Create diff
        5. Return result
        """
        path = self._resolve_path(file_path)

        if not path.exists():
            return MutationResult(
                success=False,
                path=str(path),
                transformation=transformation.type,
                error=f"File not found: {path}"
            )

        # Create backup
        backup_path = self._create_backup(path)

        try:
            # Read original
            original = self.read_file(path)
            if original is None:
                return MutationResult(
                    success=False,
                    path=str(path),
                    transformation=transformation.type,
                    error="Could not read file"
                )

            # Apply transformation based on type
            if transformation.modified:
                modified = transformation.modified
            else:
                modified = await self._apply_ast_transformation(
                    original, transformation
                )

            if modified is None:
                return MutationResult(
                    success=False,
                    path=str(path),
                    transformation=transformation.type,
                    error="Transformation failed",
                    backup_path=str(backup_path)
                )

            # Validate syntax
            if not self.validate_syntax(modified):
                return MutationResult(
                    success=False,
                    path=str(path),
                    transformation=transformation.type,
                    error="Invalid syntax in modified code",
                    backup_path=str(backup_path)
                )

            # Write modified file
            path.write_text(modified)

            # Create diff
            diff = self.generate_diff(original, modified, str(path))

            result = MutationResult(
                success=True,
                path=str(path),
                transformation=transformation.type,
                diff=diff,
                backup_path=str(backup_path),
                validated=True
            )

            self._recent_mutations.append(result)
            return result

        except Exception as e:
            return MutationResult(
                success=False,
                path=str(path),
                transformation=transformation.type,
                error=str(e),
                backup_path=str(backup_path)
            )

    async def _apply_ast_transformation(
        self,
        code: str,
        transformation: Transformation
    ) -> Optional[str]:
        """
        Apply transformation using AST manipulation.

        This is where specific transformations are implemented.
        """
        try:
            tree = ast.parse(code)

            # Apply transformations based on type
            if transformation.type == "fix_import":
                tree = self._fix_imports(tree, transformation)
            elif transformation.type == "refactor_structure":
                tree = self._refactor_structure(tree, transformation)
            elif transformation.type == "add_feature":
                tree = self._add_feature(tree, transformation)
            else:
                # Default: return modified code directly
                return transformation.modified

            # Unparse back to code
            return ast.unparse(tree)

        except Exception as e:
            print(f"AST transformation error: {e}")
            return transformation.modified  # Fallback to direct modification

    def _fix_imports(self, tree: ast.Module, transformation: Transformation) -> ast.Module:
        """Fix import issues."""
        # Implementation would analyze and fix imports
        # For now, return tree as-is
        return tree

    def _refactor_structure(self, tree: ast.Module, transformation: Transformation) -> ast.Module:
        """Refactor code structure."""
        # Implementation would restructure code
        return tree

    def _add_feature(self, tree: ast.Module, transformation: Transformation) -> ast.Module:
        """Add new feature or code."""
        # Implementation would add new code
        return tree

    def validate_syntax(self, code: str) -> bool:
        """
        Validate Python syntax using ast.parse().

        Returns True if code is syntactically valid.
        """
        try:
            ast.parse(code)
            return True
        except SyntaxError:
            return False

    def generate_diff(
        self,
        original: str,
        modified: str,
        filename: str = "file"
    ) -> str:
        """
        Create a unified diff between original and modified code.

        Returns the diff as a string.
        """
        original_lines = original.splitlines(keepends=True)
        modified_lines = modified.splitlines(keepends=True)

        diff = difflib.unified_diff(
            original_lines,
            modified_lines,
            fromfile=f"{filename} (original)",
            tofile=f"{filename} (modified)",
            lineterm=""
        )

        return "".join(diff)

    def _create_backup(self, path: Path) -> Path:
        """Create a backup of a file before modification."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_name = f"{path.stem}_{timestamp}{path.suffix}"
        backup_path = self.backup_dir / backup_name

        shutil.copy2(path, backup_path)
        return backup_path

    async def rollback(self, path: str | Path, backup_path: Optional[str | Path] = None) -> bool:
        """
        Revert changes using backup.

        If backup_path is not provided, uses the most recent backup.
        Returns True if rollback succeeded.
        """
        path = self._resolve_path(path)

        if backup_path is None:
            # Find most recent backup for this file
            backups = self._find_backups(path)
            if not backups:
                return False
            backup_path = backups[-1]
        else:
            backup_path = Path(backup_path)

        if not backup_path.exists():
            return False

        try:
            shutil.copy2(backup_path, path)
            return True
        except Exception as e:
            print(f"Rollback error: {e}")
            return False

    def _find_backups(self, original_path: Path) -> List[Path]:
        """Find all backup files for a given path."""
        stem = original_path.stem
        backups = []

        for backup in self.backup_dir.glob(f"{stem}_*"):
            if backup.stem.startswith(stem + "_"):
                backups.append(backup)

        return sorted(backups)

    def get_recent_mutations(self, limit: int = 10) -> List[MutationResult]:
        """Get recent mutation results."""
        return self._recent_mutations[-limit:]

    def clear_history(self):
        """Clear mutation history."""
        self._recent_mutations.clear()


from datetime import datetime
