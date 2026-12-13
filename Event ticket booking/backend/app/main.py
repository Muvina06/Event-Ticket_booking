from datetime import datetime, timezone
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from .db import conn, init
from .auth import password_hash,password_ok,token,user_required,admin_required

app=FastAPI(title="Event Ticket Booking API")
app.add_middleware(CORSMiddleware,allow_origins=["http://localhost:5173","http://127.0.0.1:5173"],allow_methods=["*"],allow_headers=["*"])

class Register(BaseModel):
    name:str=Field(min_length=2,max_length=80)
    email:str
    password:str=Field(min_length=8)
class Login(BaseModel):
    email:str
    password:str
class Event(BaseModel):
    code:str=Field(min_length=2)
    name:str=Field(min_length=2)
    venue:str
    category:str
    starts_at:str
    price:float=Field(ge=0)
    seats:int=Field(ge=0)
class Tickets(BaseModel):
    tickets:int=Field(ge=1)
class AddSeats(BaseModel):
    seats:int=Field(ge=1)

@app.on_event("startup")
def startup():
    init()
    with conn() as c:
        if not c.execute("SELECT id FROM users WHERE email='admin@example.com'").fetchone():
            c.execute("INSERT INTO users(name,email,password,role) VALUES(?,?,?,'admin')",("Admin","admin@example.com",password_hash("Admin123!")))
        if c.execute("SELECT COUNT(*) FROM events").fetchone()[0]==0:
            c.executemany("INSERT INTO events(code,name,venue,category,starts_at,price,seats) VALUES(?,?,?,?,?,?,?)",[
            ("MUS-101","Indie Music Night","City Arena","Concert","2030-05-20T18:30:00+00:00",799,120),
            ("TEC-202","Future Tech Conference","Grand Convention Hall","Conference","2030-06-12T09:00:00+00:00",1499,80),
            ("SPT-303","Champions Football Cup","National Stadium","Sports","2030-07-02T17:00:00+00:00",499,200)])

@app.get("/")
def home(): return {"message":"Event Ticket Booking API"}
@app.post("/api/auth/register",status_code=201)
def register(b:Register):
    email=b.email.strip().lower()
    if "@" not in email: raise HTTPException(400,"Enter a valid email")
    try:
        with conn() as c:
            cur=c.execute("INSERT INTO users(name,email,password) VALUES(?,?,?)",(b.name.strip(),email,password_hash(b.password)))
            uid=cur.lastrowid
    except Exception as e:
        if "UNIQUE" in str(e): raise HTTPException(409,"Email already registered")
        raise
    return {"access_token":token(uid,"user"),"token_type":"bearer"}
@app.post("/api/auth/login")
def login(b:Login):
    with conn() as c: u=c.execute("SELECT * FROM users WHERE email=?",(b.email.strip().lower(),)).fetchone()
    if not u or not password_ok(b.password,u["password"]): raise HTTPException(401,"Email or password is incorrect")
    return {"access_token":token(u["id"],u["role"]),"token_type":"bearer"}
@app.get("/api/auth/me")
def me(u=Depends(user_required)): return u

@app.get("/api/events")
def events(u=Depends(user_required)):
    now=datetime.now(timezone.utc).isoformat()
    with conn() as c: return [dict(r) for r in c.execute("SELECT * FROM events WHERE starts_at>? ORDER BY starts_at",(now,))]
@app.get("/api/events/search")
def search(name:str="",venue:str="",category:str="",from_date:str="",to_date:str="",min_price:float|None=None,max_price:float|None=None,u=Depends(user_required)):
    sql="SELECT * FROM events WHERE 1=1"; args=[]
    for col,val in [("name",name),("venue",venue),("category",category)]:
        if val: sql+=f" AND lower({col}) LIKE ?"; args.append("%"+val.lower()+"%")
    if from_date: sql+=" AND starts_at>=?"; args.append(from_date)
    if to_date: sql+=" AND starts_at<=?"; args.append(to_date)
    if min_price is not None: sql+=" AND price>=?"; args.append(min_price)
    if max_price is not None: sql+=" AND price<=?"; args.append(max_price)
    with conn() as c: return [dict(r) for r in c.execute(sql+" ORDER BY starts_at",args)]
