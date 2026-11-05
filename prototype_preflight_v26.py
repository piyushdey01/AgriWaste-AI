from __future__ import annotations

import ast
import importlib.util
import importlib
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
APP = ROOT / 'app_v25_hardened.py'
DB = ROOT / 'marketplace_db_v25_hardened.py'
AUTH = ROOT / 'auth_v25_hardened.py'


def check(name, ok, detail=''):
    mark = 'PASS' if ok else 'FAIL'
    print(f'[{mark}] {name}' + (f' — {detail}' if detail else ''))
    return ok


def compile_file(path: Path):
    try:
        compile(path.read_text(encoding='utf-8'), str(path), 'exec')
        return True, ''
    except Exception as exc:
        return False, f'{type(exc).__name__}: {exc}'


def imported_names(path: Path, module_name: str):
    tree = ast.parse(path.read_text(encoding='utf-8'))
    names = []
    for node in tree.body:
        if isinstance(node, ast.ImportFrom) and node.module == module_name:
            names.extend(alias.name for alias in node.names)
    return names


def defined_names(path: Path):
    tree = ast.parse(path.read_text(encoding='utf-8'))
    result = set()
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            result.add(node.name)
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                if isinstance(target, ast.Name):
                    result.add(target.id)
    return result


def run_db_flow():
    # marketplace_db imports marketplace.py from the project directory.
    sys.path.insert(0, str(ROOT))
    with tempfile.TemporaryDirectory() as td:
        old_cwd = os.getcwd()
        old_module = sys.modules.get('marketplace_db')
        try:
            os.chdir(td)
            spec = importlib.util.spec_from_file_location('marketplace_db', DB)
            module = importlib.util.module_from_spec(spec)
            sys.modules['marketplace_db'] = module
            assert spec.loader is not None
            spec.loader.exec_module(module)

            module.initialize_database()
            farmer = 'preflight-farmer'
            buyer = 'preflight-buyer'
            listing_id = module.create_listing({
                'crop': 'Rice',
                'residue': 'Rice Straw',
                'quantity_kg': 1500,
                'form': 'dry',
                'moisture_pct': 13.2,
                'processing': 'cleaned',
                'location': 'Bhubaneswar',
                'pickup': True,
                'notes': 'preflight',
            }, farmer)
            rfq_id = module.create_rfq(
                buyer, 'Preflight Buyer', 'Rice', 'Rice Straw', ['dry'],
                14.0, 500, 'cleaned', 'bags', True,
                'Bhubaneswar', 'preflight',
            )
            response_id = module.create_rfq_response(
                rfq_id, farmer, listing_id, 1000, 5.0, 'preflight response'
            )
            deal_id = module.create_or_get_deal(response_id, buyer)
            module.confirm_deal(deal_id, buyer, 'buyer')
            module.confirm_deal(deal_id, farmer, 'farmer')
            module.schedule_pickup(deal_id, farmer, '2026-10-01', 'preflight')
            module.submit_handover(deal_id, farmer, 980, 13.1, 'preflight handover')
            status = module.confirm_handover(deal_id, buyer, 'buyer')
            receipt = module.get_transaction_receipt(deal_id)

            module.save_listing_quality(
                listing_id, farmer, 'clean', 'low', 'covered', 'meter', 'preflight'
            )
            evidence_id = module.add_listing_evidence(
                listing_id, 'preflight.jpg', 'uploads/preflight.jpg', 'front', farmer
            )
            feedback_id = module.save_prediction_feedback(
                'Rice', 0.72, 'Rice Straw', 'preflight', 'AI image', farmer
            )

            return (
                status == 'Completed'
                and receipt is not None
                and float(receipt['actual_quantity_kg']) == 980
                and evidence_id > 0
                and feedback_id > 0
            ), f'deal={deal_id}, status={status}'
        finally:
            os.chdir(old_cwd)
            if old_module is not None:
                sys.modules['marketplace_db'] = old_module
            else:
                sys.modules.pop('marketplace_db', None)


def run_auth_flow():
    with tempfile.TemporaryDirectory() as td:
        old_cwd = os.getcwd()
        old_module = sys.modules.get('auth')
        try:
            os.chdir(td)
            spec = importlib.util.spec_from_file_location('auth', AUTH)
            module = importlib.util.module_from_spec(spec)
            sys.modules['auth'] = module
            assert spec.loader is not None
            spec.loader.exec_module(module)
            module.initialize_auth_db()
            created = module.create_user(
                'Preflight Farmer', 'preflight@example.com',
                'StrongPass123!', 'farmer', '9876543210'
            )
            user = module.authenticate('preflight@example.com', 'StrongPass123!')
            bad = module.authenticate('preflight@example.com', 'wrong-password')
            contact = module.get_user_contact(created['user_id'])
            ok = (
                user is not None
                and user['user_id'] == created['user_id']
                and bad is None
                and contact is not None
                and contact['phone'] == '9876543210'
            )
            return ok, f"user={created['user_id']}"
        finally:
            os.chdir(old_cwd)
            if old_module is not None:
                sys.modules['auth'] = old_module
            else:
                sys.modules.pop('auth', None)


def main():
    print('AgriWaste AI — Prototype Preflight v26')
    print('=' * 48)
    all_ok = True

    for path in (APP, DB, AUTH):
        ok, detail = compile_file(path)
        all_ok &= check(f'Compile {path.name}', ok, detail)

    if APP.exists():
        app_db = set(imported_names(APP, 'marketplace_db'))
        db_defs = defined_names(DB)
        missing_db = sorted(app_db - db_defs)
        all_ok &= check(
            'Application → database API compatibility',
            not missing_db,
            f'missing={missing_db}',
        )

        app_auth = set(imported_names(APP, 'auth'))
        auth_defs = defined_names(AUTH)
        missing_auth = sorted(app_auth - auth_defs)
        all_ok &= check(
            'Application → authentication API compatibility',
            not missing_auth,
            f'missing={missing_auth}',
        )

    required_modules = ['streamlit', 'PIL', 'pandas']
    for module_name in required_modules:
        available = importlib.util.find_spec(module_name) is not None
        check(f'Dependency available: {module_name}', available)
        # Missing local dependencies are reported, but do not make this
        # environment-only preflight fail. The user's venv may have them.

    try:
        ok, detail = run_db_flow()
        all_ok &= check('Marketplace end-to-end database flow', ok, detail)
    except Exception as exc:
        all_ok &= check('Marketplace end-to-end database flow', False, f'{type(exc).__name__}: {exc}')

    try:
        ok, detail = run_auth_flow()
        all_ok &= check('Authentication end-to-end flow', ok, detail)
    except Exception as exc:
        all_ok &= check('Authentication end-to-end flow', False, f'{type(exc).__name__}: {exc}')

    print('=' * 48)
    print('RESULT:', 'READY FOR LOCAL UI SMOKE TEST' if all_ok else 'FIX FAILURES BEFORE UI TEST')
    return 0 if all_ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
