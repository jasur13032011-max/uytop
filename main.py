import os
from fastapi import FastAPI, Request, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from database import get_db
from seed import init_db

app = FastAPI()

# Baza va boshlang'ich ma'lumotlarni yuklash
init_db()

# Statik fayllar va shablonlarni ulash
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Pydantic modellar (ma'lumotlarni tekshirish uchun)
class ListingCreate(BaseModel):
    title: str
    district: str
    deal_type: str = "sale"
    price: float
    rooms: int
    area: float
    address: str = ""
    description: str = ""
    lat: float = 41.3111
    lng: float = 69.2797

class FavoriteToggle(BaseModel):
    listing_id: int

class ApplicationCreate(BaseModel):
    listing_id: int
    name: str
    phone: str

class ServiceOrderCreate(BaseModel):
    service_id: int
    name: str
    phone: str
    note: str = ""

@app.get("/")
def read_root(request: Request):
    return templates.TemplateResponse("Index.html", {"request": request})

@app.get("/api/listings")
def get_listings():
    conn = get_db()
    rows = conn.execute("SELECT * FROM listings ORDER BY id DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]

@app.get("/api/listings/{listing_id}")
def get_listing_detail(listing_id: int):
    conn = get_db()
    row = conn.execute("SELECT * FROM listings WHERE id = ?", (listing_id,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Topilmadi")
    return dict(row)

@app.post("/api/listings/post")
def post_listing(data: ListingCreate):
    conn = get_db()
    cur = conn.execute(
        """INSERT INTO listings (title, district, deal_type, price, rooms, area, address, description, image, lat, lng)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            data.title, data.district, data.deal_type, data.price,
            data.rooms, data.area, data.address, data.description,
            "uy-new.jpg", data.lat, data.lng
        )
    )
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    return {"id": new_id, "message": "E'lon qo'shildi"}

@app.api_route("/api/favorites", methods=["GET", "POST"])
def favorites(data: FavoriteToggle = None):
    conn = get_db()
    if data:
        exists = conn.execute("SELECT 1 FROM favorites WHERE listing_id = ?", (data.listing_id,)).fetchone()
        if exists:
            conn.execute("DELETE FROM favorites WHERE listing_id = ?", (data.listing_id,))
        else:
            conn.execute("INSERT INTO favorites (listing_id) VALUES (?)", (data.listing_id,))
        conn.commit()

    rows = conn.execute("SELECT listing_id FROM favorites").fetchall()
    conn.close()
    return [r["listing_id"] for r in rows]

@app.api_route("/api/compare", methods=["GET", "POST"])
def compare(data: FavoriteToggle = None):
    conn = get_db()
    if data:
        exists = conn.execute("SELECT 1 FROM compare WHERE listing_id = ?", (data.listing_id,)).fetchone()
        if exists:
            conn.execute("DELETE FROM compare WHERE listing_id = ?", (data.listing_id,))
        else:
            conn.execute("INSERT INTO compare (listing_id) VALUES (?)", (data.listing_id,))
        conn.commit()

    rows = conn.execute("SELECT listing_id FROM compare").fetchall()
    conn.close()
    return [r["listing_id"] for r in rows]

@app.get("/api/services")
def get_services():
    conn = get_db()
    rows = conn.execute("SELECT * FROM services").fetchall()
    conn.close()
    return [dict(r) for r in rows]

@app.post("/api/services/order")
def order_service(data: ServiceOrderCreate):
    conn = get_db()
    conn.execute(
        "INSERT INTO service_orders (service_id, name, phone, note) VALUES (?, ?, ?, ?)",
        (data.service_id, data.name, data.phone, data.note)
    )
    conn.commit()
    conn.close()
    return {"message": "Buyurtma qabul qilindi"}

@app.post("/api/applications")
def create_application(data: ApplicationCreate):
    conn = get_db()
    conn.execute(
        "INSERT INTO applications (listing_id, name, phone) VALUES (?, ?, ?)",
        (data.listing_id, data.name, data.phone)
    )
    conn.commit()
    conn.close()
    return {"message": "Ariza yuborildi"}