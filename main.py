from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from email.message import EmailMessage
import os
import smtplib
from pydantic import BaseModel
from typing import List, Optional

app = FastAPI(title="Bhojanalay Cloud Kitchen API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/assets", StaticFiles(directory="assets"), name="assets")

EMAIL_RECIPIENT = os.getenv("ORDER_NOTIFICATION_EMAIL", "meduri1@gmail.com")
EMAIL_SENDER = os.getenv("EMAIL_SENDER", "no-reply@bhojanalay.com")
SMTP_SERVER = os.getenv("SMTP_SERVER", "localhost")
SMTP_PORT = int(os.getenv("SMTP_PORT", "25"))
SMTP_USERNAME = os.getenv("SMTP_USERNAME", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
SMTP_USE_TLS = os.getenv("SMTP_USE_TLS", "false").lower() in ("1", "true", "yes")
SMTP_USE_SSL = os.getenv("SMTP_USE_SSL", "false").lower() in ("1", "true", "yes")


def format_order_email(order: dict) -> EmailMessage:
    lines = [
        f"Order ID: {order['order_id']}",
        f"Customer: {order['customer']}",
        f"Phone: {order['phone']}",
        f"Delivery Address: {order['address']}",
        "",
        "Items:",
    ]
    for item in order["items"]:
        lines.append(
            f"- {item['name']} x {item['quantity']} @ ${item['price']:.2f} = ${item['subtotal']:.2f}"
        )
    lines.append("")
    lines.append(f"Total: ${order['total']:.2f}")
    lines.append(f"Status: {order['status']}")
    lines.append("")
    lines.append("Thank you for choosing Bhojanalay Cloud Kitchen.")

    message = EmailMessage()
    message["Subject"] = f"New Bhojanalay Order #{order['order_id']}"
    message["From"] = EMAIL_SENDER
    message["To"] = EMAIL_RECIPIENT
    message.set_content("\n".join(lines))
    return message


def send_order_email(order: dict) -> None:
    message = format_order_email(order)
    if SMTP_USE_SSL:
        smtp = smtplib.SMTP_SSL(SMTP_SERVER, SMTP_PORT, timeout=10)
    else:
        smtp = smtplib.SMTP(SMTP_SERVER, SMTP_PORT, timeout=10)
        if SMTP_USE_TLS:
            smtp.starttls()
    if SMTP_USERNAME and SMTP_PASSWORD:
        smtp.login(SMTP_USERNAME, SMTP_PASSWORD)
    smtp.send_message(message)
    smtp.quit()

@app.get("/")
def read_index():
    return FileResponse("index.html")

@app.get("/menu.html")
def read_menu_page():
    return FileResponse("menu.html")

# Simple database simulation
menu_db = [
    {"id": 1, "name": "Special Hyderabadi Chicken Biryani", "category": "Biryani", "price": 12.00},
    {"id": 2, "name": "Guntur Karam Dosa", "category": "Tiffins", "price": 9.00},
    {"id": 3, "name": "Andhra Meals Veg Bhojanam", "category": "Meals", "price": 18.00},
]

orders_db = {}
order_id_counter = 101

# Data schemas for validation
class OrderItem(BaseModel):
    menu_item_id: int
    quantity: int

class OrderCreate(BaseModel):
    customer_name: str
    phone: str
    delivery_address: str
    items: List[OrderItem]

# 1. Menu Endpoint (For Website & Mobile App display)
@app.get("/menu")
def get_menu():
    return {"status": "success", "menu": menu_db}

# 2. Order Endpoint (When user clicks "Place Order")
@app.post("/order/place")
def place_order(order_details: OrderCreate):
    global order_id_counter
    
    # Calculate simple total price
    total_price = 0.0
    for item in order_details.items:
        menu_item = next((m for m in menu_db if m["id"] == item.menu_item_id), None)
        if not menu_item:
            raise HTTPException(status_code=400, detail=f"Item ID {item.menu_item_id} not found")
        total_price += menu_item["price"] * item.quantity

    # Create order ticket
    order_items = []
    for item in order_details.items:
        menu_item = next((m for m in menu_db if m["id"] == item.menu_item_id), None)
        order_items.append({
            "menu_item_id": item.menu_item_id,
            "name": menu_item["name"],
            "quantity": item.quantity,
            "price": menu_item["price"],
            "subtotal": menu_item["price"] * item.quantity,
        })

    new_order = {
        "order_id": order_id_counter,
        "customer": order_details.customer_name,
        "phone": order_details.phone,
        "address": order_details.delivery_address,
        "items": order_items,
        "total": total_price,
        "status": "Received in Kitchen"
    }
    
    orders_db[order_id_counter] = new_order
    order_id_counter += 1
    email_status = "sent"
    email_error = None
    try:
        send_order_email(new_order)
    except Exception as exc:
        email_status = "failed"
        email_error = str(exc)
        print(f"Order email failed: {email_error}")

    return {
        "status": "success",
        "message": "Order sent to kitchen!",
        "order": new_order,
        "email_status": email_status,
        "email_error": email_error,
    }

# 3. Status Endpoint (For real-time delivery tracking)
@app.get("/order/track/{order_id}")
def track_order(order_id: int):
    if order_id not in orders_db:
        raise HTTPException(status_code=404, detail="Order tracking ID not found")
    return orders_db[order_id]
