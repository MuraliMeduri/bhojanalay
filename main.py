from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional

app = FastAPI(title="Bhojanalay Cloud Kitchen API")

# Simple database simulation
menu_db = [
    {"id": 1, "name": "Special Hyderabadi Chicken Biryani", "category": "Biryani", "price": 320.00},
    {"id": 2, "name": "Guntur Karam Dosa", "category": "Tiffins", "price": 90.00},
    {"id": 3, "name": "Andhra Meals Veg Bhojanam", "category": "Meals", "price": 180.00},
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
    new_order = {
        "order_id": order_id_counter,
        "customer": order_details.customer_name,
        "address": order_details.delivery_address,
        "total": total_price,
        "status": "Received in Kitchen"
    }
    
    orders_db[order_id_counter] = new_order
    order_id_counter += 1
    return {"status": "success", "message": "Order sent to kitchen!", "order": new_order}

# 3. Status Endpoint (For real-time delivery tracking)
@app.get("/order/track/{order_id}")
def track_order(order_id: int):
    if order_id not in orders_db:
        raise HTTPException(status_code=404, detail="Order tracking ID not found")
    return orders_db[order_id]