@app.post("/api/events",status_code=201)
def add_event(b:Event,u=Depends(admin_required)):
    try:
        with conn() as c:
            cur=c.execute("INSERT INTO events(code,name,venue,category,starts_at,price,seats) VALUES(?,?,?,?,?,?,?)",(b.code,b.name,b.venue,b.category,b.starts_at,b.price,b.seats))
            return dict(c.execute("SELECT * FROM events WHERE id=?",(cur.lastrowid,)).fetchone())
    except Exception as e:
        if "UNIQUE" in str(e): raise HTTPException(409,"Event code already exists")
        raise
@app.put("/api/events/{eid}")
def update_event(eid:int,b:Event,u=Depends(admin_required)):
    try:
        with conn() as c:
            cur=c.execute("UPDATE events SET code=?,name=?,venue=?,category=?,starts_at=?,price=?,seats=? WHERE id=?",(b.code,b.name,b.venue,b.category,b.starts_at,b.price,b.seats,eid))
            if not cur.rowcount: raise HTTPException(404,"Event not found")
            return dict(c.execute("SELECT * FROM events WHERE id=?",(eid,)).fetchone())
    except HTTPException: raise
    except Exception as e:
        if "UNIQUE" in str(e): raise HTTPException(409,"Event code already exists")
        raise
@app.delete("/api/events/{eid}",status_code=204)
def delete_event(eid:int,u=Depends(admin_required)):
    with conn() as c:
        if not c.execute("DELETE FROM events WHERE id=?",(eid,)).rowcount: raise HTTPException(404,"Event not found")
@app.post("/api/events/{eid}/add-seats")
def add_seats(eid:int,b:AddSeats,u=Depends(admin_required)):
    with conn() as c:
        cur=c.execute("UPDATE events SET seats=seats+? WHERE id=?",(b.seats,eid))
        if not cur.rowcount: raise HTTPException(404,"Event not found")
        return dict(c.execute("SELECT * FROM events WHERE id=?",(eid,)).fetchone())

@app.post("/api/events/{eid}/book",status_code=201)
def book(eid:int,b:Tickets,u=Depends(user_required)):
    now=datetime.now(timezone.utc)
    with conn() as c:
        c.execute("BEGIN IMMEDIATE")
        e=c.execute("SELECT * FROM events WHERE id=?",(eid,)).fetchone()
        if not e: raise HTTPException(404,"Event not found")
        try:
            start=datetime.fromisoformat(e["starts_at"].replace("Z","+00:00"))
            if start.tzinfo is None: start=start.replace(tzinfo=timezone.utc)
        except ValueError: raise HTTPException(400,"Invalid event date")
        if start<=now: raise HTTPException(400,"Past or started events cannot be booked")
        if b.tickets>e["seats"]: raise HTTPException(400,"Not enough seats available")
        c.execute("UPDATE events SET seats=seats-? WHERE id=?",(b.tickets,eid))
        cur=c.execute("INSERT INTO bookings(user_id,event_id,tickets,total,booked_at,status) VALUES(?,?,?,?,?,'confirmed')",(u["id"],eid,b.tickets,round(e["price"]*b.tickets,2),now.isoformat()))
        return dict(c.execute("SELECT * FROM bookings WHERE id=?",(cur.lastrowid,)).fetchone())
@app.get("/api/bookings/me")
def my_bookings(u=Depends(user_required)):
    with conn() as c:
        return [dict(r) for r in c.execute("SELECT b.*,e.name AS event_name,e.venue,e.starts_at FROM bookings b JOIN events e ON e.id=b.event_id WHERE b.user_id=? ORDER BY b.booked_at DESC",(u["id"],))]
@app.post("/api/bookings/{bid}/cancel")
def cancel(bid:int,u=Depends(user_required)):
    with conn() as c:
        c.execute("BEGIN IMMEDIATE")
        b=c.execute("SELECT b.*,e.starts_at FROM bookings b JOIN events e ON e.id=b.event_id WHERE b.id=?",(bid,)).fetchone()
        if not b: raise HTTPException(404,"Booking not found")
        if b["user_id"]!=u["id"]: raise HTTPException(403,"You can only cancel your own booking")
        if b["status"]=="cancelled": raise HTTPException(400,"Booking already cancelled")
        start=datetime.fromisoformat(b["starts_at"].replace("Z","+00:00"))
        if start.tzinfo is None: start=start.replace(tzinfo=timezone.utc)
        if start<=datetime.now(timezone.utc): raise HTTPException(400,"Event has already started")
        c.execute("UPDATE bookings SET status='cancelled' WHERE id=?",(bid,))
        c.execute("UPDATE events SET seats=seats+? WHERE id=?",(b["tickets"],b["event_id"]))
        return {"message":"Booking cancelled"}
