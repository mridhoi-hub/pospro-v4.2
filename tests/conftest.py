# Fixture bersama (FakeFirestore, FakeAuth, dan TestClient) untuk pytest tanpa akses jaringan.
# Diimpor otomatis oleh pytest di seluruh berkas tests/test_*.py.

from __future__ import annotations

from dataclasses import dataclass
import threading
from typing import Any, Callable
import uuid

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.repositories.app_repo import AppRepo
from app.repositories.beli_repo import BeliRepo
from app.repositories.draft_repo import DraftRepo
from app.repositories.hutang_repo import HutangRepo
from app.repositories.jual_repo import JualRepo
from app.repositories.menu_repo import MenuRepo
from app.repositories.piutang_repo import PiutangRepo
from app.repositories.rekap_repo import RekapRepo
from app.repositories.users_repo import UsersRepo
from app.routers import auth as auth_router
from app.routers import beli as beli_router
from app.routers import kasir as kasir_router
from app.routers import manual as manual_router
from app.routers import menu as menu_router
from app.routers import rekap as rekap_router
from app.routers import users as users_router
from app.services.atur_service import AturService, get_atur_service
from app.services.auth_service import AuthService, get_auth_service
from app.services.beli_service import BeliService
from app.services.hutang_piutang import (
    HutangPiutangService,
    get_hutang_piutang_service,
)
from app.services.kasir_service import KasirService
from app.services.laporan_service import LaporanService, get_laporan_service
from app.services.manual_service import ManualService
from app.services.menu_service import MenuService
from app.services.rekap_service import RekapService
from app.services.users_service import UsersService


class FakeSnapshot:
    def __init__(self, doc_id: str, data: dict[str, Any] | None) -> None:
        self.id = doc_id
        self._data = data
        self.exists = data is not None

    def to_dict(self) -> dict[str, Any] | None:
        return dict(self._data) if self._data is not None else None


class FakeDocumentRef:
    def __init__(self, store: dict[str, dict[str, Any]], doc_id: str) -> None:
        self._store = store
        self.id = doc_id

    def get(self, transaction: Any = None) -> FakeSnapshot:
        return FakeSnapshot(self.id, self._store.get(self.id))

    def set(self, payload: dict[str, Any], merge: bool = False) -> None:
        if merge and self.id in self._store:
            self._store[self.id].update(payload)
        else:
            self._store[self.id] = dict(payload)

    def update(self, fields: dict[str, Any]) -> None:
        if self.id not in self._store:
            raise KeyError(f"Dokumen {self.id} tidak ada")
        self._store[self.id].update(fields)

    def delete(self) -> None:
        self._store.pop(self.id, None)


class FakeTransaction:
    def delete(self, doc_ref: FakeDocumentRef) -> None:
        doc_ref.delete()


class FakeCollectionRef:
    def __init__(self, store: dict[str, dict[str, Any]]) -> None:
        self._store = store
        self._order_field: str | None = None
        self._descending = False
        self._limit: int | None = None

    def document(self, doc_id: str | None = None) -> FakeDocumentRef:
        return FakeDocumentRef(self._store, doc_id or uuid.uuid4().hex[:12])

    def order_by(self, field: str, direction: str = "ASCENDING") -> FakeCollectionRef:
        self._order_field = field
        self._descending = direction == "DESCENDING"
        return self

    def limit(self, count: int) -> FakeCollectionRef:
        self._limit = count
        return self

    def stream(self) -> list[FakeSnapshot]:
        documents = list(self._store.items())
        if self._order_field:
            documents.sort(
                key=lambda item: item[1].get(self._order_field, 0),
                reverse=self._descending,
            )
        if self._limit is not None:
            documents = documents[: self._limit]
        return [FakeSnapshot(k, v) for k, v in documents]


class FakeFirestore:
    """Tiruan Cloud Firestore in-memory dengan transaksi atomik untuk pengujian deterministik."""

    def __init__(self) -> None:
        self._collections: dict[str, dict[str, dict[str, Any]]] = {}
        self._tx_lock = threading.Lock()

    def collection(self, name: str) -> FakeCollectionRef:
        if name not in self._collections:
            self._collections[name] = {}
        return FakeCollectionRef(self._collections[name])

    def run_in_transaction(self, fn: Callable[[FakeTransaction], Any]) -> Any:
        with self._tx_lock:
            return fn(FakeTransaction())


