from datetime import datetime,timedelta,timezone
from fastapi.testclient import TestClient
from app.main import app
from app.db import init
import app.db as database

def setup_client(tmp_path,monkeypatch):
    monkeypatch.setattr(database,"DB",str(tmp_path/"test.sqlite"))
    init()
    return TestClient(app)

def test_registration_login_and_booking(tmp_path,monkeypatch):
    client=setup_client(tmp_path,monkeypatch)
    with client:
        user=client.post("/api/auth/register",json={"name":"Test User","email":"test@example.com","password":"password123"})
        assert user.status_code==201
        headers={"Authorization":"Bearer "+user.json()["access_token"]}
        admin=client.post("/api/auth/login",json={"email":"admin@example.com","password":"Admin123!"}).json()["access_token"]
        starts=(datetime.now(timezone.utc)+timedelta(days=4)).isoformat()
        ev=client.post("/api/events",headers={"Authorization":"Bearer "+admin},json={"code":"TEST1","name":"Test Show","venue":"Hall","category":"Concert","starts_at":starts,"price":100,"seats":3})
        assert ev.status_code==201
        booking=client.post(f"/api/events/{ev.json()['id']}/book",headers=headers,json={"tickets":2})
        assert booking.status_code==201
        assert booking.json()["total"]==200
        assert client.post(f"/api/bookings/{booking.json()['id']}/cancel",headers=headers).status_code==200

def test_rejects_overbooking(tmp_path,monkeypatch):
    client=setup_client(tmp_path,monkeypatch)
    with client:
        user=client.post("/api/auth/register",json={"name":"Test User","email":"test2@example.com","password":"password123"})
        headers={"Authorization":"Bearer "+user.json()["access_token"]}
        admin=client.post("/api/auth/login",json={"email":"admin@example.com","password":"Admin123!"}).json()["access_token"]
        starts=(datetime.now(timezone.utc)+timedelta(days=3)).isoformat()
        ev=client.post("/api/events",headers={"Authorization":"Bearer "+admin},json={"code":"TEST2","name":"Limited","venue":"Hall","category":"Theatre","starts_at":starts,"price":50,"seats":1}).json()
        res=client.post(f"/api/events/{ev['id']}/book",headers=headers,json={"tickets":2})
        assert res.status_code==400
