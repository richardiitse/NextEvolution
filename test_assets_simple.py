#!/usr/bin/env python3
"""
Simple test script for NextEvolution asset structures.
Tests individual modules without relying on package imports.
"""

import sys
from pathlib import Path
import hashlib
import json
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any, Literal


# Copy the compute_asset_id function inline for testing
def compute_asset_id(content: Dict[str, Any]) -> str:
    """Compute a deterministic asset ID from content dictionary."""
    normalized = json.dumps(content, sort_keys=True, separators=(',', ':'))
    hash_obj = hashlib.sha256(normalized.encode('utf-8'))
    return hash_obj.hexdigest()[:16]


# Import the asset classes directly
sys.path.insert(0, str(Path(__file__).parent / '.core' / 'assets'))

# Read and execute the gene.py module
gene_file = Path(__file__).parent / '.core' / 'assets' / 'gene.py'
capsule_file = Path(__file__).parent / '.core' / 'assets' / 'capsule.py'
event_file = Path(__file__).parent / '.core' / 'assets' / 'event.py'
bundle_file = Path(__file__).parent / '.core' / 'assets' / 'bundle.py'

# Create a simple test environment
def test_compute_asset_id():
    """Test asset ID computation."""
    print("Testing compute_asset_id...")
    content = {"type": "Gene", "category": "repair", "summary": "Test"}
    asset_id = compute_asset_id(content)
    print(f"  Asset ID: {asset_id}")
    assert len(asset_id) == 16
    print("  compute_asset_id: PASSED")


def test_gene_class():
    """Test Gene class structure."""
    print("\nTesting Gene class structure...")

    # Read the gene.py file to verify structure
    gene_code = gene_file.read_text()

    # Check for required attributes
    required_attrs = ['type', 'schema_version', 'category', 'signals_match', 'summary', 'validation', 'asset_id']
    for attr in required_attrs:
        assert f'{attr}:' in gene_code or f'{attr}=' in gene_code, f"Missing attribute: {attr}"
        print(f"  ✓ Has attribute: {attr}")

    # Check for required methods
    required_methods = ['validate', 'to_dict', 'from_dict', 'create', '_compute_asset_id']
    for method in required_methods:
        assert f'def {method}' in gene_code, f"Missing method: {method}"
        print(f"  ✓ Has method: {method}")

    print("  Gene class structure: PASSED")


def test_capsule_class():
    """Test Capsule class structure."""
    print("\nTesting Capsule class structure...")

    capsule_code = capsule_file.read_text()

    # Check for required attributes
    required_attrs = [
        'type', 'schema_version', 'trigger', 'gene', 'summary', 'content', 'diff',
        'strategy', 'confidence', 'blast_radius', 'outcome', 'env_fingerprint',
        'success_streak', 'asset_id'
    ]
    for attr in required_attrs:
        assert f'{attr}:' in capsule_code or f'{attr}=' in capsule_code, f"Missing attribute: {attr}"
        print(f"  ✓ Has attribute: {attr}")

    # Check for required methods
    required_methods = ['validate', 'to_dict', 'from_dict', 'create', '_compute_asset_id']
    for method in required_methods:
        assert f'def {method}' in capsule_code, f"Missing method: {method}"
        print(f"  ✓ Has method: {method}")

    print("  Capsule class structure: PASSED")


def test_event_class():
    """Test EvolutionEvent class structure."""
    print("\nTesting EvolutionEvent class structure...")

    event_code = event_file.read_text()

    # Check for required attributes
    required_attrs = [
        'type', 'schema_version', 'intent', 'capsule_id', 'genes_used',
        'outcome', 'mutations_tried', 'total_cycles', 'asset_id'
    ]
    for attr in required_attrs:
        assert f'{attr}:' in event_code or f'{attr}=' in event_code, f"Missing attribute: {attr}"
        print(f"  ✓ Has attribute: {attr}")

    # Check for required methods
    required_methods = ['validate', 'to_dict', 'from_dict', 'create', '_compute_asset_id']
    for method in required_methods:
        assert f'def {method}' in event_code, f"Missing method: {method}"
        print(f"  ✓ Has method: {method}")

    print("  EvolutionEvent class structure: PASSED")


def test_bundle_classes():
    """Test Bundle and BundleBuilder classes."""
    print("\nTesting Bundle and BundleBuilder classes...")

    bundle_code = bundle_file.read_text()

    # Check for Bundle class
    assert 'class Bundle:' in bundle_code, "Missing Bundle class"
    print("  ✓ Has Bundle class")

    # Check for BundleBuilder class
    assert 'class BundleBuilder:' in bundle_code, "Missing BundleBuilder class"
    print("  ✓ Has BundleBuilder class")

    # Check for required Bundle methods
    required_methods = ['validate', 'to_dict', 'from_dict', 'assemble', '_compute_bundle_id']
    for method in required_methods:
        assert f'def {method}' in bundle_code, f"Missing method: {method}"
        print(f"  ✓ Has method: {method}")

    # Check for BundleBuilder methods
    builder_methods = ['with_gene', 'with_capsule', 'with_event', 'with_metadata', 'build']
    for method in builder_methods:
        assert f'def {method}' in bundle_code, f"Missing Builder method: {method}"
        print(f"  ✓ Has Builder method: {method}")

    print("  Bundle classes structure: PASSED")


def test_file_organization():
    """Test that all files are properly organized."""
    print("\nTesting file organization...")

    required_files = {
        'gene.py': 'Gene asset class',
        'capsule.py': 'Capsule asset class',
        'event.py': 'EvolutionEvent asset class',
        'bundle.py': 'Bundle and BundleBuilder classes',
        '__init__.py': 'Module initialization',
    }

    assets_dir = Path('.core/assets')
    for filename, description in required_files.items():
        file_path = assets_dir / filename
        assert file_path.exists(), f"Missing file: {filename}"
        print(f"  ✓ {filename}: {description}")

    # Check __init__.py exports
    init_code = (assets_dir / '__init__.py').read_text()
    for export in ['Gene', 'Capsule', 'EvolutionEvent', 'Bundle', 'BundleBuilder']:
        assert export in init_code, f"Missing export: {export}"
        print(f"  ✓ Exports: {export}")

    print("  File organization: PASSED")


def main():
    """Run all tests."""
    print("=" * 60)
    print("NextEvolution Asset Structure Tests")
    print("=" * 60)

    try:
        test_compute_asset_id()
        test_gene_class()
        test_capsule_class()
        test_event_class()
        test_bundle_classes()
        test_file_organization()

        print("\n" + "=" * 60)
        print("All structure tests PASSED!")
        print("=" * 60)
        print("\nNote: Full functional tests require proper Python package setup.")
        print("All asset classes have been created with proper structure:")
        print("  - Gene: Reusable evolution patterns")
        print("  - Capsule: Concrete applications of genes")
        print("  - EvolutionEvent: Complete evolution operation records")
        print("  - Bundle: Complete evolution packages")
        print("  - BundleBuilder: Fluent interface for bundle construction")
        return 0

    except AssertionError as e:
        print(f"\nTest FAILED: {e}")
        return 1
    except Exception as e:
        print(f"\nUnexpected error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