class FakeFirebaseAuth:
    """Tiruan Firebase Auth Admin untuk custom token & verifikasi ID token."""

    def __init__(self) -> None:
        self.tokens: dict[str, dict[str, Any]] = {
            "token-admin": {"uid": "admin-1", "role": "admin", "nama": "Pemilik", "email": "admin@warung.id"},
            "token-kasir": {"uid": "kasir:k1", "role": "kasir", "nama": "Budi", "user_id": "k1"},
            "token-kasir-2": {"uid": "kasir:k2", "role": "kasir", "nama": "Sari", "user_id": "k2"},
            "token-tanpa-role": {"uid": "anon-1", "email": "lain@warung.id"},
        }

    def create_custom_token(self, uid: str, claims: dict[str, Any]) -> bytes:
        return f"custom:{uid}:{claims.get('role')}".encode("utf-8")

    def verify_id_token(self, token: str) -> dict[str, Any]:
        if token not in self.tokens:
            raise ValueError("Token tidak dikenal")
        return self.tokens[token]


@dataclass
class FakeClock:
    now_ts: int = 1_700_000_000

    def __call__(self) -> int:
        return self.now_ts


@pytest.fixture()
def fake_db() -> FakeFirestore:
    return FakeFirestore()


@pytest.fixture()
def fake_fb_auth() -> FakeFirebaseAuth:
    return FakeFirebaseAuth()


@pytest.fixture()
def fake_clock() -> FakeClock:
    return FakeClock()


@pytest.fixture()
def client(
    fake_db: FakeFirestore,
    fake_fb_auth: FakeFirebaseAuth,
    fake_clock: FakeClock,
) -> TestClient:
    users_repo = UsersRepo(db=fake_db)
    users_svc = UsersService(repo=users_repo)
    auth_svc = AuthService(users_repo=users_repo, fb_auth=fake_fb_auth, now_ts_fn=fake_clock)
    menu_repo = MenuRepo(db=fake_db)
    menu_svc = MenuService(repo=menu_repo)
    jual_repo = JualRepo(db=fake_db)
    draft_repo = DraftRepo(db=fake_db)
    beli_repo = BeliRepo(db=fake_db)
    rekap_repo = RekapRepo(db=fake_db)
    app_repo = AppRepo(db=fake_db)
    kasir_svc = KasirService(
        menu_repo=menu_repo,
        draft_repo=draft_repo,
        jual_repo=jual_repo,
        app_repo=app_repo,
    )
    manual_svc = ManualService(jual_repo=jual_repo)
    hp_svc = HutangPiutangService(
        hutang_repo=HutangRepo(db=fake_db),
        piutang_repo=PiutangRepo(db=fake_db),
        beli_repo=beli_repo,
        menu_repo=menu_repo,
        draft_repo=draft_repo,
    )
    beli_svc = BeliService(repo=beli_repo, hutang_creator=hp_svc.buat_hutang_dari_beli)
    rekap_svc = RekapService(
        rekap_repo=rekap_repo,
        jual_repo=jual_repo,
        cicilan_provider=hp_svc.agregasi_cicilan_harian,
    )
    laporan_svc = LaporanService(
        jual_repo=jual_repo,
        beli_repo=beli_repo,
        rekap_repo=rekap_repo,
        app_repo=app_repo,
        hp_service=hp_svc,
    )

    app.dependency_overrides[get_auth_service] = lambda: auth_svc
    app.dependency_overrides[auth_router.get_users_service] = lambda: users_svc
    app.dependency_overrides[users_router.get_users_service] = lambda: users_svc
    app.dependency_overrides[menu_router.get_menu_service] = lambda: menu_svc
    app.dependency_overrides[kasir_router.get_kasir_service] = lambda: kasir_svc
    app.dependency_overrides[manual_router.get_manual_service] = lambda: manual_svc
    app.dependency_overrides[beli_router.get_beli_service] = lambda: beli_svc
    app.dependency_overrides[rekap_router.get_rekap_service] = lambda: rekap_svc
    app.dependency_overrides[get_hutang_piutang_service] = lambda: hp_svc
    app.dependency_overrides[get_laporan_service] = lambda: laporan_svc
    app.dependency_overrides[get_atur_service] = lambda: AturService(app_repo=app_repo)

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
